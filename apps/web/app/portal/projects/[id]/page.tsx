"use client";
import { Card } from "@/components/ui/card";
import { Badge as StatusBadge } from "@/components/ui/badge";
import { Benchmark } from "@/components/benchmark";
import { Impacts, Readiness, RFIs, Share } from "@/components/release";
import { Loading } from "@/components/loading";
import { useParams } from "next/navigation";
import Link from "next/link";
import { Download, ShieldCheck } from "lucide-react";
import { Badge, Deadline } from "@/components/shell";
import { steps, names, Project, fileUrl, useData } from "@/lib/api";
import { Log } from "@/components/risks";
import { Button } from "@/components/ui/button";
export default function Center() {
  const { id } = useParams<{ id: string }>(),
    { data: p, error } = useData<Project>("/projects/" + id, true);
  if (!p)
    return error ? (
      <p className="wrap-app error">{error.message}</p>
    ) : (
      <Loading kind="summary" label="Loading project…" />
    );
  const done = p.status === "DELIVERED";
  return (
    <div className="wrap-app">
      <Link href="/portal" className="link text-sm mb-5">
        ← My bids
      </Link>
      <div className="between">
        <div>
          <Badge value={p.status} />
          <h1 className="mt-3">{p.title}</h1>
          <p className="muted mt-2">
            {p.gc} · {p.location}
          </p>
        </div>
        <Deadline p={p} />
      </div>
      <Readiness p={p} />
      {!done && (
        <ol className="my-7 grid sm:grid-cols-3 lg:grid-cols-6 gap-2">
          {steps.map((s, i) => (
            <li
              className={
                "pt-2 border-t-[3px] text-sm font-medium " +
                (i <= steps.indexOf(p.status)
                  ? "border-primary text-primary"
                  : "text-slate-500")
              }
              key={s}
            >
              <code>0{i + 1}</code> {names[i]}
            </li>
          ))}
        </ol>
      )}
      {!done ? (
        <Card variant="panel">
          <h2>Bid package received</h2>
          <p className="muted mt-2">
            {p.error ||
              "Your files will appear here after the engineering team completes all eight QA checks."}
          </p>
          <div className="grid gap-3 mt-5">
            {p.docs.map((d) => (
              <a key={d.id} className="link" href={fileUrl(id, d.id)}>
                {d.name}
              </a>
            ))}
          </div>
        </Card>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 cm-totals">
            {[
              "Total concrete",
              "Total formwork",
              "Total rebar",
              "Risks caught",
            ].map((t, i) => (
              <Card variant="panel" key={t}>
                <div className="muted">{t}</div>
                <div className="mono text-lg lg:text-2xl font-semibold mt-3">
                  {[...p.roll!.kpi, p.risks.length][i]}{" "}
                  <span className="text-sm">
                    {["CY", "SFCA", "TONS", ""][i]}
                  </span>
                </div>
              </Card>
            ))}
          </div>
          <div className="mt-5">
            <Impacts p={p} />
            <Benchmark
              verified={p.roll!.kpi}
              changes={p.risks
                .filter(
                  (r) =>
                    r.verified &&
                    r.state === "approved" &&
                    ["CONFLICT", "ADDENDUM", "PARAMETER"].includes(r.category),
                )
                .map((r) => r.title)}
            />
          </div>
          <Card variant="panel" className="my-5">
            <div className="side text-emerald-700 text-sm font-semibold">
              <ShieldCheck />
              <span>Signed by {p.signer}</span>
              <StatusBadge variant="status" className="ok">
                8/8 checks complete
              </StatusBadge>
              <code className="text-slate-600">{p.grid}</code>
              {p.signed && (
                <time className="text-xs text-slate-500 sm:ml-auto">
                  {new Date(p.signed).toLocaleString("en-US", {
                    timeZoneName: "short",
                  })}
                </time>
              )}
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              {["bundle", "marked", "excel", "report"].map((k, i) => (
                <Button asChild key={k} variant={i ? "outline" : "default"}>
                  <a download href={fileUrl(id, k)}>
                    <Download />
                    {
                      [
                        "Download ZIP bundle",
                        "Marked-Up PDF",
                        "Client Excel Workbook",
                        "1-Page Risk Report PDF",
                      ][i]
                    }
                  </a>
                </Button>
              ))}
            </div>
          </Card>
          <RFIs p={p} />
          <Share p={p} />
          <Log p={p} />
        </>
      )}
    </div>
  );
}
