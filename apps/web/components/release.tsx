"use client";
import { Progress } from "@/components/ui/progress";
import { Card } from "@/components/ui/card";
import {
  Table,
  TableHeader,
  TableRow,
  TableHead,
  TableBody,
  TableCell,
} from "@/components/ui/table";
import { Badge as StatusBadge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

import { readiness, timeLeft } from "@/lib/readiness";
import { useEffect, useState } from "react";
import { api, Project, message, endpoint, temporary } from "@/lib/api";
import { Button } from "./ui/button";
import { CheckCircle2, Copy, Download, FileText, Link2, X } from "lucide-react";
import { useQuery } from "@tanstack/react-query";

export function flash(text: string, error = false) {
  window.dispatchEvent(
    new CustomEvent("cm:toast", { detail: { text, error } }),
  );
}
export function Toast() {
  const [toast, set] = useState<{ text: string; error: boolean }>();
  useEffect(() => {
    let id: number;
    function show(e: Event) {
      set((e as CustomEvent).detail);
      clearTimeout(id);
      id = window.setTimeout(() => set(undefined), 3800);
    }
    window.addEventListener("cm:toast", show);
    return () => {
      window.removeEventListener("cm:toast", show);
      clearTimeout(id);
    };
  }, []);
  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-6 right-4 z-[90] max-w-[90vw]"
    >
      {toast && (
        <div
          className={
            "panel side py-3! text-sm " +
            (toast.error ? "text-red-700" : "text-emerald-700")
          }
        >
          {toast.error ? <X size={18} /> : <CheckCircle2 size={18} />}
          {toast.text}
        </div>
      )}
    </div>
  );
}
export async function copyText(value: string) {
  try {
    await navigator.clipboard.writeText(value);
    flash("Copied to clipboard");
  } catch {
    flash("Clipboard unavailable. Select the text to copy it.", true);
  }
}
export function Readiness({ p, checks }: { p: Project; checks?: number }) {
  const [now, set] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => set(Date.now()), 30000);
    return () => clearInterval(id);
  }, []);
  const s = p.readiness;
  if (!s) return null;
  const { label, urgent } = timeLeft(p.due, now);
  const done = checks ?? s.checks;
  const score = readiness(s, done);
  const values = [
    ["Sheets calibrated", s.calibrated + "/" + s.sheets],
    ["Citations grounded", s.grounded + "/" + s.citations],
    ["Critical anomalies", s.critical],
    ["QA sign-off", done + "/8"],
    ["Bid due · " + p.zone, label],
  ];
  return (
    <section
      className="panel my-5 p-4! grid gap-4"
      aria-label="Bid-day readiness"
    >
      <div className="readiness-grid">
        <div>
          <div className="over">Bid-day readiness</div>
          <strong className="mono text-lg text-primary">{score}%</strong>
        </div>
        {values.map(([k, v], i) => (
          <div
            key={k}
            className={i === 4 && urgent ? "warn border rounded-lg p-2" : ""}
          >
            <div className="text-xs text-slate-600">{k}</div>
            <code
              className={
                i === 2 && s.critical ? "text-red-700" : "font-semibold text-sm"
              }
            >
              {v}
            </code>
          </div>
        ))}
      </div>
      <Progress
        aria-label="Bid-day readiness"
        value={score}
        className={
          "h-1 bg-slate-100 " +
          (score === 100
            ? "[&_[data-slot=progress-indicator]]:bg-emerald-600"
            : "")
        }
      />
      {p.status === "PROCESSING_AI" && (
        <div className="stack">
          <span className="muted">
            Indexing plans and checking specifications ·{" "}
            <code>{p.progress}%</code>
          </span>
          <Progress
            aria-label="Indexing plans and specifications"
            className="w-full"
            value={p.progress}
            max={100}
          />
        </div>
      )}
    </section>
  );
}
export function Impacts({ p }: { p: Project }) {
  if (!p.impacts?.length) return null;
  return (
    <div className="stack mb-4">
      {p.impacts.map((a) => (
        <section
          key={a.id}
          className="rounded-xl border border-blue-200 bg-blue-50/60 p-4 grid gap-3"
        >
          <div className="between">
            <span className="eyebrow">Addendum impact · Rev 0 comparison</span>
            <code className="text-xs break-all">{a.name}</code>
          </div>
          {a.changes.length ? (
            a.changes.map((c, i) => (
              <div
                key={i}
                className="flex gap-3 items-center flex-wrap text-sm"
              >
                <code className="text-slate-600">
                  {c.ref} · p. {c.page}
                </code>
                <span className="inline-flex gap-2 items-center flex-wrap">
                  <span className="over">Before</span>
                  <code className="text-slate-600">{c.before}</code>
                </span>
                <span aria-hidden>→</span>
                <span className="inline-flex gap-2 items-center flex-wrap">
                  <span className="over text-blue-700">After</span>
                  <code className="font-semibold text-blue-900">{c.after}</code>
                </span>
              </div>
            ))
          ) : (
            <p className="muted">
              No grounded revision text yet. Review the addendum.
            </p>
          )}
          {a.delta ? (
            <div className="flex flex-wrap gap-4">
              {a.delta.map((v, i) => (
                <code key={i} className="text-sm font-semibold">
                  {v} {["CY", "SFCA", "TONS"][i]}
                </code>
              ))}
            </div>
          ) : (
            <div className="text-xs text-slate-600">
              Quantity comparison pending a revised Revu export.
            </div>
          )}
        </section>
      ))}
    </div>
  );
}
type Pack = {
  exclusions: string[];
  rows: string[][];
  columns: string[];
  email: string;
};
export function RFIs({ p }: { p: Project }) {
  const [opened, set] = useState(false);
  const path = "/projects/" + p.id + "/rfi";
  const query = useQuery<Pack>({
    queryKey: [path, p.revision],
    queryFn: () => api<Pack>(path),
    enabled: opened,
  });
  return (
    <Card variant="panel" className="stack my-4">
      <div className="between">
        <div>
          <h3>Pre-bid RFIs</h3>
          <p className="muted">Approved clarification requests for the GC</p>
        </div>
        <Button
          type="button"
          variant="outline"
          onClick={() => set(!opened)}
          aria-expanded={opened}
        >
          <FileText />
          {opened ? "Close RFI Pack" : "Generate Pre-Bid RFI Pack"}
        </Button>
      </div>
      {opened &&
        (query.data ? (
          <>
            <div className="flex gap-2 flex-wrap">
              <Button type="button" onClick={() => copyText(query.data.email)}>
                <Copy />
                Copy as Clean Email Text
              </Button>
              <Button asChild variant="outline">
                <a href={endpoint(path + ".pdf")} download>
                  <Download />
                  Download RFI PDF
                </a>
              </Button>
            </div>
            <Textarea
              className="text-sm min-h-52"
              readOnly
              aria-label="GC email text"
              value={query.data.email}
            />
            {!!query.data.exclusions.length && (
              <section className="space-y-3 text-sm">
                <h3>Bid Proposal Exclusions &amp; Qualifications</h3>
                {query.data.exclusions.map((line, i) => (
                  <p key={i}>{line}</p>
                ))}
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => copyText(query.data.exclusions.join("\n\n"))}
                >
                  <Copy />
                  Copy for Proposal Letter
                </Button>
              </section>
            )}
          </>
        ) : query.error ? (
          <p className="error">{query.error.message}</p>
        ) : (
          <div className="h-20 rounded-lg bg-slate-100 animate-pulse" />
        ))}
    </Card>
  );
}
export function Share({ p }: { p: Project }) {
  const [url, set] = useState(""),
    [until, expires] = useState(p.share_until),
    [busy, wait] = useState(false);
  async function grant(revoke: boolean) {
    wait(true);
    try {
      const result = await api<{ token: string; expires: string }>(
        "/projects/" + p.id + "/share" + (revoke ? "/revoke" : ""),
        {},
      );
      const value = revoke ? "" : location.origin + "/share#" + result.token;
      set(value);
      expires(result.expires);
      flash(revoke ? "Access revoked" : "Executive link ready");
    } catch (e) {
      flash(message(e), true);
    } finally {
      wait(false);
    }
  }
  return (
    <section className="panel stack mb-6">
      <div className="between">
        <div>
          <h3>Executive review</h3>
          <p className="muted">
            Read-only quantities, risks and QA certificate. Creating a link
            replaces the last one.
          </p>
        </div>
        <Button disabled={busy} onClick={() => grant(false)} variant="outline">
          <Link2 />
          Create 7-Day Read-Only Share Link
        </Button>
      </div>
      {temporary && (
        <p className="muted">
          Demo access lasts up to 12 hours and can expire earlier if the
          temporary workspace clears.
        </p>
      )}
      {url && (
        <div className="side">
          <Input
            aria-label="Executive share link"
            readOnly
            value={url}
            onFocus={(e) => e.currentTarget.select()}
          />
          <Button onClick={() => copyText(url)}>Copy link</Button>
        </div>
      )}
      {until && (
        <div className="between">
          <time className="text-sm">
            Expires {new Date(until).toLocaleString("en-US")}
          </time>
          <Button disabled={busy} onClick={() => grant(true)} variant="outline">
            Revoke link
          </Button>
        </div>
      )}
    </section>
  );
}
export type Dry = {
  rows: {
    code: string;
    cell: string;
    sheet: string;
    state: string;
    before: string;
    after?: string;
  }[];
  issues: string[];
  safe: boolean;
};
export function DryTable({
  value,
  error,
}: {
  value?: Dry;
  error?: Error | null;
}) {
  if (error)
    return (
      <p role="alert" className="error">
        {error.message}
      </p>
    );
  if (!value)
    return (
      <div
        className="min-h-24 rounded-lg animate-pulse bg-slate-100"
        aria-label="Inspecting workbook"
      />
    );
  return (
    <div className="grid min-w-0 gap-3">
      <h3>Excel dry-run</h3>
      <div className="table-scroll">
        <Table className="mobile-grid">
          <TableHeader>
            <TableRow>
              <TableHead>Target</TableHead>
              <TableHead>Before → Quantity</TableHead>
              <TableHead>Protection</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {value.rows.map((r) => (
              <TableRow key={r.code}>
                <TableCell data-label="Target">
                  <code>
                    {r.sheet}!{r.cell}
                  </code>
                  <div className="over">{r.code}</div>
                </TableCell>
                <TableCell data-label="Before → Qty" className="break-all">
                  <code>
                    {r.before || "Blank"} → {r.after ?? "Pending"}
                  </code>
                </TableCell>
                <TableCell data-label="Protection">
                  <StatusBadge
                    variant="status"
                    className={
                      r.state.startsWith("SAFE")
                        ? "ok"
                        : r.state.startsWith("SHEET")
                          ? "warn"
                          : "critical"
                    }
                  >
                    {r.state}
                  </StatusBadge>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      {value.issues.map((v) => (
        <p key={v} className="error">
          {v}
        </p>
      ))}
      <p className="muted">
        Checks cell targets and existing Excel errors. Recalculate the compiled
        workbook in Excel before signing.
      </p>
    </div>
  );
}
