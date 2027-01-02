"use client";
import { useEffect, useState, useRef } from "react";
import {
  motion,
  useScroll,
  useTransform,
  useReducedMotion,
  AnimatePresence,
} from "motion/react";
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
  Building2,
} from "lucide-react";
import { Logo } from "./logo";
import { Button } from "./ui/button";
import { Separator } from "./ui/separator";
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

function Navigation() {
  return (
    <div className="site-nav">
      <Logo />
      <Separator className="hidden lg:block flex-1 bg-slate-900/15" />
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
      <Separator className="hidden lg:block flex-1 bg-slate-900/15" />
      <div className="flex items-center gap-2">
        <Button
          asChild
          className="rounded-full bg-[#10213c] text-white hover:bg-blue-800 h-11 px-5! max-sm:px-3! max-sm:text-xs max-sm:h-9"
        >
          <Link href="/login">
            Client Portal <ArrowUpRight />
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
export function SiteHero() {
  const [view, setView] = useState("site");
  const [show, setShow] = useState(false);
  const [dismiss, setDismiss] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const reduce = useReducedMotion();
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start start", "end start"],
  });
  const clipPath = useTransform(
    scrollYProgress,
    [0, 0.53],
    ["inset(0% 0% 0% 0% round 0px)", "inset(0% 4% 0% 4% round 48px)"],
  );
  const opacity = useTransform(scrollYProgress, [0, 0.22, 0.42], [1, 1, 0]);
  const veil = useTransform(scrollYProgress, [0.18, 0.48], [0, 0.63]);
  const caption = useTransform(scrollYProgress, [0.28, 0.48], [0, 1]);
  useEffect(() => {
    const target = ref.current!;
    const watch = new IntersectionObserver(([a]) =>
      setShow(!a.isIntersecting && a.boundingClientRect.top < 0),
    );
    watch.observe(target);
    return () => watch.disconnect();
  }, []);
  return (
    <>
      <ScrollProgress className="h-[2px] bg-primary" />
      <motion.div
        ref={ref}
        className="scene"
        style={reduce ? {} : { clipPath }}
      >
        <Image
          className="scene-image"
          decoding="sync"
          src="/site.webp"
          alt="A commercial concrete frame and a tower crane at sunrise"
          fill
          unoptimized
          preload
        />
        <Image
          className="scene-image tracing"
          style={{ opacity: view === "plan" ? 1 : 0 }}
          loading="eager"
          src="/drawing.webp"
          alt=""
          fill
          unoptimized
        />
        <Navigation />
        <div className="scene-copy">
          <h1>
            Concrete takeoffs.
            <br />
            <span>Protected margins.</span>
          </h1>
          <p>
            Engineer-verified quantities and spec risk audits for US commercial
            concrete contractors. Delivered in 48 hours.
          </p>
          <div className="flex flex-wrap justify-center items-center gap-3">
            <Button asChild className="action audit">
              <Link href="/shadow-audit">
                Run a Free 48-Hour Shadow Audit <ArrowRight />
              </Link>
            </Button>
            <Button asChild className="action download" variant="outline">
              <a href="/samples/Apex-Deliverables.zip" download>
                <Download /> Download Sample Bundle (.zip)
              </a>
            </Button>
          </div>
        </div>
        <motion.div className="switch-float" style={reduce ? {} : { opacity }}>
          <ToggleGroup
            type="single"
            spacing={1}
            aria-label="Project view"
            value={view}
            onValueChange={(x) => x && setView(x)}
            className="view-switch"
          >
            <ToggleGroupItem value="site">
              <Building2 /> Site view
            </ToggleGroupItem>
            <ToggleGroupItem value="plan">
              <DraftingCompass /> Blueprint
            </ToggleGroupItem>
          </ToggleGroup>
        </motion.div>
        {!reduce && (
          <>
            <motion.div
              aria-hidden
              className="absolute inset-0 bg-[#071934] pointer-events-none"
              style={{ opacity: veil }}
            />
            <motion.div
              aria-hidden
              className="scene-statement"
              style={{ opacity: caption }}
            >
              Every yard, accounted for.
            </motion.div>
          </>
        )}
      </motion.div>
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
