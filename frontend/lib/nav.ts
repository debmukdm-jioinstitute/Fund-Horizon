// Routes that have no page of their own: "Back" and "Home" must never land on them.
const NO_PAGE: [RegExp, string][] = [
  [/^\/(funds|verify|portal)$/, "/"],
  [/^\/(plan|account)$/, "/account/plans"],
  [/^\/backoffice\/crm\/\w+$/, "/backoffice/crm"],
];

/** Where "Back" goes when there is no in-app history (deep link, new tab). */
export function parentPath(path: string): string {
  const up = path.replace(/\/+$/, "").split("/").slice(0, -1).join("/") || "/";
  return NO_PAGE.find(([re]) => re.test(up))?.[1] ?? up;
}

export function sectionHome(path: string): string {
  const portal = path.match(/^\/portal\/[^/]+/)?.[0];
  if (portal) return portal;
  if (path.startsWith("/backoffice")) return "/backoffice";
  if (path.startsWith("/account")) return "/account/plans";
  return "/";
}
