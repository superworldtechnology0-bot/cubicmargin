"use client";
import { useEffect, useState, useRef } from "react";
import { motion, useReducedMotion, AnimatePresence } from "motion/react";
import Image from "next/image";
import Link from "next/link";
import {
  ArrowUpRight,
  ArrowRight,
  Download,
  Menu,
  X,
  DraftingCompass,
  ChevronDown,
  Box,
  ArrowDown,
  Play,
  Pause,
} from "lucide-react";
import { Logo } from "./logo";
import { Button } from "./ui/button";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useGSAP } from "@gsap/react";
import { ToggleGroup, ToggleGroupItem } from "./ui/toggle-group";
import {
  Sheet,
  SheetHeader,
  SheetTrigger,
  SheetTitle,
  SheetContent,
  SheetClose,
} from "./ui/sheet";
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
} from "./ui/dropdown-menu";
import { ScrollProgress } from "./ui/scroll-progress";
import { main, more } from "@/lib/nav";

gsap.registerPlugin(ScrollTrigger, useGSAP);

function Navigation() {
  return (
    <div className="site-nav">
      <Logo />

      <nav className="hidden lg:flex gap-9 items-center text-[15px] font-medium">
        <DropdownMenu modal={false}>
          <DropdownMenuTrigger asChild>
            <Button
              variant="ghost"
              className="text-[15px] gap-1 p-0 hover:bg-transparent"
            >
              Services <ChevronDown className="size-3.5" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent
            align="start"
            sideOffset={8}
            className="rounded-2xl p-2 min-w-48 bg-white"
          >
            {more.map(([name, url]) => (
              <DropdownMenuItem key={url} asChild className="rounded-lg p-3">
                <a href={url}>{name}</a>
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
        {main.map(([name, url]) => (
          <a key={url} href={url}>
            {name}
          </a>
        ))}
      </nav>

      <div className="flex items-center gap-2">
        <Button
          asChild
          variant="ghost"
          className="rounded-full hidden sm:inline-flex text-sm h-11 px-4!"
        >
          <Link href="/login">Client Portal</Link>
        </Button>
        <Button
          asChild
          className="rounded-full h-11 px-5! max-sm:px-3! max-sm:text-xs max-sm:h-9"
        >
          <Link href="/shadow-audit">
            Start free audit <ArrowUpRight />
          </Link>
        </Button>
        <Sheet>
          <SheetTrigger asChild>
            <Button
              size="icon"
              aria-label="Open navigation"
              variant="ghost"
              className="rounded-full lg:hidden"
            >
              <Menu />
            </Button>
          </SheetTrigger>
          <SheetContent aria-describedby={undefined} className="px-5 bg-white">
            <SheetHeader className="px-0">
              <SheetTitle>CubicMargin</SheetTitle>
            </SheetHeader>
            {[
              ...more,
              ...main,
              ["Contact", "#request"],
              ["Client Portal", "/login"],
            ].map(([label, url]) => (
              <SheetClose asChild key={url}>
                <a className="text-base font-medium border-b pb-3" href={url}>
                  {label}
                </a>
              </SheetClose>
            ))}
            <Button asChild className="rounded-full">
              <Link href="/shadow-audit">Start Free Shadow Audit</Link>
            </Button>
          </SheetContent>
        </Sheet>
      </div>
    </div>
  );
}
function Layers({ plan }: { plan: boolean }) {
  return (
    <div className="assembly" aria-hidden="true" data-plan={plan}>
      <svg className="guides" viewBox="0 0 1000 1000" fill="none">
        <defs>
          <pattern
            id="draft"
            width="96"
            height="96"
            patternUnits="userSpaceOnUse"
            patternTransform="matrix(.826 .226 -.563 .33 540 632)"
          >
            <path d="M0 0H96V96" stroke="#7d9ac1" strokeWidth="1.25" />
          </pattern>
        </defs>
        <rect
          width="1560"
          height="980"
          x="-220"
          y="230"
          fill="url(#draft)"
          opacity=".44"
        />
        <g stroke="currentColor" strokeWidth="1.2">
          <path d="M-140 610l1160 317M-90 461l1160 317M-120 348l1160 317M-54 841l1014-593M170 980l1050-616M512 1060l736-432" />
          <path
            strokeDasharray="6 7"
            d="M84 751V80M640 999V308M914 780V110M360 591V35"
          />
          <path d="M40 806l583 160 M39 793l-4 24 M628 950l-10 30M660 966l279-164M650 959l20 13M930 795l21 12" />
          <g fill="#f9fbff">
            {[
              [134, 703],
              [291, 746],
              [450, 789],
              [610, 833],
            ].map(([x, y], i) => (
              <g key={x} transform={`translate(${x - 102} ${y + 119})`}>
                <circle r="13" />
                <text
                  stroke="none"
                  y="5"
                  textAnchor="middle"
                  fill="#6381aa"
                  fontSize="15"
                >
                  {i + 1}
                </text>
              </g>
            ))}
          </g>
        </g>
      </svg>
      <div className="assembly-shadow" />
      {["base", "dock", "frame"].map((name) => (
        <div key={name} className={"layer layer-" + name}>
          <Image
            src={"/model/" + name + ".webp"}
            alt=""
            width={1480}
            height={1480}
            preload={name === "frame"}
            loading={name === "frame" ? undefined : "eager"}
            unoptimized
            className="solid scene-image"
          />
          {name === "dock" && (
            <div className="sunlit">
              <Image
                src="/model/uncovered.webp"
                alt=""
                width={1480}
                height={1480}
                unoptimized
                className="solid scene-image"
              />
            </div>
          )}
          <Image
            src={"/model/" + name + ".svg"}
            alt=""
            width={1480}
            height={1480}
            unoptimized
            className="outline-model scene-image"
          />
        </div>
      ))}
      <div className="plane" />
      <div className="model-callout">
        <i />
        <span>
          Dock slab <code>· S1.01</code>
        </span>
      </div>
      <div className="dimension">
        <span>Rev 0</span>
        <strong>6″</strong>
        <ArrowRight />
        <span>Add. 01</span>
        <strong>8″</strong>
      </div>
      <div className="delta-label">
        Addendum 01 <code>+48.40 CY</code>
      </div>
    </div>
  );
}

export function SiteHero() {
  const [view, setView] = useState("site");
  const [stage, stageTo] = useState(0);
  const [show, setShow] = useState(false);
  const [dismiss, setDismiss] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const [simple, setSimple] = useState(false);
  useGSAP(
    () => {
      const root = ref.current!;
      const mm = gsap.matchMedia();
      mm.add(
        "(prefers-reduced-motion: no-preference) and (min-height: 690px)",
        () => {
          if (simple) return;
          const q = gsap.utils.selector(root);
          const field = document.querySelector(".field-view");
          if (field) {
            gsap.fromTo(
              field.querySelector(".built"),
              { clipPath: "inset(0 100% 0 0)" },
              {
                clipPath: "inset(0 0% 0 0)",
                ease: "none",
                scrollTrigger: {
                  trigger: field,
                  start: "top 85%",
                  end: "center 43%",
                  scrub: 0.34,
                },
              },
            );
            gsap.fromTo(
              field.querySelector(".field-copy"),
              { yPercent: 12 },
              {
                yPercent: -10,
                ease: "none",
                scrollTrigger: {
                  trigger: field,
                  start: "top bottom",
                  end: "bottom top",
                  scrub: 0.4,
                },
              },
            );
          }
          const cards = gsap.utils.toArray<HTMLElement>(
            document.querySelectorAll(".landing .document"),
          );
          cards.forEach((el, i) =>
            gsap.fromTo(
              el,
              { y: 23 + i * 30, rotate: (i - 1) * 2.6 },
              {
                y: 0,
                rotate: 0,
                ease: "power1.out",
                scrollTrigger: {
                  trigger: el,
                  start: "top bottom",
                  end: "center 74%",
                  scrub: 0.25,
                },
              },
            ),
          );
          const path = document.querySelector(".timeline");
          if (path)
            gsap.fromTo(
              path,
              { "--line-height": "0%" },
              {
                "--line-height": "100%",
                ease: "none",
                scrollTrigger: {
                  trigger: path,
                  start: "top 68%",
                  end: "bottom 63%",
                  scrub: true,
                },
              },
            );
          const tl = gsap.timeline({
            defaults: { ease: "power1.inOut" },
            scrollTrigger: {
              trigger: root,
              start: "top top",
              end: "bottom bottom",
              scrub: 0.34,
              invalidateOnRefresh: true,
              onUpdate: (self) =>
                stageTo(self.progress < 0.3 ? 0 : self.progress < 0.75 ? 1 : 2),
            },
          });
          tl.to(
            q(".assembly-shadow"),
            { scale: 0.73, opacity: 0.3, duration: 3 },
            0,
          )
            .to(q(".guides"), { yPercent: -8, scale: 1.26, duration: 10 }, 0)
            .to(q(".model-callout"), { autoAlpha: 0, y: 10, duration: 1 }, 0.3)
            .to(
              q(".layer-frame"),
              { yPercent: -56, autoAlpha: 0, duration: 4.2 },
              0.5,
            )
            .to(
              q(".layer-base"),
              { yPercent: 13, opacity: 0.22, duration: 4 },
              0.5,
            )
            .to(
              q(".layer-dock"),
              { yPercent: -19, scale: 1.08, duration: 3.7 },
              0.6,
            )
            .to(q(".sunlit"), { opacity: 1, duration: 2.0 }, 1.5)
            .to(q(".plane"), { autoAlpha: 1, yPercent: -7, duration: 2.1 }, 2.7)
            .to(q(".dimension"), { autoAlpha: 1, y: -8, duration: 1.1 }, 3.4)
            .to(q(".plane"), { yPercent: 7, autoAlpha: 0.3, duration: 2.7 }, 6)
            .to(
              q(".layer-base"),
              { yPercent: -18, opacity: 1, duration: 3.1 },
              6.4,
            )
            .to(
              q(".layer-dock"),
              { scale: 1, yPercent: -18, duration: 3.1 },
              6.4,
            )
            .to(q(".dimension"), { autoAlpha: 0, y: -36, duration: 1 }, 6.6)
            .to(q(".delta-label"), { autoAlpha: 1, y: -8, duration: 1.5 }, 7.7)
            .to(q(".read-line"), { scaleX: 1, duration: 10, ease: "none" }, 0);
          return () => stageTo(0);
        },
      );
      return () => mm.revert();
    },
    { scope: ref, dependencies: [simple], revertOnUpdate: true },
  );
  useEffect(() => {
    const hero = ref.current!;
    const lab = document.getElementById("lab") ?? hero;
    // A direct anchor jump can skip the calculator without ever intersecting it.
    const watch = new IntersectionObserver(() =>
      setShow(lab.getBoundingClientRect().bottom <= 0),
    );
    watch.observe(hero);
    watch.observe(lab);
    return () => watch.disconnect();
  }, []);
  function go(i: number) {
    const root = ref.current!;
    const delta = root.offsetHeight - window.innerHeight;
    if (
      i > 2 ||
      delta < 1 ||
      window.matchMedia("(prefers-reduced-motion: reduce), (max-height:689px)")
        .matches
    ) {
      document
        .getElementById("lab")
        ?.scrollIntoView({ behavior: "instant", block: "start" });
      return;
    }
    window.scrollTo({
      top:
        window.scrollY +
        root.getBoundingClientRect().top +
        delta * [0, 0.5, 1][i],
      behavior: "smooth",
    });
  }
  return (
    <>
      <ScrollProgress className="h-[2px] bg-primary" />
      <div ref={ref} className="hero-track" data-simple={simple} id="tour">
        <div className="scene">
          <Navigation />
          <div className="scene-inner">
            <div className="scene-copy">
              <div className="scene-page" hidden={stage !== 0}>
                <div className="folio">
                  <i /> Division 03 <span /> Commercial concrete
                </div>
                <h1>
                  Concrete takeoffs.
                  <br />
                  <em>Protected margins.</em>
                </h1>
                <p>
                  Get measured plans, a formula-safe Excel workbook, and a spec
                  risk audit in 48 hours. A civil engineer checks every bid.
                </p>
                <div className="scene-actions">
                  <Button asChild className="action audit">
                    <Link href="/shadow-audit">
                      Run a Free 48-Hour Shadow Audit <ArrowRight />
                    </Link>
                  </Button>
                  <Button asChild className="action download" variant="outline">
                    <a href="/samples/Apex-Deliverables.zip" download>
                      <Download /> Download sample ZIP
                    </a>
                  </Button>
                </div>
              </div>
              <div className="scene-page" hidden={stage !== 1}>
                <div className="folio">
                  <i /> Apex Logistics Warehouse <span /> Sample bid
                </div>
                <h2>
                  Two inches.
                  <br />
                  <em>One late change.</em>
                </h2>
                <p>
                  The dock slab on <code>S1.01</code> was <code>6″</code>.
                  Addendum 01 calls for <code>8″</code> across{" "}
                  <code>7,840.80 SF</code>. The rest of the warehouse stays the
                  same.
                </p>
                <Button className="action" onClick={() => go(2)}>
                  Show the quantity change <ArrowRight />
                </Button>
              </div>
              <div className="scene-page" hidden={stage !== 2}>
                <div className="folio">
                  <i /> Apex Logistics Warehouse <span /> Net change
                </div>
                <h2>
                  That’s <em>48.40 CY</em>
                  <br />
                  more concrete.
                </h2>
                <p>
                  We trace the extra volume to the addendum, update the
                  workbook, and draft the question your GC needs to answer.
                </p>
                <div className="scene-actions">
                  <Button className="action" asChild>
                    <a href="#lab">
                      Try your own dimensions <ArrowDown />
                    </a>
                  </Button>
                  <Button variant="link" asChild>
                    <a href="#shield">
                      Review the findings <ArrowUpRight />
                    </a>
                  </Button>
                </div>
              </div>
            </div>
            <Layers plan={view === "plan"} />
          </div>
          <div className="scene-foot">
            <div className="chapter-control">
              <Button
                variant="ghost"
                className="chapter-next"
                onClick={() => go(stage + 1)}
              >
                <span>
                  <ArrowDown size={15} />
                </span>
                {stage === 2 ? "Try the calculator" : "Scroll to explore"}
              </Button>
              <div className="chapter-position">
                <code>0{stage + 1}</code>
                <div>
                  <i className="read-line" />
                </div>
                <code>03</code>
              </div>
              <Button
                variant="ghost"
                className="motion-mode"
                aria-pressed={simple}
                onClick={() => {
                  setSimple(!simple);
                  window.scrollTo({ top: 0, behavior: "instant" });
                }}
              >
                {simple ? <Play /> : <Pause />}
                {simple ? "Enable motion" : "Skip animation"}
              </Button>
            </div>
            <ToggleGroup
              type="single"
              spacing={1}
              aria-label="Project view"
              value={view}
              onValueChange={(x) => x && setView(x)}
              className="view-switch"
            >
              <ToggleGroupItem value="site">
                <Box />
                Site view
              </ToggleGroupItem>
              <ToggleGroupItem value="plan">
                <DraftingCompass />
                Blueprint
              </ToggleGroupItem>
            </ToggleGroup>
          </div>
        </div>
      </div>
      <AnimatePresence>
        {show && !dismiss && (
          <motion.aside
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 15 }}
            className="audit-dock"
          >
            <span className="hidden sm:inline pl-3 text-sm">
              Ready to benchmark us on next week’s bid?
            </span>
            <Button asChild className="rounded-full">
              <Link href="/shadow-audit">
                Start Free Shadow Audit <ArrowUpRight />
              </Link>
            </Button>
            <Button
              variant="ghost"
              size="icon"
              className="rounded-full"
              aria-label="Dismiss audit reminder"
              onClick={() => setDismiss(true)}
            >
              <X />
            </Button>
          </motion.aside>
        )}
      </AnimatePresence>
    </>
  );
}
export function Reveal({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  const reduce = useReducedMotion();
  return (
    <motion.div
      className={className}
      initial={reduce ? false : { opacity: 0.25, y: 18 }}
      whileInView={reduce ? {} : { opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.15 }}
      transition={{ duration: 0.62, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}
export function Structure() {
  const [view, change] = useState("Frame");
  return (
    <div className="diagram">
      <Image
        width={670}
        height={590}
        src="/structure.svg"
        alt="Isometric drawing of the concrete frame and its reinforcing details"
        className={"mx-auto w-full max-w-md " + view.toLowerCase()}
      />
      <ToggleGroup
        spacing={1}
        type="single"
        aria-label="Structure detail"
        className="view-switch"
        value={view}
        onValueChange={(v) => v && change(v)}
      >
        {["Frame", "Slabs", "Footings"].map((x) => (
          <ToggleGroupItem key={x} value={x}>
            {x}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
    </div>
  );
}
