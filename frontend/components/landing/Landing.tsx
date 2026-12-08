"use client";

// TODO(owner-compliance-review): this file contains user-facing copy.
import { AnimatePresence, motion, useMotionValueEvent, useReducedMotion, useScroll, useSpring, useTransform } from "framer-motion";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type RefObject } from "react";
import { useAuth } from "@/components/AuthContext";
import HeroCanvas from "./HeroCanvas";
import { MotionRoot, Reveal } from "./motion";

const EASE = [0.2, 0, 0, 1] as const;
const H2 = "text-[clamp(2rem,5vw,3.75rem)] font-medium leading-[1.1] tracking-[-0.03em]";
const CTA = "inline-flex h-12 items-center justify-center rounded-xl px-7 text-[15px] font-medium transition-transform duration-200 hover:-translate-y-0.5";

function Shot({ name, alt, eager, className = "" }: { name: string; alt: string; eager?: boolean; className?: string }) {
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={`/landing/${name}.jpg`} alt={alt} width={1440} height={900} loading={eager ? "eager" : "lazy"} decoding="async" className={`block h-auto w-full ${className}`} />;
}

/** Smoothed 0→1 progress while a tall wrapper scrolls past its sticky child. */
function usePinned(ref: RefObject<HTMLElement>) {
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end end"] });
  return useSpring(scrollYProgress, { stiffness: 120, damping: 28, restDelta: 0.001 });
}

function Header() {
  const { scrollY } = useScroll();
  const [shown, setShown] = useState(false);
  useMotionValueEvent(scrollY, "change", (y) => setShown(y > window.innerHeight * 0.7));
  // Sticky, not fixed: the global <main> entry animation leaves a transform that would trap a fixed header.
  return (
    <div className="sticky top-0 z-40 h-0">
    <header className={`border-b border-black/5 bg-[#FAF9F6]/85 backdrop-blur-xl transition-all duration-300 ${shown ? "visible translate-y-0 opacity-100" : "invisible -translate-y-full opacity-0"}`}>
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-5">
        <a href="#top" className="flex items-center gap-2 text-[17px] font-bold tracking-tight text-[#0B2545]">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/images/logo-emblem-clean.png" alt="" className="h-8 w-8 object-contain" />
          Fund Horizon
        </a>
        <nav aria-label="Sections" className="hidden gap-8 text-sm text-black/60 md:flex">
          <a href="#research" className="hover:text-black">Research</a>
          <a href="#sources" className="hover:text-black">Sources</a>
          <a href="#control" className="hover:text-black">Control</a>
          <a href="#questions" className="hover:text-black">Questions</a>
        </nav>
        <Link href="/login" className="rounded-lg bg-[#111] px-4 py-2 text-sm font-medium text-[#fff]">Staff log in</Link>
      </div>
    </header>
    </div>
  );
}

function Hero() {
  const ref = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end start"] });
  const y = useTransform(scrollYProgress, [0, 1], [0, 180]);
  const opacity = useTransform(scrollYProgress, [0, 0.75], [1, 0]);
  const rise = (delay: number) => ({ initial: { opacity: 0, y: 30 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.9, ease: EASE, delay } });
  return (
    <div ref={ref} id="top" className="relative flex min-h-[100svh] items-center justify-center overflow-hidden bg-gradient-to-b from-[#12456a] to-[#071a30] px-5 text-center text-[#fff]">
      <HeroCanvas />
      <motion.div style={{ y, opacity }} className="relative z-10 flex max-w-4xl flex-col items-center">
        <motion.div {...rise(0)} className="flex items-center gap-3 text-2xl font-medium">
          <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#fff] p-1.5">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/images/logo-emblem-clean.png" alt="" className="h-full w-full object-contain" />
          </span>
          Fund Horizon
        </motion.div>
        <motion.h1 {...rise(0.12)} className="mt-7 text-[clamp(2.5rem,7vw,5rem)] font-medium leading-[1.05] tracking-[-0.035em]">
          The research desk wealth practices run on
        </motion.h1>
        <motion.p {...rise(0.24)} className="mt-6 max-w-md text-base leading-7 text-[#fff]/75">
          Mutual funds and PMS. Screened, compared and reported, under your own access rules.
        </motion.p>
        <motion.div {...rise(0.36)} className="mt-9">
          <Link href="/login" className={`${CTA} bg-[#fff] text-[#111]`}>Staff log in</Link>
        </motion.div>
      </motion.div>
      <a href="#research" aria-label="Scroll to research" className="absolute bottom-6 left-1/2 z-10 -translate-x-1/2 p-2 text-[#fff]/60">
        <motion.svg animate={{ y: [0, 7, 0] }} transition={{ repeat: Infinity, duration: 1.8 }} width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
          <path d="M6 6l6 6 6-6M6 12l6 6 6-6" />
        </motion.svg>
      </a>
    </div>
  );
}

