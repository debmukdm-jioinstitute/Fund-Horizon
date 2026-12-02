#!/usr/bin/env python3
"""Generate docs/HANDOVER_SYSTEM_REFERENCE_GENERATED.md: an exhaustive, code-derived inventory.

Run from repo root:  python3 scripts/gen_handover_reference.py [out.md]
Reads source only (ast + regex). Re-run after code changes so the handover reference never drifts.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/HANDOVER_SYSTEM_REFERENCE_GENERATED.md"
SKIP = ("node_modules", "__pycache__", ".next", ".open-next", ".venv", "test-results", ".bak")
L: list[str] = []


def w(s: str = "") -> None:
    L.append(s)


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


def files(base: str, *exts: str) -> list[Path]:
    return sorted(p for p in (ROOT / base).rglob("*") if p.is_file() and p.suffix in exts and not any(s in str(p) for s in SKIP))


def first_line(doc: str | None) -> str:
    return " ".join((doc or "").strip().split("\n\n")[0].split()) if doc else ""


def read(p: Path) -> str:
    return p.read_text(errors="replace")


def short(s: str, n: int = 700) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n] + " ..."


# ---------------------------------------------------------------- backend python
def sig(fn: ast.AST) -> str:
    a = fn.args  # type: ignore[attr-defined]
    parts = [x.arg for x in a.posonlyargs + a.args] + (["*" + a.vararg.arg] if a.vararg else []) + [x.arg for x in a.kwonlyargs] + (["**" + a.kwarg.arg] if a.kwarg else [])
    return ", ".join(p for p in parts if p not in ("self", "cls"))


def deco_route(d: ast.expr) -> tuple[str, str] | None:
    if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr in ("get", "post", "put", "patch", "delete", "api_route", "websocket") and d.args:
        a0 = d.args[0]
        if isinstance(a0, ast.Constant) and isinstance(a0.value, str):
            return d.func.attr.upper(), a0.value
    return None


def auth_of(fn: ast.AST) -> str:
    seen = []
    for dflt in fn.args.defaults + fn.args.kw_defaults:  # type: ignore[attr-defined]
        if dflt is not None:
            s = ast.unparse(dflt)
            if "Depends" in s:
                seen.append(s.replace("Depends", "").strip("()"))
    for ann in [x.annotation for x in fn.args.args + fn.args.kwonlyargs if x.annotation]:  # type: ignore[attr-defined]
        s = ast.unparse(ann)
        if s in ("Me", "Admin", "Staff") or "Depends" in s:
            seen.append(s)
    return ", ".join(dict.fromkeys(seen))


def section_api() -> None:
    w("# PART A. BACKEND API: every endpoint\n")
    w("Format: `METHOD full-path` - handler - who can call - what it does (first line of its docstring). Router prefix is applied.\n")
    total = 0
    for p in files("backend/app", ".py"):
        try:
            tree = ast.parse(read(p))
        except SyntaxError:
            continue
        prefix = ""
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "APIRouter":
                for k in n.value.keywords:
                    if k.arg == "prefix" and isinstance(k.value, ast.Constant):
                        prefix = k.value.value
        rows = []
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for d in n.decorator_list:
                    r = deco_route(d)
                    if r:
                        rows.append((n.lineno, r[0], prefix + r[1] if not r[1].startswith(prefix) or not prefix else r[1], n.name, auth_of(n), first_line(ast.get_docstring(n))))
        if rows:
            w(f"## {rel(p)}  (prefix `{prefix or '-'}`, {len(rows)} endpoints)\n")
            for ln, m, path, name, auth, doc in sorted(rows):
                w(f"- `{m} {path}` - `{name}` (line {ln})" + (f" - auth: {auth}" if auth else "") + (f" - {doc}" if doc else ""))
            w()
            total += len(rows)
    w(f"**Total endpoints found: {total}**\n")


def section_modules() -> None:
    w("# PART B. BACKEND MODULES: every file, class and function\n")
    w("Each file lists its purpose (module docstring) then every top-level function/class, with arguments and first docstring line. `_name` = private helper.\n")
    for p in files("backend/app", ".py") + files("backend/scripts", ".py"):
        try:
            tree = ast.parse(read(p))
        except SyntaxError:
            continue
        lines = read(p).count("\n")
        w(f"## {rel(p)}  ({lines} lines)\n")
        md = first_line(ast.get_docstring(tree))
        if md:
            w(f"Purpose: {md}\n")
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                routes = [deco_route(d) for d in n.decorator_list if deco_route(d)]
                tag = f" [route {routes[0][0]} {routes[0][1]}]" if routes else ""
                w(f"- `{n.name}({sig(n)})`{tag}" + (f" - {first_line(ast.get_docstring(n))}" if ast.get_docstring(n) else ""))
            elif isinstance(n, ast.ClassDef):
                bases = ", ".join(ast.unparse(b) for b in n.bases)
                w(f"- class `{n.name}({bases})`" + (f" - {first_line(ast.get_docstring(n))}" if ast.get_docstring(n) else ""))
                for m in n.body:
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and not m.name.startswith("__"):
                        w(f"    - `.{m.name}({sig(m)})`" + (f" - {first_line(ast.get_docstring(m))}" if ast.get_docstring(m) else ""))
                    elif isinstance(m, ast.AnnAssign) and isinstance(m.target, ast.Name) and bases and ("BaseModel" in bases):
                        w(f"    - field `{m.target.id}`: {ast.unparse(m.annotation)}")
            elif isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id.isupper():
                v = short(ast.unparse(n.value), 400)
                w(f"- constant `{n.targets[0].id}` = {v}")
        w()


def section_db() -> None:
    w("# PART C. DATABASE TABLES\n")
    w("Every `CREATE TABLE` found in Python source (SQLite) and every SQLAlchemy model. Column list is verbatim.\n")
    seen = set()
    for p in files("backend", ".py"):
        t = read(p)
        for m in re.finditer(r"CREATE TABLE IF NOT EXISTS\s+([A-Za-z0-9_]+)\s*\((.*?)\)\s*(?:\"\"\"|'''|\"|')", t, re.S):
            key = (m.group(1))
            if key in seen:
                continue
            seen.add(key)
            cols = [" ".join(c.split()).lstrip("\"' ") for c in re.split(r",\s*(?![^()]*\))", m.group(2)) if c.strip()]
            w(f"## table `{m.group(1)}`  (defined in {rel(p)})")
            for c in cols:
                w(f"- {c}")
            w()
        for m in re.finditer(r"class\s+(\w+)\(.*?\):\s*\n(?:\s+\"\"\".*?\"\"\"\s*\n)?\s+__tablename__\s*=\s*[\"'](\w+)[\"'](.*?)(?=\nclass |\Z)", t, re.S):
            if m.group(2) in seen:
                continue
            seen.add(m.group(2))
            w(f"## table `{m.group(2)}`  (SQLAlchemy model `{m.group(1)}` in {rel(p)})")
            for c in re.findall(r"^\s+(\w+)\s*(?::[^=\n]+)?=\s*(?:mapped_column|Column)\((.*)\)\s*$", m.group(3), re.M):
                w(f"- {c[0]}: {short(c[1], 160)}")
            w()
    w(f"**Total tables found: {len(seen)}**\n")
    migs = files("backend/alembic", ".py")
    if migs:
        w("## Alembic migrations\n")
        for p in migs:
            d = first_line(ast.get_docstring(ast.parse(read(p))))
            w(f"- {rel(p)}" + (f" - {d}" if d else ""))
        w()


def section_config() -> None:
    w("# PART D. CONFIG FILES (business rules you can change without code)\n")
    for p in sorted((ROOT / "backend/app/config").glob("*")):
        if p.suffix not in (".yaml", ".json", ".py") or p.name == "_embedded.py":
            continue
        t = read(p)
        w(f"## {rel(p)}  ({t.count(chr(10))} lines)\n")
        if p.suffix == ".yaml":
            heads = [ln.rstrip() for ln in t.splitlines() if re.match(r"^[A-Za-z_][\w-]*:", ln) or re.match(r"^  [A-Za-z_][\w-]*:", ln)]
            w("Keys (top two levels):\n")
            for h in heads[:200]:
                w(f"    {h}")
            cm = [ln.strip("# ").strip() for ln in t.splitlines() if ln.startswith("#")][:12]
            if cm:
                w("\nHeader comments: " + short(" | ".join(cm), 900))
        elif p.suffix == ".json":
            w("Top of file: `" + short(t, 500) + "`")
        else:
            w("Python constants: " + ", ".join(re.findall(r"^([A-Z][A-Z0-9_]+)\s*(?::[^=]+)?=", t, re.M))[:1500])
        w()


# ---------------------------------------------------------------- frontend
ARR = re.compile(r"(?:export\s+)?const\s+([A-Za-z0-9_]*(?:OPTIONS|Options|TABS|Tabs|CATEGORIES|FILTERS|COLUMNS|PRESETS|MODES|STATUSES|PERIODS|HORIZONS|SIZES|CHOICES|STEPS|SECTIONS|TYPES|LIST|ITEMS)[A-Za-z0-9_]*)\s*(?::[^=]+)?=\s*(\[|\{)", re.S)


def balanced(t: str, start: int) -> str:
    o = t[start]
    c = "]" if o == "[" else "}"
    d = 0
    for i in range(start, min(len(t), start + 6000)):
        if t[i] == o:
            d += 1
        elif t[i] == c:
            d -= 1
            if d == 0:
                return t[start:i + 1]
    return t[start:start + 600]


def fe_facts(t: str) -> dict:
    f: dict = {}
    f["headings"] = list(dict.fromkeys(re.sub(r"\s+", " ", m).strip() for m in re.findall(r"<h[1-3][^>]*>\s*([^<{][^<]*)</h[1-3]>", t)))[:12]
    f["title"] = re.findall(r"title[:=]\s*[\"'`]([^\"'`]{3,90})[\"'`]", t)[:3]
    f["buttons"] = list(dict.fromkeys(re.sub(r"\s+", " ", m.split(">")[-1]).strip() for m in re.findall(r"<(?:button|Button|Link|a)\b[^>]*>\s*([A-Za-z][^<{]{2,50})</", t)))[:40]
    f["labels"] = list(dict.fromkeys(re.sub(r"\s+", " ", m).strip() for m in re.findall(r"<(?:label|Field|th|summary)\b[^>]*>\s*([A-Za-z][^<{]{2,50})</", t)))[:40]
    f["placeholders"] = list(dict.fromkeys(re.findall(r"placeholder=[\"']([^\"']{3,80})[\"']", t)))[:15]
    sels = []
    for m in re.finditer(r"<select\b([^>]*)>(.*?)</select>", t, re.S):
        attrs = m.group(1)
        name = (re.search(r"(?:aria-label|name|id|title)=[\"']([^\"']+)[\"']", attrs) or [None, "(unnamed)"])[1]
        opts = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", o)).strip() for o in re.findall(r"<option\b[^>]*>(.*?)</option>", m.group(2), re.S)]
        maps = re.findall(r"\{\s*([A-Za-z0-9_.]+)\.map\(", m.group(2))
        sels.append((name, opts, maps))
    f["selects"] = sels
    f["arrays"] = []
    for m in ARR.finditer(t):
        lit = short(balanced(t, m.end() - 1), 650)
        f["arrays"].append((m.group(1), lit))
    f["api"] = list(dict.fromkeys(re.findall(r"[\"'`](/api/[A-Za-z0-9_\-/{}$.?=&]+)", t)))[:25]
    f["imports"] = list(dict.fromkeys(re.findall(r"from\s+[\"']@/components/([^\"']+)[\"']", t)))[:25]
    f["exports"] = list(dict.fromkeys(re.findall(r"export\s+(?:default\s+)?(?:async\s+)?(?:function|const|class)\s+([A-Za-z0-9_]+)", t)))[:40]
    return f


def dump_fe(p: Path, with_exports: bool = False) -> None:
    t = read(p)
    f = fe_facts(t)
    w(f"### {rel(p)}  ({t.count(chr(10))} lines)")
    if with_exports and f["exports"]:
        w("- Exports: " + ", ".join(f["exports"]))
    if f["headings"]:
        w("- Headings on screen: " + " | ".join(f["headings"]))
    if f["title"]:
        w("- Titles: " + " | ".join(f["title"]))
    if f["labels"]:
        w("- Field/column/section labels: " + " | ".join(f["labels"]))
    if f["buttons"]:
        w("- Buttons and links: " + " | ".join(f["buttons"]))
    if f["placeholders"]:
        w("- Input hints: " + " | ".join(f["placeholders"]))
    for name, opts, maps in f["selects"]:
        w(f"- DROPDOWN `{name}`: " + (" / ".join(opts) if opts else "(options built in code)") + (f"  [generated from: {', '.join(maps)}]" if maps else ""))
    for name, lit in f["arrays"]:
        w(f"- LIST `{name}` = {lit}")
    if f["imports"]:
        w("- Uses components: " + ", ".join(f["imports"]))
    if f["api"]:
        w("- Calls API: " + ", ".join(f["api"]))
    w()


def section_pages() -> None:
    w("# PART E. WEBSITE PAGES (every route, what is on it, every dropdown)\n")
    w("Route = URL path. `[x]` is a variable (fund code, client id...). Dropdown values are read from the code; where a dropdown is generated from a list the list name is shown and the list itself follows as LIST.\n")
    groups: dict[str, list[Path]] = {}
    for p in files("frontend/app", ".tsx", ".ts"):
        if p.name in ("page.tsx", "layout.tsx", "route.ts"):
            top = p.relative_to(ROOT / "frontend/app").parts[0] if len(p.relative_to(ROOT / "frontend/app").parts) > 1 else "(root)"
            groups.setdefault(top, []).append(p)
    for g in sorted(groups):
        w(f"## Area: /{g if g != '(root)' else ''}\n")
        for p in groups[g]:
            route = "/" + "/".join(p.relative_to(ROOT / "frontend/app").parts[:-1])
            w(f"**Route `{route}`** ({p.name})")
            dump_fe(p)


def section_components() -> None:
    w("# PART F. UI COMPONENTS (shared building blocks)\n")
    for p in files("frontend/components", ".tsx", ".ts"):
        dump_fe(p, with_exports=True)


def section_lib() -> None:
    w("# PART G. FRONTEND LIBRARY (calculators, API clients, helpers)\n")
    for p in files("frontend/lib", ".ts", ".tsx"):
        t = read(p)
        w(f"### {rel(p)}  ({t.count(chr(10))} lines)")
        c = re.match(r"\s*/\*\*(.*?)\*/", t, re.S) or re.match(r"((?:\s*//.*\n)+)", t)
        if c:
            w("Purpose: " + short(re.sub(r"[/*]+", " ", c.group(1)), 400))
        fn = re.findall(r"export\s+(?:async\s+)?function\s+([A-Za-z0-9_]+)\s*(\([^)]*\))", t)
        cs = re.findall(r"export\s+const\s+([A-Za-z0-9_]+)", t)
        ty = re.findall(r"export\s+(?:type|interface)\s+([A-Za-z0-9_]+)", t)
        if fn:
            w("- Functions: " + "; ".join(f"`{a}{short(b, 90)}`" for a, b in fn))
        if cs:
            w("- Constants: " + ", ".join(cs))
        if ty:
            w("- Types: " + ", ".join(ty))
        for name, lit in fe_facts(t)["arrays"]:
            w(f"- LIST `{name}` = {lit}")
        w()


# ---------------------------------------------------------------- ops
def section_workflows() -> None:
    w("# PART H. AUTOMATION: GitHub Actions workflows (robots)\n")
    for p in files(".github/workflows", ".yml"):
        t = read(p)
        name = (re.search(r"^name:\s*(.+)$", t, re.M) or [0, p.stem])[1]
        crons = re.findall(r"cron:\s*[\"']([^\"']+)[\"']", t)
        jobs = re.findall(r"^  ([A-Za-z0-9_-]+):\s*$", t, re.M)
        runs = [short(r, 160) for r in re.findall(r"run:\s*[|>]?\s*\n?\s*(.+)", t)][:14]
        secrets = sorted(set(re.findall(r"secrets\.([A-Z0-9_]+)", t)))
        w(f"## {rel(p)} - {name}")
        w(f"- Schedule (UTC cron): {', '.join(crons) or 'none (push / manual only)'}")
        w(f"- Triggers: {', '.join(re.findall(r'^  (push|pull_request|workflow_dispatch|schedule|workflow_run):', t, re.M)) or 'see file'}")
        w(f"- Jobs: {', '.join(jobs[:12])}")
        w(f"- Secrets used: {', '.join(secrets) or 'none'}")
        for r in runs:
            w(f"- step: {r}")
        w()


def section_scripts() -> None:
    w("# PART I. SCRIPTS, DEPLOY AND BUILD FILES\n")
    for base in ("scripts", "deploy", "frontend/scripts", "backend/scripts"):
        for p in files(base, ".py", ".sh", ".mjs", ".ts", ".yml", ".conf", ".js"):
            t = read(p)
            first = ""
            if p.suffix == ".py":
                try:
                    first = first_line(ast.get_docstring(ast.parse(t)))
                except SyntaxError:
                    pass
            if not first:
                cm = [ln.lstrip("#/* ").strip() for ln in t.splitlines()[:12] if ln.strip().startswith(("#", "//", "/*", "*")) and not ln.startswith("#!")]
                first = short(" ".join(cm), 400)
            w(f"- `{rel(p)}` ({t.count(chr(10))} lines) - {first or '(no header comment)'}")
    w()
    w("## Makefile targets\n")
    for m in re.finditer(r"^([A-Za-z0-9_.-]+):.*?(?:##\s*(.*))?$", read(ROOT / "Makefile"), re.M):
        w(f"- `make {m.group(1)}`" + (f" - {m.group(2)}" if m.group(2) else ""))
    w()
    w("## npm scripts (frontend/package.json)\n")
    import json

    for k, v in json.loads(read(ROOT / "frontend/package.json")).get("scripts", {}).items():
        w(f"- `npm run {k}` = `{v}`")
    w()


def section_env() -> None:
    w("# PART J. ENVIRONMENT VARIABLES AND SECRETS\n")
    w("Where each variable is read. Values are NOT stored here: see the password manager / `/home/ubuntu/fh.env` on the server / GitHub secrets / Cloudflare.\n")
    env: dict[str, set[str]] = {}
    for p in files("backend", ".py") + files("deploy", ".sh") + files("scripts", ".py"):
        for m in re.finditer(r"(?:environ(?:\.get)?\(?\[?|getenv\()\s*[\"']([A-Z][A-Z0-9_]+)[\"']", read(p)):
            env.setdefault(m.group(1), set()).add(rel(p))
    for p in files("frontend", ".ts", ".tsx", ".mjs") + files("frontend/app", ".ts"):
        for m in re.finditer(r"process\.env\.([A-Z][A-Z0-9_]+)", read(p)):
            env.setdefault(m.group(1), set()).add(rel(p))
    for k in sorted(env):
        w(f"- `{k}` - read in: {', '.join(sorted(env[k])[:6])}")
    w()


def section_tests() -> None:
    w("# PART K. TESTS (what is protected)\n")
    for base in ("backend/tests", "frontend/e2e"):
        for p in files(base, ".py", ".ts"):
            t = read(p)
            names = re.findall(r"^\s*(?:async\s+)?def\s+(test_\w+)|^\s*test(?:\.describe)?\(\s*[\"'`]([^\"'`]+)", t, re.M)
            flat = [a or b for a, b in names]
            w(f"- `{rel(p)}` - {len(flat)} tests: " + short("; ".join(flat), 600))
    w()


def section_data() -> None:
    w("# PART L. DATA FILES SHIPPED IN THE REPO\n")
    for p in sorted((ROOT / "data").iterdir()):
        if p.is_dir():
            n = sum(1 for _ in p.rglob("*") if _.is_file())
            w(f"- `data/{p.name}/` - folder, {n} files")
        else:
            w(f"- `data/{p.name}` - {p.stat().st_size // 1024} KB")
    w()


def main() -> None:
    w("# FUND HORIZON: SYSTEM REFERENCE (generated from code)\n")
    w("Generated by `scripts/gen_handover_reference.py`. Exhaustive and exact because it is read straight from source. For the plain-English story")
    w("(why, how to operate, what to check) read `docs/HANDOVER_GUIDE.md` first; use this file as the lookup table.\n")
    for fn in (section_api, section_modules, section_db, section_config, section_pages, section_components, section_lib, section_workflows, section_scripts, section_env, section_tests, section_data):
        fn()
    OUT.write_text("\n".join(L) + "\n")
    print(f"wrote {OUT} ({len(L)} lines)")


if __name__ == "__main__":
    main()
