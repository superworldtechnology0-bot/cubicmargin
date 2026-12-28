"use client";
import { useState } from "react";
import { Project, Risk, Citation, fileUrl } from "@/lib/api";
import { ExternalLink } from "lucide-react";
export function Finding({
  p,
  r,
  jump,
}: {
  p: Project;
  r: Risk;
  jump?: (c: Citation) => void;
}) {
  return (
    <div className="grid gap-3">
      <div className="flex flex-wrap gap-2">
        <span
          className={
            "tag " +
            (r.severity === "CRITICAL"
              ? "critical"
              : r.severity === "HIGH"
                ? "warn"
                : "")
          }
        >
          {r.severity} · {r.category}
        </span>
        <span className={"tag " + (r.verified ? "ok" : "warn")}>
          {r.verified ? "Verified" : "Verify citation"}
        </span>
        {jump && <span className="over self-center">{r.state}</span>}
      </div>
      <h3 className="text-base">{r.title}</h3>
      {r.description && r.category === "ADDENDUM" && (
        <p className="mono text-sm">{r.description}</p>
      )}
      {r.impact && <p className="muted">{r.impact}</p>}
      {r.citations.map((c, i) => {
        const label = (
          <>
            {p.docs.find((d) => d.id === c.file)?.name} · {c.section} · p.{" "}
            {c.page} <ExternalLink size={13} />
          </>
        );
        return (
          <div key={i} className="border-l-2 border-blue-200 pl-3 text-sm">
            {jump ? (
              <button
                className="link mono text-xs text-left break-all"
                onClick={() => jump(c)}
              >
                {label}
              </button>
            ) : (
              <a
                className="link mono text-xs"
                href={fileUrl(p.id, c.file) + "#page=" + c.page}
                target="_blank"
                rel="noreferrer"
              >
                {label}
              </a>
            )}
            <blockquote className="text-slate-600 mt-1">“{c.quote}”</blockquote>
          </div>
        );
      })}
      <p className="text-sm">
        <strong>Draft RFI · </strong>
        {r.rfi}
      </p>
    </div>
  );
}
export function Log({ p }: { p: Project }) {
  const [q, set] = useState(""),
    [severity, change] = useState("");
  const rows = p.risks.filter(
    (r) =>
      (!severity || r.severity === severity) &&
      JSON.stringify(r).toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <div>
      <div className="between my-6">
        <h2>Spec &amp; Addendum Risk Log</h2>
        <div className="flex gap-2">
          <input
            placeholder="Search findings…"
            type="search"
            aria-label="Search findings"
            onChange={(e) => set(e.target.value)}
          />
          <select
            aria-label="Filter by severity"
            onChange={(e) => change(e.target.value)}
          >
            <option value="">All risks</option>
            {["CRITICAL", "HIGH", "INFO"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {rows.map((r) => (
          <article key={r.id} className="panel">
            <Finding p={p} r={r} />
          </article>
        ))}
        {!rows.length && <p>No matching findings.</p>}
      </div>
    </div>
  );
}