const STEPS = [
  { word: "mutual funds", shot: "mf-table", title: "Mutual fund screener", chips: ["FH score out of 100", "Quartile rankings", "Capture ratios", "Fund overlap"] },
  { word: "PMS", shot: "pms-table", title: "PMS strategy tracker", chips: ["APMI disclosures", "Benchmark comparison", "Provider search", "Compare strategies"] },
  { word: "reports", shot: "perf", title: "Performance reports", chips: ["Trailing returns", "PDF export", "Excel export", "Category average"] },
];
const CHIP_AT = ["left-[1%] top-[40%]", "right-[1%] top-[34%]", "left-[3%] bottom-[14%]", "right-[3%] bottom-[18%]"];

function Showcase() {
  const ref = useRef<HTMLDivElement>(null);
  const progress = usePinned(ref);
  const [i, setI] = useState(0);
  useMotionValueEvent(progress, "change", (p) => setI(Math.max(0, Math.min(STEPS.length - 1, Math.floor(p * STEPS.length)))));
  const scale = useTransform(progress, [0, 0.12], [0.88, 1]);
  const step = STEPS[i];
  return (
    <div ref={ref} id="research" className="relative h-[320vh]">
      <div className="sticky top-0 flex h-[100svh] flex-col items-center justify-center overflow-hidden px-4 pt-16">
        <h2 className={`${H2} max-w-3xl text-center`}>
          Start with ready research for{" "}
          {STEPS.map((s, n) => (
            <span key={s.word}>
              <span className={`transition-colors duration-500 ${n === i ? "text-[#9A6B2F]" : ""}`}>{s.word}</span>
              {n === 0 ? ", " : n === 1 ? " and " : ""}
            </span>
          ))}
        </h2>
        {step.chips.map((c, n) => (
          <AnimatePresence key={CHIP_AT[n]} mode="wait">
            <motion.div
              key={c}
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.8 }}
              transition={{ duration: 0.3, delay: n * 0.06 }}
              className={`absolute z-10 hidden w-48 xl:block ${CHIP_AT[n]}`}
            >
              <motion.div animate={{ y: [0, -9, 0] }} transition={{ repeat: Infinity, duration: 4 + n, ease: "easeInOut" }} className="rounded-2xl bg-gradient-to-br from-[#8a5a34] to-[#5b3620] px-4 py-3.5 text-sm font-medium text-[#fff] shadow-xl">
                {c}
              </motion.div>
            </motion.div>
          </AnimatePresence>
        ))}
        <motion.figure style={{ scale }} className="mt-8 w-full max-w-4xl overflow-hidden rounded-2xl border border-black/10 bg-[#fff] shadow-[0_40px_90px_-30px_rgba(11,37,69,0.35)]">
          <figcaption className="flex items-center gap-1.5 border-b border-black/5 px-4 py-2.5 text-xs text-black/50">
            <span className="h-2.5 w-2.5 rounded-full bg-black/10" />
            <span className="h-2.5 w-2.5 rounded-full bg-black/10" />
            <span className="h-2.5 w-2.5 rounded-full bg-black/10" />
            <span className="ml-auto mr-auto">{step.title}</span>
          </figcaption>
          <div className="relative aspect-[16/10] max-h-[52svh] w-full overflow-hidden">
            {STEPS.map((s, n) => (
              <motion.div key={s.shot} className="absolute inset-0" initial={false} animate={{ opacity: n === i ? 1 : 0, y: n === i ? 0 : 24 }} transition={{ duration: 0.5, ease: EASE }} aria-hidden={n !== i}>
                <Shot name={s.shot} alt={s.title} />
              </motion.div>
            ))}
          </div>
        </motion.figure>
        <p className="mt-4 max-w-2xl text-center text-[11px] leading-4 text-black/45">
          Product screens with data as on the date shown in each. Illustration only, not a recommendation. Past performance is not indicative of future returns.
        </p>
      </div>
    </div>
  );
}

