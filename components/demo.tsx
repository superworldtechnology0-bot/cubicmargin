"use client";
import Link from "next/link";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { example, estimate, dollars, percent } from "@/lib/margin";
import { Button } from "./ui/button";
export function Demo() {
  const [height, set] = useState(example.height);
  const r = estimate({ ...example, height }),
    base = estimate(example);
  return (
    <div className="grid items-center gap-10 md:grid-cols-2 lg:gap-20">
      <div>
        <span className="kicker">Interactive demo</span>
        <h2 className="heading mt-4">What’s an inch worth?</h2>
        <p className="mt-4 max-w-md leading-relaxed text-muted-foreground">
          Try a shorter box for a 6 lb order. The sale price stays at $80 and
          the rate is $1.50 per billable pound.
        </p>
        <div className="mt-7 max-w-md">
          <label htmlFor="height" className="row font-semibold">
            Box height<span className="text-primary">{height} in</span>
          </label>
          <input
            id="height"
            type="range"
            min="3"
            max="16"
            step="1"
            value={height}
            onChange={(e) => set(Number(e.target.value))}
            className="mt-3 h-5 w-full cursor-pointer accent-primary"
          />
          <div className="row sub">
            <span>3 in</span>
            <span>16 in</span>
          </div>
        </div>
        <Button
          asChild
          variant="link"
          className="mt-4 px-0 text-base has-[>svg]:px-0"
        >
          <Link href={"/calculator?height=" + height}>
            Open in calculator <ArrowRight />
          </Link>
        </Button>
      </div>
      <div
        className="rounded-2xl bg-foreground p-7 text-white md:p-10"
        aria-live="polite"
      >
        <div className="row">
          <span className="text-slate-300">Profit per order</span>
          <span className="rounded-md bg-white/10 px-3 py-1.5 text-sm">
            {percent(r.margin)} margin
          </span>
        </div>
        <div className="mt-2 text-5xl font-semibold tracking-tight">
          {dollars(r.net)}
        </div>
        <div className="mt-6 grid gap-3 border-t border-white/20 pt-6">
          {[
            ["Box size", `16 × 12 × ${height} in`],
            ["Billable weight", r.bill + " lb"],
            ["Shipping cost", dollars(r.shipping)],
            ["Profit change vs. 10 in", dollars(r.net - base.net)],
          ].map(([k, v]) => (
            <div key={k} className="row">
              <span className="text-slate-300">{k}</span>
              <strong>{v}</strong>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
