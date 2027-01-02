"use client";

import { useState } from "react";
import dynamic from "next/dynamic";
import {
  ArrowDownToLine,
  Copy,
  RotateCcw,
  ArrowRight,
  Layers3,
} from "lucide-react";
import { api, message } from "@/lib/api";
import dock from "@/lib/dock.json";
import { Button } from "./ui/button";
import { Label } from "./ui/label";
import { Input } from "./ui/input";
import { Switch } from "./ui/switch";
import { Card } from "./ui/card";
import { Spinner } from "./ui/spinner";
import { copyText } from "./release";
import { Skeleton } from "./ui/skeleton";
import "./lab.css";
const SlabModel = dynamic(
  () => import("./slab-model").then((m) => m.SlabModel),
  {
    loading: () => (
      <Skeleton className="aspect-[640/434] w-full bg-slate-700" />
    ),
  },
);

const labels = {
  area: "Revised area",
  before: "Original thickness",
  after: "New thickness",
  waste: "Waste",
};
type Inputs = typeof dock.inputs;
type Result = typeof dock.result;

export function SlabLab({ standalone = false }: { standalone?: boolean }) {
  const [fields, change] = useState<Inputs>(dock.inputs);
  const [run, update] = useState(dock);
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");

  const dirty = Object.keys(fields).some(
    (k) => fields[k as keyof Inputs] !== run.inputs[k as keyof Inputs],
  );
  const { result: r, inputs } = run;
  const ready = !dirty && !busy && !error;
  const caption =
    Number(r.delta) > 0
      ? "Added thickness"
      : Number(r.delta) < 0
        ? "Removed thickness"
        : "No change";
  const note = `Slab revision • ${inputs.area} SF\n${inputs.before}″ → ${inputs.after}″\nNet volume: ${r.original} CY → ${r.revised} CY (${r.delta} CY)\nWith ${inputs.waste}% waste: ${r.revised_gross} CY revised (${r.gross} CY change)\n${r.warning ? r.warning + "\n" : ""}Planning calculation only. Verify the revised limits and details against the plans.`;
  function exportSheet() {
    const header =
      "Area SF,Original IN,New IN,Waste %,Original CY,Revised CY,Net change CY,Gross revised CY,Gross change CY";
    const line = [
      inputs.area.replaceAll(",", ""),
      r.before_inches,
      r.after_inches,
      inputs.waste,
      r.original,
      r.revised,
      r.delta,
      r.revised_gross,
      r.gross,
    ]
      .map((v) => v.replace(/^\+/, ""))
      .join(",");
    const url = URL.createObjectURL(
      new Blob([header + "\r\n" + line + "\r\n"], { type: "text/csv" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "CubicMargin-Slab-Change.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function input(key: keyof Inputs, unit: string) {
    return (
      <div key={key} className={"field-" + key}>
        <Label htmlFor={"lab-" + key}>{labels[key]}</Label>
        <div className="lab-input">
          <Input
            id={"lab-" + key}
            name={key}
            value={fields[key]}
            maxLength={key === "area" ? 24 : key === "waste" ? 8 : 32}
            autoComplete="off"
            required
            inputMode={key === "area" || key === "waste" ? "decimal" : "text"}
            disabled={busy}
            onChange={(e) => {
              fail("");
              change({ ...fields, [key]: e.target.value });
            }}
          />
          <span>{unit}</span>
        </div>
      </div>
    );
  }
  const Heading = standalone ? "h1" : "h2";
  return (
    <section className="lab frame" id="lab" aria-labelledby="lab-title">
      <div className="lab-heading">
        <div>
          <div className="folio">
            <i />
            Slab change calculator
          </div>
          <Heading id="lab-title">What does the change add?</Heading>
        </div>
        <p>
          Start with the Apex dock revision or enter your own slab area and
          thicknesses. Compare concrete volumes before you update your bid.
        </p>
      </div>
      <Card className="lab-card">
        <div className="cutaway">
          <div className="between">
            <div className="side">
              <Layers3 size={17} />
              Slab section
            </div>
            <span className="sample-caption">
              {dirty
                ? "Last calculation"
                : inputs.area === dock.inputs.area &&
                    inputs.before === "6" &&
                    inputs.after === "8"
                  ? "Apex sample"
                  : "Your comparison"}
            </span>
          </div>
          <SlabModel
            before={Number(r.before_inches)}
            after={Number(r.after_inches)}
          />
          <div className="between text-xs text-blue-100">
            <div className="side">
              <span className="key-color" />
              {caption}
            </div>
            <span>Depth exaggerated</span>
          </div>
        </div>
        <form
          className="calc"
          onSubmit={async (e) => {
            e.preventDefault();
            fail("");
            wait(true);
            try {
              const result = await api<Result>("/tools/slab-change", fields);
              update({ inputs: fields, result });
            } catch (err) {
              fail(message(err));
            } finally {
              wait(false);
            }
          }}
        >
          <div className="between">
            <strong>Compare revisions</strong>
            <Button
              type="button"
              size="sm"
              variant="ghost"
              disabled={busy}
              onClick={() => {
                fail("");
                change(dock.inputs);
                update(dock);
              }}
            >
              <RotateCcw />
              Reset sample
            </Button>
          </div>
          <div className="measure-fields">
            {input("area", "SF")}
            <div className="waste-field">
              <Label htmlFor="lab-waste">Include 5% waste</Label>
              <Switch
                id="lab-waste"
                disabled={busy}
                checked={fields.waste === "5"}
                onCheckedChange={(v) => {
                  fail("");
                  change({ ...fields, waste: v ? "5" : "0" });
                }}
              />
            </div>
            {input("before", "in")}
            {input("after", "in")}
          </div>
          <p className="calc-help">
            Inches only. Enter a fraction as <code>6 1/2</code>.
          </p>
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          <div className="calc-result" role="status" aria-live="polite">
            {ready ? (
              <>
                <div>
                  <span>
                    {inputs.waste === "0"
                      ? "Net change"
                      : "Change with 5% waste"}
                  </span>
                  <strong>{inputs.waste === "0" ? r.delta : r.gross} CY</strong>
                </div>
                <p>
                  Net volume
                  <br />
                  <code>
                    {r.original} → {r.revised} CY
                  </code>
                </p>
              </>
            ) : (
              <span>
                {busy
                  ? "Calculating…"
                  : "Calculate to update the section and quantities."}
              </span>
            )}
          </div>
          {ready && r.warning && (
            <p className="warn text-sm rounded-lg p-2">{r.warning}</p>
          )}
          {ready && inputs.waste !== "0" && (
            <p className="calc-help">
              Net change <code>{r.delta} CY</code> · Revised with waste{" "}
              <code>{r.revised_gross} CY</code>
            </p>
          )}
          {ready ? (
            <div className="side flex-wrap">
              <Button
                type="button"
                className="rounded-full"
                onClick={() => copyText(note)}
              >
                <Copy />
                Copy calculation
              </Button>
              <Button
                type="button"
                className="rounded-full"
                variant="outline"
                onClick={exportSheet}
              >
                <ArrowDownToLine />
                Export CSV
              </Button>
            </div>
          ) : (
            <Button
              type="submit"
              disabled={busy}
              className="rounded-full w-full"
            >
              {busy ? (
                <Spinner />
              ) : (
                <>
                  Calculate change <ArrowRight />
                </>
              )}
            </Button>
          )}
        </form>
      </Card>
      <div className="lab-note">
        Planning check only. The calculation uses the same area for both depths.
        No account, project files, or pricing required.
      </div>
    </section>
  );
}