const WALL: [string, string, string][] = [
  ["mf", "Fund screener", "from-[#1c4f8a] to-[#0b2545]"],
  ["catret", "Category returns", "from-[#2f6b45] to-[#17402a]"],
  ["markets", "Markets overview", "from-[#9a5b2b] to-[#6a3a17]"],
  ["fund", "Fund detail", "from-[#8c2f39] to-[#5a1a22]"],
  ["tools", "SIP, STP and SWP tools", "from-[#0e7c74] to-[#07463f]"],
  ["calc", "Financial calculators", "from-[#4b3f91] to-[#29215a]"],
  ["forms", "Operations and forms", "from-[#a27b1f] to-[#6b4f0e]"],
  ["research", "Fund research", "from-[#1d6a96] to-[#0d3c58]"],
  ["health", "Data health", "from-[#3f5b3a] to-[#22361f]"],
  ["pms-table", "PMS tracker", "from-[#7a3b6d] to-[#4a1f42]"],
  ["perf", "Trailing returns", "from-[#2b4c7e] to-[#16294a]"],
  ["mf-table", "FH scores", "from-[#845027] to-[#52300f]"],
];

function Wall() {
  const ref = useRef<HTMLDivElement>(null);
  const progress = usePinned(ref);
  const still = useReducedMotion();
  const left = useTransform(progress, [0, 1], still ? ["0%", "0%"] : ["0%", "-30%"]);
  const right = useTransform(progress, [0, 1], still ? ["0%", "0%"] : ["-30%", "0%"]);
  const rotateX = useTransform(progress, [0, 0.35], still ? [0, 0] : [28, 0]);
  const rows = [WALL.slice(0, 6), WALL.slice(6), [...WALL.slice(3, 6), ...WALL.slice(9), ...WALL.slice(0, 3)]];
  return (
    <div ref={ref} className="relative h-[240vh]">
      <div className="sticky top-0 flex h-[100svh] flex-col justify-center gap-8 overflow-hidden pt-16">
        <h2 className={`${H2} px-5 text-center`}>Every desk gets what it needs most</h2>
        <div style={{ perspective: 1200 }}>
          <motion.div style={{ rotateX }} className="space-y-3 sm:space-y-4">
            {rows.map((row, n) => (
              <motion.div key={n} style={{ x: n === 1 ? right : left }} className="flex w-max gap-3 sm:gap-4">
                {row.map(([shot, title, tone]) => (
                  <figure key={shot} className={`w-[190px] shrink-0 rounded-2xl bg-gradient-to-br p-2.5 shadow-lg sm:w-[290px] sm:p-3 ${tone}`}>
                    <figcaption className="mb-2 text-xs font-medium text-[#fff] sm:text-sm">{title}</figcaption>
                    <Shot name={shot} alt="" className="rounded-lg" />
                  </figure>
                ))}
              </motion.div>
            ))}
          </motion.div>
        </div>
      </div>
    </div>
  );
}

