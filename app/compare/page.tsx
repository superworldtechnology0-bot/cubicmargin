"use client";
import { useState } from "react";
import Link from "next/link";
import { Printer, ArrowRight } from "lucide-react";
import { useWorkspace } from "@/components/workspace";
import { Button } from "@/components/ui/button";
import {
  type Scenario,
  example,
  estimate,
  units,
  dollars,
  percent,
} from "@/lib/margin";
const samples: Scenario[] = [
  { id: "one", name: "Standard box", spec: example, updated: 0, photo: false },
  {
    id: "two",
    name: "Shorter box",
    spec: { ...example, height: 6 },
    updated: 0,
    photo: false,
  },
];
export default function Compare() {
  const { items, ready } = useWorkspace(),
    [first, left] = useState(""),
    [second, right] = useState("");
  const demo = items.length < 2,
    choices = demo ? samples : items;
  const a = choices.find((i) => i.id === first) ?? choices[0],
    b =
      choices.find((i) => i.id === second && i !== a) ??
      choices.find((i) => i !== a)!;
  const delta = estimate(a.spec).net - estimate(b.spec).net;
  const values = [a, b].map(({ spec: s }) => {
    const u = units(s),
      r = estimate(s);
    return [
      percent(r.margin),
      dollars(r.net),
      dollars(r.shipping),
      r.bill + " " + u.mass,
      [s.length, s.width, s.height].join(" × ") + " " + u.size,
      s.weight + " " + u.mass,
      r.dim + " " + u.mass,
      dollars(s.base),
      dollars(s.rate) + "/" + u.mass,
      dollars(s.price),
      dollars(s.product + s.packing),
      dollars(r.fees),
      dollars(r.breakEven),
    ];
  });
  if (!ready) return <p className="wrap py-12">Loading…</p>;
  return (
    <div className="wrap max-w-4xl py-12">
      <div className="row">
        <h1 className="heading">Compare scenarios</h1>
        <Button
          aria-label="Print comparison"
          variant="outline"
          onClick={() => window.print()}
        >
          <Printer />
        </Button>
      </div>
      <p className="sub mt-3 mb-7">
        {demo
          ? "Example comparison. Save two scenarios to compare your own costs."
          : "Choose two saved scenarios to compare profit per order."}
      </p>
      <div className="mb-5 rounded-xl bg-accent p-5 font-semibold break-words text-accent-foreground">
        {Math.abs(delta) < 0.005
          ? "Both options earn the same profit per order."
          : (delta > 0 ? a : b).name +
            " earns " +
            dollars(Math.abs(delta)) +
            " more per order."}
      </div>
      <div className="panel overflow-hidden p-0 md:p-0">
        <table className="w-full table-fixed text-left text-xs sm:text-base">
          <thead className="bg-slate-50">
            <tr>
              <th className="p-2 sm:p-5">Per order</th>
              {[a, b].map((option, i) => (
                <th className="p-2 sm:p-5" key={i}>
                  {demo ? (
                    <span>{option.name}</span>
                  ) : (
                    <>
                      <select
                        className="w-full rounded-lg border bg-white p-2 print:hidden"
                        aria-label={i ? "Second scenario" : "First scenario"}
                        value={option.id}
                        onChange={(e) => (i ? right : left)(e.target.value)}
                      >
                        {choices.map((c) => (
                          <option
                            key={c.id}
                            disabled={c === (i ? a : b)}
                            value={c.id}
                          >
                            {c.name}
                          </option>
                        ))}
                      </select>
                      <span className="hidden print:block">{option.name}</span>
                    </>
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {[
              "Margin",
              "Profit",
              "Shipping",
              "Billable weight",
              "Box size",
              "Actual weight",
              "DIM weight",
              "Base charge",
              "Rate",
              "Sale price",
              "Product + packing",
              "Selling fee",
              "Break-even price",
            ].map((key, i) => (
              <tr
                key={key}
                className={
                  "border-t " + (i < 2 ? "font-bold text-primary" : "")
                }
              >
                <th scope="row" className="p-2 font-medium sm:px-5 sm:py-3">
                  {key}
                </th>
                {values.map((v, j) => (
                  <td className="num p-2 sm:px-5" key={j}>
                    {v[i]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Button className="mt-6" asChild>
        <Link
          href={
            items.length === 1
              ? "/calculator?id=" + items[0].id + "&copy=1"
              : demo
                ? "/calculator"
                : "/saved"
          }
        >
          {items.length === 1
            ? "Create a variation"
            : demo
              ? "Calculate your margin"
              : "View saved scenarios"}{" "}
          <ArrowRight />
        </Link>
      </Button>
    </div>
  );
}
