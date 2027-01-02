"use client";
import { Badge as StatusBadge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Choice, Option } from "@/components/choice";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

import { useState } from "react";
import { Project, Risk, Citation, fileUrl } from "@/lib/api";
import { copyText } from "./release";
import { Copy, ExternalLink } from "lucide-react";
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
    <div className="grid gap-3 min-w-0">
      <div className="flex flex-wrap gap-2">
        <StatusBadge
          variant="status"
          className={
            r.severity === "CRITICAL"
              ? "critical"
              : r.severity === "HIGH"
                ? "warn"
                : ""
          }
        >
          {r.severity} · {r.category}
        </StatusBadge>
        <StatusBadge variant="status" className={r.verified ? "ok" : "warn"}>
          {r.verified ? "Verified" : "Verify citation"}
        </StatusBadge>
        {jump && <span className="over self-center">{r.state}</span>}
      </div>
      <h3 className="text-base">{r.title}</h3>
      {r.description && r.description !== r.title && (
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
              <Button
                variant="ghost"
                size="plain"
                className="link mono text-xs text-left break-all"
                onClick={() => jump(c)}
              >
                {label}
              </Button>
            ) : (
              <a
                className="link mono text-xs break-words"
                href={fileUrl(p.id, c.file) + "#page=" + c.page}
                target="_blank"
                rel="noreferrer"
              >
                {label}
              </a>
            )}
            <blockquote className="text-slate-600 mt-1 break-words whitespace-pre-line">
              “{c.quote}”
            </blockquote>
          </div>
        );
      })}
      <p className="text-sm">
        <strong>Draft RFI · </strong>
        {r.rfi}
      </p>
      {!jump && r.rfi && (
        <Button
          variant="ghost"
          size="plain"
          type="button"
          className="link w-fit text-sm gap-2"
          onClick={() => copyText(r.rfi)}
        >
          <Copy size={15} />
          Copy Pre-Bid RFI
        </Button>
      )}
    </div>
  );
}
export function Log({ p }: { p: Project }) {
  const [q, set] = useState(""),
    [severity, change] = useState("");
  const rows = p.risks.filter(
    (r) =>
      (!severity || r.severity === severity) &&
      [
        r.title,
        r.description,
        r.impact,
        r.category,
        r.severity,
        r.rfi,
        ...r.citations.flatMap((c) => [
          c.quote,
          c.section,
          "p. " + c.page,
          p.docs.find((d) => d.id === c.file)?.name,
        ]),
      ]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase().trim()),
  );
  return (
    <div>
      <div className="between my-6">
        <h2>Spec &amp; Addendum Risk Log</h2>
        <div className="grid grid-cols-[minmax(0,1fr)_auto] gap-2 w-full sm:w-96">
          <Input
            value={q}
            placeholder="Search findings…"
            type="search"
            aria-label="Search findings"
            onChange={(e) => set(e.target.value)}
          />
          <Choice
            aria-label="Filter by severity"
            value={severity}
            onValueChange={(value) => change(value)}
          >
            <Option value="">All risks</Option>
            {["CRITICAL", "HIGH", "MEDIUM", "INFO"].map((s) => (
              <Option key={s}>{s}</Option>
            ))}
          </Choice>
        </div>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {rows.map((r) => (
          <article key={r.id} className="panel">
            <Finding p={p} r={r} />
          </article>
        ))}
        {!rows.length && (
          <Card variant="panel" className="col-span-full between">
            <p className="muted">
              {p.risks.length
                ? "No matching findings."
                : "No open risks after engineering review."}
            </p>
            {(q || severity) && (
              <Button
                variant="ghost"
                size="plain"
                className="link text-sm"
                onClick={() => {
                  set("");
                  change("");
                }}
              >
                Clear filters
              </Button>
            )}
          </Card>
        )}
      </div>
    </div>
  );
}
