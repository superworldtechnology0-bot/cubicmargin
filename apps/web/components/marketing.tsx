"use client";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import {
  ArrowRight,
  Menu,
  X,
  ShieldCheck,
  FileSpreadsheet,
  Layers,
  CheckCircle2,
  Download,
  Building2,
} from "lucide-react";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./ui/tabs";
import { Logo } from "./logo";
import { bids, lead, type Lead } from "@/lib/lead";
import { temporary } from "@/lib/api";
import { links } from "@/lib/nav";
export function Nav() {
  const [open, set] = useState(false);
  useEffect(() => {
    if (!open) return;
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        set(false);
        document
          .querySelector<HTMLButtonElement>('[aria-controls="navigation"]')
          ?.focus();
      }
    };
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, [open]);
  return (
    <header className="sticky top-0 z-40 border-b bg-white">
      <div className="wrap between h-[74px]">
        <Logo />
        <nav
          id="navigation"
          className={`${open ? "flex" : "hidden"} absolute top-full inset-x-0 p-6 bg-white shadow-md xl:shadow-none xl:p-0 xl:static flex-col xl:flex-row xl:flex gap-5 2xl:gap-7 text-[15px] font-medium`}
        >
          {links.map(([label, url]) => (
            <a
              key={url}
              href={url}
              onClick={() => set(false)}
              className="hover:text-primary"
            >
              {label}
            </a>
          ))}
          <Link href="/login" className="xl:hidden">
            Client Portal
          </Link>
          <a
            href="#request"
            onClick={() => set(false)}
            className="sm:hidden link"
          >
            Start 48-Hr Bid Test
          </a>
        </nav>
        <div className="side">
          <Link
            href="/login"
            className="hidden lg:block mr-3 text-[15px] font-semibold text-primary"
          >
            Client Portal
          </Link>
          <Button asChild className="hidden sm:inline-flex">
            <a href="#request">
              Start 48-Hr Bid Test <ArrowRight />
            </a>
          </Button>
          <Button
            variant="outline"
            size="icon"
            className="xl:hidden"
            onClick={() => set(!open)}
            aria-controls="navigation"
            aria-label="Toggle navigation"
            aria-expanded={open}
          >
            {open ? <X /> : <Menu />}
          </Button>
        </div>
      </div>
    </header>
  );
}
const sample = [
  [
    "CRITICAL • CONFLICT",
    "Slab strength & vapor barrier",
    "S0.01 General Notes state 3,500 PSI SOG vs. Spec 03 30 00 (p. 22) mandates 4,000 PSI SOG & 15-mil Class A taped vapor barrier.",
    "03 30 00 · p. 22",
  ],
  [
    "HIGH • ADDENDUM 01",
    "Loading dock revision",
    'Loading dock slab thickened from 6" to 8" on Sheet S1.01. Confirm the revised limits before bid.',
    "S1.01 · Add. 01",
  ],
  [
    "HIGH • DIV 01 TRAP",
    "Finish mockup & damages",
    "Section 01 10 00 (p. 18) requires a 10′×10′ architectural concrete finish mockup & $2,500/day liquidated damages.",
    "01 10 00 · p. 18",
  ],
];
function DraftRfi({ index }: { index: number }) {
  const [state, change] = useState("Copy draft RFI");
  const rfi = [
    "Please confirm whether the drawings or Section 03 30 00 governs slab strength and vapor barrier requirements.",
    "Please confirm the limits of the revised dock slab and any changes to reinforcing steel.",
    "Please confirm mockup acceptance criteria and the date liquidated damages begin.",
  ][index];
  return (
    <div className="mt-2 flex flex-wrap items-baseline gap-x-4 gap-y-1 text-sm">
      <details className="group">
        <summary className="cursor-pointer text-slate-600 hover:text-primary">
          Draft RFI
        </summary>
        <p className="mt-2">{rfi}</p>
      </details>
      <button
        className="link mt-1"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(rfi);
            change("Copied");
            window.setTimeout(() => change("Copy draft RFI"), 2200);
          } catch {
            change("Open the draft and copy its text");
          }
        }}
      >
        {state}
      </button>
    </div>
  );
}
export function Preview() {
  return (
    <div className="paper" id="shield">
      <div className="relative flex items-center justify-center py-3 bg-slate-50 border-b">
        <div aria-hidden className="absolute left-4 side">
          {[1, 2, 3].map((i) => (
            <span key={i} className="w-2.5 h-2.5 rounded-full bg-slate-300" />
          ))}
        </div>
        <span className="over">Bid file preview</span>
      </div>
      <div className="between p-5 md:px-7">
        <div className="side font-semibold tracking-tight">
          <Building2 className="text-primary" />
          Apex Logistics Warehouse{" "}
          <span className="hidden sm:inline muted font-normal">
            — <code>42,000 SF</code> Commercial Concrete
          </span>
        </div>
        <a
          className="link text-sm"
          href="/samples/Apex-Deliverables.zip"
          download
        >
          <Download size={16} />
          Download sample bundle
        </a>
      </div>
      <Tabs defaultValue="risk" className="gap-0">
        <div className="overflow-auto border-y bg-slate-50">
          <TabsList
            variant="line"
            className="showcase-tabs rounded-none h-14 w-full min-w-max p-0 gap-0"
          >
            {[
              ["risk", "Margin Shield", ShieldCheck],
              ["excel", "Client Excel Output", FileSpreadsheet],
              ["plans", "Bluebeam & QA", Layers],
            ].map(([v, t, I]) => (
              <TabsTrigger
                key={String(v)}
                value={String(v)}
                className="px-5 rounded-none text-[15px] data-[state=active]:bg-blue-50 data-[state=active]:text-primary after:bg-primary!"
              >
                <I className="size-5" />
                {String(t)}
              </TabsTrigger>
            ))}
          </TabsList>
        </div>
        <TabsContent value="risk">
          {sample.map(([tag, title, text, ref], i) => (
            <div
              key={tag}
              className="grid items-center gap-3 border-b last:border-0 p-5 md:px-7 md:grid-cols-[180px_1fr_170px]"
            >
              <span className={"tag w-fit " + (i ? "warn" : "critical")}>
                {tag}
              </span>
              <div>
                <strong className="font-semibold">{title}</strong>
                <p className="muted mt-1">
                  {text
                    .split(
                      /(S\d\.\d+|\d{2} \d{2} \d{2}|p\. \d+|[0-9,]+ PSI|\d+"|\d+-mil|\d+′×\d+′)/g,
                    )
                    .map((piece, n) =>
                      n % 2 ? (
                        <code className="text-[.92em]" key={n}>
                          {piece}
                        </code>
                      ) : (
                        piece
                      ),
                    )}
                </p>
                <DraftRfi index={i} />
              </div>
              <code className="text-[13px] text-primary md:text-right">
                {ref}
              </code>
            </div>
          ))}
        </TabsContent>
        <TabsContent value="excel" className="overflow-auto">
          <table className="mobile-grid">
            <thead>
              <tr>
                {["CSI", "Scope", "Source", "Quantity", "Mapped cell"].map(
                  (t) => (
                    <th key={t}>{t}</th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {[
                [
                  "03 30 00",
                  '6" Slab-on-Grade (4,000 PSI)',
                  "S1.01",
                  "785.50 CY",
                  "C12",
                ],
                [
                  "03 10 00",
                  "Wall Footing Formwork (WF-1)",
                  "S1.01, S1.02",
                  "1,420.00 SFCA",
                  "C18",
                ],
                [
                  "03 20 00",
                  'Rebar #5 Cont. + #4 @ 12" E.W.',
                  "S1.02",
                  "24.85 TONS",
                  "C24",
                ],
              ].map((r) => (
                <tr key={r[0]}>
                  {r.map((v, i) => (
                    <td
                      className="mono"
                      data-label={
                        ["CSI", "Scope", "Source", "Quantity", "Mapped cell"][i]
                      }
                      key={v}
                    >
                      {v}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <span className="tag ok m-5">Formulas intact</span>
        </TabsContent>
        <TabsContent value="plans">
          <table>
            <tbody>
              {["S0.01", "S1.01", "S1.02", "S2.01", "S3.01", "S4.01"].map(
                (n, i) => (
                  <tr key={n}>
                    <td>
                      <code>{n}</code>
                    </td>
                    <td>
                      <span className="tag">
                        {i === 4 ? "RASTER" : "VECTOR"}
                      </span>
                    </td>
                    <td>Calibrated Grid: A-B = 28′-0″</td>
                  </tr>
                ),
              )}
            </tbody>
          </table>
          <span className="tag ok m-5">8/8 Senior Civil QA Checks Passed</span>
        </TabsContent>
      </Tabs>
    </div>
  );
}
export function LeadForm() {
  const [sent, set] = useState(false);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Lead>({ resolver: zodResolver(lead) });
  if (sent)
    return (
      <div role="status" tabIndex={-1} id="lead-result" className="panel">
        <CheckCircle2 className="text-emerald-700 size-8 mb-4" />
        <h3>{temporary ? "Demo form validated" : "Bid test requested"}</h3>
        <p className="muted mt-2">
          {temporary
            ? "No request was sent or saved. Use the client portal to try the sample bid."
            : "Your bid deadline and contact details have been recorded."}
        </p>
      </div>
    );
  return (
    <form
      className="panel grid gap-5 sm:grid-cols-2"
      onSubmit={handleSubmit(async (data) => {
        const r = await fetch("/api/lead", {
          method: "POST",
          body: JSON.stringify(data),
          headers: { "Content-Type": "application/json" },
        }).catch(() => null);
        if (r?.ok) {
          set(true);
          requestAnimationFrame(() =>
            document.getElementById("lead-result")?.focus(),
          );
        } else
          setError("root", {
            message:
              r?.status === 429
                ? "Too many requests. Please try again later."
                : "Unable to save your request. Please try again.",
          });
      })}
    >
      {temporary && (
        <p className="note col-span-full">
          Demo mode · Use sample contact details. This form only validates your
          entries.
        </p>
      )}
      {(["name", "company", "email", "bids", "due", "software"] as const).map(
        (k, i) => (
          <label key={k}>
            {
              [
                "Name & title",
                "Company",
                "Work email",
                "Monthly commercial bids",
                "Next bid due date",
                "Estimating software used",
              ][i]
            }
            {k === "bids" ? (
              <select {...register(k)} defaultValue="">
                <option disabled value="">
                  Select volume
                </option>
                {bids.map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            ) : (
              <Input
                type={k === "due" ? "date" : k === "email" ? "email" : "text"}
                className="h-11"
                {...register(k)}
              />
            )}
            {errors[k] && (
              <span className="text-xs text-red-700">{errors[k]?.message}</span>
            )}
          </label>
        ),
      )}
      {errors.root && (
        <p className="error col-span-full">{errors.root.message}</p>
      )}
      <Button disabled={isSubmitting} className="col-span-full h-12">
        {isSubmitting ? "Sending…" : "Request 48-Hour Bid Test"} <ArrowRight />
      </Button>
    </form>
  );
}
