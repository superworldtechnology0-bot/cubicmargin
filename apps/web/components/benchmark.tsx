"use client";
import { useState } from "react";
import { ChartNoAxesColumn } from "lucide-react";
import {
  Accordion,
  AccordionItem,
  AccordionContent,
  AccordionTrigger,
} from "./ui/accordion";
import { Input } from "./ui/input";
import { Button } from "./ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "./ui/table";
import { compareEstimate } from "@/lib/variance";

export function Benchmark({
  verified,
  changes,
}: {
  verified: string[];
  changes: string[];
}) {
  const [own, edit] = useState(["", "", ""]);
  return (
    <Accordion
      type="single"
      collapsible
      className="bg-white border rounded-2xl px-4 md:px-6 my-5"
    >
      <AccordionItem value="compare">
        <AccordionTrigger className="text-base items-center font-semibold">
          <span className="side">
            <ChartNoAxesColumn className="text-primary size-5" />
            Benchmark Against Your In-House Estimate
          </span>
        </AccordionTrigger>
        <AccordionContent className="pb-1">
          <p className="muted mb-4">
            Variance is our verified quantity minus your estimate. Percentages
            use your estimate as the baseline. These values stay in this tab.
          </p>
          <Table className="mobile-grid">
            <TableHeader>
              <TableRow>
                {[
                  "Scope",
                  "Verified",
                  "Your estimate",
                  "Δ quantity",
                  "Δ %",
                ].map((t) => (
                  <TableHead key={t}>{t}</TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {["Concrete CY", "Formwork SFCA", "Rebar TONS"].map(
                (label, i) => {
                  const v = compareEstimate(verified[i], own[i]);
                  return (
                    <TableRow key={label}>
                      <TableCell className="mono">{label}</TableCell>
                      <TableCell data-label="Verified">{verified[i]}</TableCell>
                      <TableCell data-label="Your estimate">
                        <div className="grid gap-1">
                          <Input
                            autoComplete="off"
                            inputMode="decimal"
                            aria-label={"Your " + label}
                            className="mono max-w-44"
                            value={own[i]}
                            maxLength={24}
                            onChange={(e) =>
                              edit(
                                own.map((value, n) =>
                                  n === i ? e.target.value : value,
                                ),
                              )
                            }
                            placeholder="0.00"
                          />
                          {v?.error && (
                            <small className="text-red-700">{v.error}</small>
                          )}
                        </div>
                      </TableCell>
                      <TableCell
                        data-label="Δ quantity"
                        className="text-primary"
                      >
                        {v?.delta ?? "—"}
                      </TableCell>
                      <TableCell data-label="Δ %">
                        {v?.percent ?? "—"}
                      </TableCell>
                    </TableRow>
                  );
                },
              )}
            </TableBody>
          </Table>
          {changes.length > 0 && (
            <div className="note mt-4">
              <strong>Check these verified changes first</strong>
              <ul className="list-disc ml-4 mt-2">
                {changes.slice(0, 3).map((x, i) => (
                  <li key={i}>{x}</li>
                ))}
              </ul>
            </div>
          )}
          <Button
            variant="link"
            className="px-0 mt-2"
            onClick={() => edit(["", "", ""])}
          >
            Clear estimates
          </Button>
        </AccordionContent>
      </AccordionItem>
    </Accordion>
  );
}