const SOURCES = ["AMFI", "APMI", "NSE", "MFapi.in", "Advisorkhoj", "CAMS forms", "KFintech forms", "ECB rates", "Cboe", "Claude (MCP)"];
// Points on an ellipse around the hub, in percent of the stage.
const SPOKES = SOURCES.map((name, n) => {
  const a = (n / SOURCES.length) * Math.PI * 2 - Math.PI / 2;
  const r = n % 2 ? 0.74 : 1;
  return { name, x: 50 + Math.cos(a) * 40 * r, y: 50 + Math.sin(a) * 44 * r };
});

function Sources() {
  const seen = { once: true, margin: "0px 0px -80px 0px" }; // bottom only: side margins hide edge chips on phones
  return (
    <div id="sources" className="relative overflow-hidden bg-[radial-gradient(ellipse_at_50%_75%,#f3e3cc,#a8865f_40%,#4f3826_75%)] px-5 py-24 text-center text-[#fff]">
      <Reveal>
        <h2 className={H2}>Built on the sources you already use</h2>
        <p className="mx-auto mt-4 max-w-xl text-[#fff]/85">Industry and exchange data, official fund house forms, and your own assistant over MCP.</p>
      </Reveal>
      <div className="relative mx-auto mt-10 h-[460px] max-w-5xl sm:h-[540px]">
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 h-full w-full" aria-hidden>
          {SPOKES.map((s, n) => (
            <g key={s.name}>
              <motion.line x1="50" y1="50" x2={s.x} y2={s.y} stroke="#fff" strokeOpacity="0.45" strokeWidth="1" vectorEffect="non-scaling-stroke" initial={{ pathLength: 0 }} whileInView={{ pathLength: 1 }} viewport={seen} transition={{ duration: 1.1, delay: n * 0.08 }} />
              <motion.circle r="0.45" fill="#fff" initial={{ cx: s.x, cy: s.y }} animate={{ cx: [s.x, 50], cy: [s.y, 50], opacity: [0, 1, 0] }} transition={{ repeat: Infinity, duration: 2.6, delay: n * 0.35 }} />
            </g>
          ))}
        </svg>
        <motion.div initial={{ scale: 0 }} whileInView={{ scale: 1 }} viewport={seen} transition={{ type: "spring", stiffness: 160, damping: 14 }} className="absolute left-1/2 top-1/2 -ml-11 -mt-11 flex h-[88px] w-[88px] items-center justify-center rounded-full bg-[#fff] p-4 shadow-2xl">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/images/logo-emblem-clean.png" alt="Fund Horizon" className="h-full w-full object-contain" />
        </motion.div>
        {SPOKES.map((s, n) => (
          <motion.div key={s.name} style={{ left: `${s.x}%`, top: `${s.y}%`, x: "-50%", y: "-50%" }} className="absolute" initial={{ opacity: 0, scale: 0.4 }} whileInView={{ opacity: 1, scale: 1 }} viewport={seen} transition={{ delay: 0.5 + n * 0.08 }}>
            <span className="block whitespace-nowrap rounded-xl bg-[#fff]/95 px-3 py-2 text-xs font-medium text-[#3b2a1c] shadow-lg sm:text-sm">{s.name}</span>
          </motion.div>
        ))}
      </div>
    </div>
  );
}

