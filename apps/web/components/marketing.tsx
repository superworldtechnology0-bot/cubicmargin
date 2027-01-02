"use client";
import { Badge as StatusBadge } from "@/components/ui/badge";
import {
  Table,
  TableHeader,
  TableRow,
  TableHead,
  TableBody,
  TableCell,
} from "@/components/ui/table";
import { Card } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  ShieldCheck,
  FileSpreadsheet,
  Layers,
  CheckCircle2,
  Download,
  Building2,
  Copy,
  ArrowRight,
} from "lucide-react";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./ui/tabs";
import {
  Select,
  SelectTrigger,
  SelectContent,
  SelectItem,
  SelectValue,
} from "./ui/select";
import { Popover, PopoverTrigger, PopoverContent } from "./ui/popover";
import { bids, lead, type Lead } from "@/lib/lead";
import { temporary } from "@/lib/api";
import { flash } from "./release";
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
  const rfi = [
    "Please confirm whether the drawings or Section 03 30 00 governs slab strength and vapor barrier requirements.",
    "Please confirm the limits of the revised dock slab and any changes to reinforcing steel.",
    "Please confirm mockup acceptance criteria and the date liquidated damages begin.",
  ][index];
  const exclusion = [
    "Slab mix per S0.01 is 3,500 PSI. The 4,000 PSI upgrade in Section 03 30 00 p. 22 is excluded pending written clarification.",
    "Dock thickening from 6 to 8 inches is limited to the area identified on S1.01 in Addendum 01, p. 1.",
    "Finish mockup scope and liquidated damages under Section 01 10 00 p. 18 require written agreement before award.",
  ][index];
  const copy = async (value: string, label: string) => {
    try {
      await navigator.clipboard.writeText(value);
      flash(label + " copied");
    } catch {
      flash("Open the wording to copy the text manually.", true);
    }
  };
  return (
    <div className="flex flex-wrap mt-3 items-center gap-2">
      <Button variant="outline" size="sm" onClick={() => copy(rfi, "RFI")}>
        <Copy />
        Copy RFI
      </Button>
      <Button
        variant="outline"
        size="sm"
        onClick={() => copy(exclusion, "Exclusion")}
      >
        <Copy />
        Copy Exclusion
      </Button>
      <Popover>
        <PopoverTrigger asChild>
          <Button variant="link" size="sm">
            Read wording
          </Button>
        </PopoverTrigger>
        <PopoverContent className="bg-white rounded-xl text-sm space-y-2">
          <b>Draft RFI</b>
          <p>{rfi}</p>
          <b>Proposal qualification</b>
          <p>{exclusion}</p>
        </PopoverContent>
      </Popover>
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
          Download Sample Bundle (.zip)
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
          <div className="diff-grid">
            <div>
              <small>Spec conflict</small>
              <code>
                <del>3,500 PSI</del> → <b>4,000 PSI</b>
              </code>
            </div>
            <div>
              <small>Rev 0 → Addendum 01</small>
              <code>
                <del>6″ slab</del> → <b>8″ slab</b> · +48.40 CY
              </code>
            </div>
          </div>
          {sample.map(([tag, title, text, ref], i) => (
            <div
              key={tag}
              className="grid items-center gap-3 border-b last:border-0 p-5 md:px-7 md:grid-cols-[180px_1fr_170px]"
            >
              <StatusBadge
                variant="status"
                className={"w-fit " + (i ? "warn" : "critical")}
              >
                {tag}
              </StatusBadge>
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
          <Table className="mobile-grid">
            <TableHeader>
              <TableRow>
                {["CSI", "Scope", "Source", "Quantity", "Mapped cell"].map(
                  (t) => (
                    <TableHead key={t}>{t}</TableHead>
                  ),
                )}
              </TableRow>
            </TableHeader>
            <TableBody>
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
                <TableRow key={r[0]}>
                  {r.map((v, i) => (
                    <TableCell
                      className="mono"
                      data-label={
                        ["CSI", "Scope", "Source", "Quantity", "Mapped cell"][i]
                      }
                      key={v}
                    >
                      {v}
                    </TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <StatusBadge variant="status" className="ok m-5">
            Formulas intact
          </StatusBadge>
        </TabsContent>
        <TabsContent value="plans">
          <Table>
            <TableBody>
              {["S0.01", "S1.01", "S1.02", "S2.01", "S3.01", "S4.01"].map(
                (n, i) => (
                  <TableRow key={n}>
                    <TableCell>
                      <code>{n}</code>
                    </TableCell>
                    <TableCell>
                      <StatusBadge variant="status">
                        {i === 4 ? "RASTER" : "VECTOR"}
                      </StatusBadge>
                    </TableCell>
                    <TableCell>Calibrated Grid: A-B = 28′-0″</TableCell>
                  </TableRow>
                ),
              )}
            </TableBody>
          </Table>
          <StatusBadge variant="status" className="ok m-5">
            8/8 Senior Civil QA Checks Passed
          </StatusBadge>
        </TabsContent>
      </Tabs>
    </div>
  );
}
export function LeadForm() {
  const [sent, set] = useState(false);
  const {
    register,
    control,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Lead>({ resolver: zodResolver(lead) });
  if (sent)
    return (
      <Card variant="panel" role="status" tabIndex={-1} id="lead-result">
        <CheckCircle2 className="text-emerald-700 size-8 mb-4" />
        <h3>{temporary ? "Demo form validated" : "Consultation requested"}</h3>
        <p className="muted mt-2">
          {temporary
            ? "No request was sent or saved. Use the client portal to try the sample bid."
            : "Your bid deadline and contact details have been recorded."}
        </p>
      </Card>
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
          <Label nested key={k}>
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
              <Controller
                control={control}
                name="bids"
                render={({ field }) => (
                  <Select
                    name="bids"
                    value={field.value ?? ""}
                    onValueChange={field.onChange}
                  >
                    <SelectTrigger
                      className="w-full h-11! mt-1"
                      aria-label="Monthly commercial bids"
                    >
                      <SelectValue placeholder="Select volume" />
                    </SelectTrigger>
                    <SelectContent>
                      {bids.map((v) => (
                        <SelectItem value={v} key={v}>
                          {v}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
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
          </Label>
        ),
      )}
      {errors.root && (
        <p className="error col-span-full">{errors.root.message}</p>
      )}
      <Button disabled={isSubmitting} className="col-span-full h-12">
        {isSubmitting ? "Sending…" : "Request a consultation"} <ArrowRight />
      </Button>
    </form>
  );
}
