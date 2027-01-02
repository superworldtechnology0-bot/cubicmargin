import { Skeleton } from "./ui/skeleton";
import { Card } from "@/components/ui/card";
type Shape = "form" | "rows" | "summary" | "workbench";
export function Loading({
  label = "Opening workspace…",
  kind = "rows",
}: {
  label?: string;
  kind?: Shape;
}) {
  const rows = kind === "rows";
  const nested = kind === "form" || label === "Loading bids…";
  return (
    <div
      className={nested ? "w-full" : "wrap-app"}
      role="status"
      aria-busy="true"
    >
      <span className="sr-only">{label}</span>
      <div aria-hidden className="grid min-w-0 gap-4 motion-safe:animate-pulse">
        {!nested && (
          <Skeleton className="h-9 w-2/3 max-w-96 rounded-md bg-slate-200 mb-2" />
        )}
        {kind === "summary" && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <Card variant="panel" className="h-28" key={i} />
            ))}
          </div>
        )}
        <div
          className={kind === "workbench" ? "grid gap-5 lg:grid-cols-2" : ""}
        >
          {kind === "workbench" && (
            <div className="rounded-xl border bg-slate-100 h-[40vh] lg:h-[65vh]" />
          )}
          <div
            className={
              kind === "form"
                ? "grid gap-4"
                : "panel p-0! overflow-hidden divide-y"
            }
          >
            {rows && <div className="h-12 bg-slate-100" />}
            {Array.from({ length: kind === "workbench" ? 5 : 4 }, (_, i) => (
              <div
                key={i}
                className={
                  kind === "form"
                    ? "h-20 rounded-md bg-slate-100"
                    : "grid grid-cols-[2fr_1fr_1fr] gap-4 items-center p-6"
                }
              >
                {kind !== "form" && (
                  <>
                    <div className="space-y-3">
                      <Skeleton className="rounded bg-slate-100 w-5/6 h-5" />
                      <Skeleton className="rounded bg-slate-100 w-3/5 h-3" />
                    </div>
                    <Skeleton className="rounded bg-slate-100 h-4" />
                    <Skeleton className="rounded bg-slate-100 h-6 w-3/4" />
                  </>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