const PILLARS = ["See everything", "Control everything", "Secure by design"];
const CONTROLS: [string, string, string[]][] = [
  ["As-on dates", "Research screens print the date their figures belong to.", ["Mutual fund NAV date", "PMS disclosure month", "Market close date"]],
  ["Data health", "See which source adapters are ready and when each last succeeded.", ["AMFI India NAV", "APMI PMS performance", "AMFI expense ratios"]],
  ["Honest gaps", "A figure that is not published stays empty. It is never estimated.", ["Fund too new", "Not published", "Not available"]],
  ["Roles and teams", "Every staff account carries one role.", ["Admin", "Relationship manager", "Analyst", "Compliance"]],
  ["Page access", "Choose which sections each staff member can open.", ["Mutual funds", "PMS tracker", "Operations", "CRM"]],
  ["Confirm before writing", "Over MCP, changes need an explicit yes before they run.", ["Preview the change", "Confirm", "Recorded in audit log"]],
  ["Protected sessions", "Sign-in cookies are hidden from page scripts.", ["HttpOnly cookie", "Same-site only", "Cross-site writes refused"]],
  ["Hardened pages", "Strict browser security headers on every response.", ["Content security policy", "No framing", "HTTPS only"]],
  ["Official forms only", "Forms are the publishers' own PDFs, never lookalikes.", ["CAMS", "KFintech", "PMS"]],
];
const CARD_TONES = ["from-[#6d4130] to-[#2d1a14]", "from-[#7c3a34] to-[#331715]", "from-[#8a6a2c] to-[#392b0f]"];

