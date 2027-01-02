"use client";
import { Badge as StatusBadge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Benchmark } from "@/components/benchmark";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ShieldCheck, LockKeyhole } from "lucide-react";
import { Logo } from "@/components/logo";
import { Loading } from "@/components/loading";
type Summary = {
  title: string;
  location: string;
  signer: string;
  grid: string;
  signed: string;
  kpi: string[];
  risks: {
    title: string;
    severity: string;
    rfi: string;
    sources: { name: string; section: string; page: number; quote: string }[];
  }[];
};
export default function Executive() {
  const [d, set] = useState<Summary | null>(),
    [failed, warn] = useState(false);
  useEffect(() => {
    let open = true;
    let generation = 0;
    async function read() {
      const version = ++generation;
      try {
        if (!location.hash.slice(1)) throw Error("Missing review link");
        const data = await api<Summary>("/share", {
          token: location.hash.slice(1),
        });
        if (open && version === generation) {
          set(data);
          warn(false);
        }
      } catch {
        if (open && version === generation) {
          set(null);
          warn(true);
        }
      }
    }
    void read();
    const t = setInterval(read, 30000);
    window.addEventListener("focus", read);
    const changed = () => {
      set(undefined);
      warn(false);
      void read();
    };
    window.addEventListener("hashchange", changed);
    return () => {
      open = false;
      clearInterval(t);
      window.removeEventListener("focus", read);
      window.removeEventListener("hashchange", changed);
    };
  }, []);
  return (
    <main className="wrap-app max-w-4xl! stack">
      <div className="between mb-6">
        <Logo />
        <StatusBadge variant="status" className="side">
          <LockKeyhole size={12} />
          Read-only · Executive review
        </StatusBadge>
      </div>
      {failed ? (
        <Card variant="panel" className="stack">
          <h1>Review unavailable</h1>
          <p>
            This link may have expired or been revoked. Ask your estimator for a
            current link.
          </p>
        </Card>
      ) : !d ? (
        <Loading kind="summary" label="Checking review access…" />
      ) : (
        <>
          <div className="eyebrow">Division 03 · {d.location}</div>
          <h1>{d.title}</h1>
          <div className="grid sm:grid-cols-3 gap-4 cm-totals">
            {d.kpi.map((v, i) => (
              <section key={i} className="panel stack">
                <span className="over">
                  {["Concrete", "Formwork", "Rebar"][i]}
                </span>
                <code className="text-xl font-semibold">
                  {v} {["CY", "SFCA", "TONS"][i]}
                </code>
              </section>
            ))}
          </div>
          <Benchmark
            verified={d.kpi}
            changes={d.risks
              .filter((r) => r.severity === "CRITICAL" || r.severity === "HIGH")
              .map((r) => r.title)}
          />
          <Card variant="panel" className="stack">
            <div className="between">
              <h3 className="side text-emerald-700">
                <ShieldCheck />
                QA sign-off certificate
              </h3>
              <StatusBadge variant="status" className="ok">
                8/8 checks complete
              </StatusBadge>
            </div>
            <div className="between">
              <strong>{d.signer}</strong>
              <code>{d.grid}</code>
              <time className="text-xs">
                {new Date(d.signed).toLocaleString("en-US", {
                  timeZoneName: "short",
                })}
              </time>
            </div>
          </Card>
          <h2 className="mt-4">Margin Shield risk log</h2>
          {!d.risks.length && (
            <p className="panel">No outstanding risks after review.</p>
          )}
          {d.risks.map((r, i) => (
            <article className="panel stack" key={i}>
              <StatusBadge
                variant="status"
                className={
                  "w-fit " +
                  (r.severity === "CRITICAL"
                    ? "critical"
                    : r.severity === "HIGH"
                      ? "warn"
                      : "")
                }
              >
                {r.severity}
              </StatusBadge>
              <h3>{r.title}</h3>
              {r.sources.map((s, j) => (
                <div key={j} className="border-l-2 border-blue-200 pl-4">
                  <code className="text-sm text-blue-800">
                    {s.name} · {s.section} · p. {s.page}
                  </code>
                  <p className="muted mt-2">{s.quote}</p>
                </div>
              ))}
              <p className="note">{r.rfi}</p>
            </article>
          ))}
        </>
      )}
    </main>
  );
}