function Control() {
  const ref = useRef<HTMLDivElement>(null);
  const track = useRef<HTMLDivElement>(null);
  const progress = usePinned(ref);
  const [travel, setTravel] = useState(0);
  useEffect(() => {
    const measure = () => setTravel(Math.max(0, (track.current?.scrollWidth ?? 0) - window.innerWidth));
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, []);
  const x = useTransform(progress, (p) => -p * travel);
  const bars = [
    useTransform(progress, [0, 1 / 3], [0, 1]),
    useTransform(progress, [1 / 3, 2 / 3], [0, 1]),
    useTransform(progress, [2 / 3, 1], [0, 1]),
  ];
  return (
    <div ref={ref} id="control" className="relative h-[360vh] bg-[#050505] text-[#fff]">
      <div className="sticky top-0 flex h-[100svh] flex-col justify-center gap-8 overflow-hidden pt-16">
        <h2 className={`${H2} px-5 text-center`}>All under your control</h2>
        <ol className="mx-auto grid w-full max-w-2xl grid-cols-3 gap-3 px-5 sm:gap-8">
          {PILLARS.map((p, n) => (
            <li key={p} className="text-xs sm:text-sm">
              <p className="mb-3">{p}</p>
              <div className="h-0.5 bg-[#fff]/20">
                <motion.div style={{ scaleX: bars[n] }} className="h-full origin-left bg-[#fff]" />
              </div>
            </li>
          ))}
        </ol>
        <motion.div ref={track} style={{ x }} className="flex w-max gap-3 px-5">
          {CONTROLS.map(([title, text, rows], n) => (
            <article key={title} className={`flex h-[min(400px,52svh)] w-[80vw] shrink-0 flex-col justify-between rounded-3xl bg-gradient-to-br p-6 sm:w-[400px] ${CARD_TONES[Math.floor(n / 3)]}`}>
              <div>
                <h3 className="text-2xl font-medium sm:text-3xl">{title}</h3>
                <p className="mt-3 text-sm leading-6 text-[#fff]/75">{text}</p>
              </div>
              <ul className="space-y-1.5">
                {rows.map((r) => (
                  <li key={r} className="flex items-center justify-between rounded-xl bg-[#fff]/95 px-3.5 py-2 text-[13px] font-medium text-[#222]">
                    {r}
                    <span aria-hidden className="h-2 w-2 rounded-full bg-[#2e8656]" />
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </motion.div>
      </div>
    </div>
  );
}

const FAQS: [string, string][] = [
  ["Who can sign in?", "Fund Horizon staff. An administrator creates each account and sets the pages it can open."],
  ["Where does the data come from?", "Published industry sources such as AMFI for mutual funds and APMI for PMS. Screens show the date the figures belong to."],
  ["What happens when a figure is missing?", "It is shown as not available, with the reason where one is known. Gaps are not filled with estimates."],
  ["Is this investment advice?", "No. Fund Horizon is research and operations software. Scores, ratings and signals on its screens are research data."],
  ["Can it work with Claude?", "Yes, through the Model Context Protocol (MCP). It acts with your own permissions, and changes need your confirmation."],
  ["Are the operations forms genuine?", "They are the fund houses' and registrars' own PDF files. Where no official file exists, the publisher's page is linked."],
];

function Closing() {
  return (
    <div className="px-5">
      <Reveal className="mx-auto max-w-4xl pt-24 text-center">
        <h2 className={H2}>Why we built Fund Horizon</h2>
        <Link href="/knowledge" className="group mt-10 grid overflow-hidden rounded-3xl border border-black/10 bg-[#fff] text-left sm:grid-cols-2">
          <span className="flex min-h-[180px] items-center justify-center bg-gradient-to-br from-[#0b2545] to-[#13708a] text-2xl font-medium text-[#fff]">Fund Horizon</span>
          <span className="flex flex-col justify-center gap-3 p-7">
            <span className="text-lg font-medium leading-7">One place for research, client paperwork and the numbers behind both.</span>
            <span className="text-sm text-black/55">
              Read the knowledge base <span aria-hidden className="inline-block transition-transform group-hover:translate-x-1">→</span>
            </span>
          </span>
        </Link>
      </Reveal>

      <Reveal className="mx-auto max-w-3xl pt-24">
        <div id="questions" className="scroll-mt-24">
          <h2 className={`${H2} text-center`}>Questions</h2>
          <div className="mt-8">
            {FAQS.map(([q, a]) => (
              <details key={q} className="group border-b border-black/10">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-5 font-medium">
                  {q}
                  <span aria-hidden className="text-xl font-normal text-black/40 transition-transform duration-300 group-open:rotate-45">+</span>
                </summary>
                <p className="fh-up pb-5 text-sm leading-6 text-black/60">{a}</p>
              </details>
            ))}
          </div>
        </div>
      </Reveal>
    </div>
  );
}

function LandingFooter() {
  return (
    <footer className="overflow-hidden px-5 pt-16">
      <div className="mx-auto max-w-5xl border-t border-black/10 pt-8 text-xs leading-5 text-black/55">
        <nav aria-label="Knowledge base" className="flex flex-wrap gap-x-6 gap-y-2 text-[13px]">
          <Link href="/knowledge" className="hover:text-black">Knowledge base</Link>
          <Link href="/knowledge/mcp-setup" className="hover:text-black">Connect to Claude (MCP)</Link>
          <Link href="/knowledge/data-guide" className="hover:text-black">Reading the data</Link>
          <Link href="/login" className="hover:text-black">Staff log in</Link>
        </nav>
        <p className="mt-5">Mutual fund investments are subject to market risks, read all scheme related documents carefully. Past performance is not indicative of future returns.</p>
        <p className="mt-2">© Fund Horizon · AMFI Registered Mutual Fund Distributor · ARN 345439</p>
      </div>
      <motion.p aria-hidden initial={{ opacity: 0, y: 80 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ duration: 1.2, ease: EASE }} className="mt-10 select-none whitespace-nowrap bg-gradient-to-b from-[#0b2545]/35 to-[#0b2545]/0 bg-clip-text text-center text-[14vw] font-bold leading-none tracking-[-0.04em] text-transparent">
        Fund Horizon
      </motion.p>
    </footer>
  );
}

export default function Landing() {
  const router = useRouter();
  const { customer, loading } = useAuth();
  // Signed-in users keep the old behaviour of "/": straight to their workspace.
  useEffect(() => {
    if (!loading && customer) router.replace(customer.is_staff ? "/backoffice" : "/account/plans");
  }, [customer, loading, router]);

  return (
    <MotionRoot>
      <div className="fh-landing overflow-x-clip bg-[#FAF9F6] text-[#111]">
        <Header />
        <Hero />
        <Showcase />
        <Wall />
        <Sources />
        <Control />
        <Closing />
        <LandingFooter />
      </div>
    </MotionRoot>
  );
}
