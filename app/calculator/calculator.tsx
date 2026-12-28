"use client";
import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import {
  Package,
  Truck,
  Receipt,
  RotateCcw,
  Save,
  Printer,
  ImagePlus,
  Lightbulb,
  ArrowRight,
} from "lucide-react";
import {
  type Spec,
  type Field,
  type Scenario,
  example,
  estimate,
  dollars,
  percent,
  units,
  specSchema,
  switchUnits,
} from "@/lib/margin";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { useWorkspace } from "@/components/workspace";
import { Thumbnail, thumbnail } from "@/components/photo";

export default function Calculator() {
  const params = useSearchParams(),
    { items, ready, user } = useWorkspace();
  const id = params.get("id"),
    height = Number(params.get("height")),
    copy = params.get("copy") === "1";
  const current = items.find((s) => s.id === id);
  if (!ready) return <p>Loading your scenario…</p>;
  if (id && !current)
    return (
      <p>
        Scenario unavailable in this workspace.{" "}
        <Link href="/saved" className="text-primary">
          View saved scenarios
        </Link>
      </p>
    );
  return (
    <Editor
      key={params.toString() + (user?.uid ?? "guest")}
      start={
        current?.spec ?? {
          ...example,
          height:
            height >= 3 && height <= 16 && Number.isInteger(height)
              ? height
              : example.height,
        }
      }
      existing={copy ? undefined : current}
      copy={copy && current ? current.name + " copy" : ""}
    />
  );
}

const labels: Record<Field, string> = {
  length: "Length",
  width: "Width",
  height: "Height",
  weight: "Actual weight",
  divisor: "DIM divisor",
  rate: "Rate per unit",
  base: "Base charge",
  price: "Sale price",
  product: "Product cost",
  packing: "Packaging",
  fee: "Selling fee",
  target: "Target margin",
};
const asText = (s: Spec) =>
  Object.fromEntries(
    (Object.keys(labels) as Field[]).map((k) => [k, String(s[k])]),
  ) as Record<Field, string>;

function Editor({
  start,
  existing,
  copy,
}: {
  start: Spec;
  existing?: Scenario & { image?: string };
  copy: string;
}) {
  const { user, save, ready, error } = useWorkspace(),
    router = useRouter();
  const [fields, set] = useState(() => asText(start)),
    [metric, change] = useState(start.metric);
  const [name, rename] = useState(existing?.name ?? copy.slice(0, 70)),
    [open, toggle] = useState(false);
  const [busy, wait] = useState(false),
    [message, say] = useState(""),
    [image, attach] = useState<string | null>();
  const parsed = specSchema.safeParse({
    metric,
    ...Object.fromEntries(
      Object.entries(fields).map(([k, v]) => [
        k,
        v.trim() === "" ? NaN : Number(v),
      ]),
    ),
  });
  const spec = parsed.data,
    invalid = parsed.error?.issues.map((i) => i.path[0]);
  const { size, mass } = units({ ...start, metric });
  const hasPhoto = image === undefined ? !!existing?.photo : !!image;
  function apply(s: Spec) {
    set(asText(s));
    change(s.metric);
  }
  function input(k: Field, suffix = "$") {
    const bad = invalid?.includes(k);
    return (
      <label className="min-w-0 text-sm font-medium" key={k}>
        {k === "rate" ? "Rate per " + mass : labels[k]}
        <div className="relative mt-2">
          <Input
            name={k}
            type="number"
            step={k === "divisor" ? 1 : 0.01}
            inputMode="decimal"
            autoComplete="off"
            aria-invalid={bad || undefined}
            value={fields[k]}
            onChange={(e) => set({ ...fields, [k]: e.target.value })}
            className="h-11 bg-white pr-9 text-base md:text-base"
          />
          <span
            aria-hidden
            className="pointer-events-none absolute top-3 right-3 text-sm text-muted-foreground"
          >
            {suffix}
          </span>
        </div>
        {bad && (
          <span className="mt-1 block text-xs text-destructive">
            {k === "divisor"
              ? "Enter an integer from 1 to 50,000."
              : (k === "fee" || k === "target"
                  ? "0–99"
                  : k === "weight"
                    ? "0.01–10,000"
                    : ["length", "width", "height"].includes(k)
                      ? "0.01–500"
                      : k === "price"
                        ? "0.01–1,000,000"
                        : "0–1,000,000") + " · Up to 2 decimals"}
          </span>
        )}
      </label>
    );
  }
  async function submit() {
    if (!spec || !name.trim()) return;
    wait(true);
    say("");
    try {
      const id = existing?.id ?? crypto.randomUUID();
      await save(
        { name: name.trim(), id, updated: Date.now(), spec, photo: hasPhoto },
        image,
      );
      toggle(false);
      router.push("/saved");
    } catch (e) {
      say(e instanceof Error ? e.message : "Unable to save. Try again.");
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <div className="mb-7 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="heading break-words">
            {existing?.name ?? "Margin calculator"}
          </h1>
          <p className="sub mt-2">
            {existing || copy
              ? "Adjust this scenario and save your changes."
              : "Start with this example or enter your own numbers."}{" "}
            All prices in USD.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => apply(start)}>
            <RotateCcw />
            Reset
          </Button>
          <Button
            aria-label="Print report"
            variant="outline"
            disabled={!spec}
            onClick={() => window.print()}
          >
            <Printer />
          </Button>
          <Button
            disabled={!spec || !ready || !!error}
            onClick={() => toggle(true)}
          >
            <Save />
            {existing ? "Save changes" : "Save scenario"}
          </Button>
        </div>
      </div>
      <div className="print-grid grid items-start gap-6 lg:grid-cols-[1.45fr_1fr]">
        <div className="grid gap-5">
          <section className="panel">
            <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
              <h2 className="section-title">
                <Package />
                Package details
              </h2>
              <Tabs
                value={metric ? "metric" : "us"}
                onValueChange={() => {
                  if (spec) apply(switchUnits(spec));
                }}
              >
                <TabsList aria-label="Measurement units">
                  <TabsTrigger value="us" disabled={!spec}>
                    in / lb
                  </TabsTrigger>
                  <TabsTrigger value="metric" disabled={!spec}>
                    cm / kg
                  </TabsTrigger>
                </TabsList>
              </Tabs>
            </div>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              {input("length", size)}
              {input("width", size)}
              {input("height", size)}
              {input("weight", mass)}
            </div>
            <p className="sub mt-4">
              Switching units converts measurements and rates, then resets the
              carrier divisor.
            </p>
          </section>
          <section className="panel">
            <h2 className="section-title mb-6">
              <Truck />
              Shipping rate
            </h2>
            <div className="grid gap-4 sm:grid-cols-3">
              {input("divisor", "")}
              {input("rate")}
              {input("base")}
            </div>
            <p className="sub mt-4">
              Use your carrier’s divisor ({size}³/{mass}). Include fixed
              surcharges in the base charge. For flat-rate shipping, set the
              rate per {mass} to zero.
            </p>
          </section>
          <section className="panel">
            <h2 className="section-title mb-6">
              <Receipt />
              Order economics
            </h2>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
              {input("price")}
              {input("product")}
              {input("packing")}
              {input("fee", "%")}
              {input("target", "%")}
            </div>
            <p className="sub mt-4">
              Include shipping paid by the customer in your sale price. Add
              other fixed costs to the product cost.
            </p>
          </section>
        </div>
        <aside className="grid gap-4 lg:sticky lg:top-5" aria-live="polite">
          {spec ? (
            <Results spec={spec} />
          ) : (
            <div className="panel">
              Check the highlighted fields to see your margin.
            </div>
          )}
        </aside>
      </div>
      <Dialog
        open={open}
        onOpenChange={(v) => {
          if (!busy) {
            toggle(v);
            say("");
          }
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {existing ? "Save changes" : "Save scenario"}
            </DialogTitle>
            <DialogDescription>
              {user
                ? "Save to your private library."
                : "This scenario will be stored in this browser."}
            </DialogDescription>
          </DialogHeader>
          <form
            className="grid gap-5"
            onSubmit={(e) => {
              e.preventDefault();
              submit();
            }}
          >
            <label className="text-sm font-medium">
              Scenario name
              <Input
                className="mt-2"
                autoFocus
                autoComplete="off"
                name="scenario"
                maxLength={70}
                required
                value={name}
                onChange={(e) => rename(e.target.value)}
                placeholder="Ceramic mug · small box"
              />
            </label>
            <div className="flex flex-wrap items-center gap-3">
              {hasPhoto && (
                <Thumbnail
                  id={existing?.id ?? ""}
                  image={image ?? existing?.image}
                  photo
                />
              )}
              <label className="relative flex cursor-pointer items-center gap-2 rounded-lg border p-3 text-sm focus-within:ring-2">
                <ImagePlus size={17} />
                {hasPhoto ? "Replace photo" : "Add photo"}
                <input
                  className="sr-only"
                  type="file"
                  disabled={busy}
                  accept="image/png,image/jpeg,image/webp"
                  onChange={async (e) => {
                    const file = e.target.files?.[0];
                    e.target.value = "";
                    if (!file) return;
                    wait(true);
                    say("");
                    try {
                      attach(await thumbnail(file));
                    } catch {
                      say("Choose a PNG, JPEG or WebP file up to 5 MB.");
                    } finally {
                      wait(false);
                    }
                  }}
                />
              </label>
              {hasPhoto && (
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => {
                    attach(null);
                    say("");
                  }}
                >
                  Remove
                </Button>
              )}
            </div>
            {message && (
              <p role="alert" className="text-sm text-destructive">
                {message}
              </p>
            )}
            <Button disabled={busy || !name.trim()}>
              {busy
                ? "Saving…"
                : existing
                  ? "Update scenario"
                  : "Save to library"}
            </Button>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
}
function Results({ spec: s }: { spec: Spec }) {
  const r = estimate(s),
    { size, mass } = units(s);
  const rows = [
    ["Actual weight (rounded)", r.actual + " " + mass],
    ["Dimensional weight", r.dim + " " + mass],
    ["Billable weight", r.bill + " " + mass],
    ["Estimated shipping", dollars(r.shipping)],
    ["Selling fee", dollars(r.fees)],
    ["Break-even price", dollars(r.breakEven)],
    [
      "Price for " + s.target + "% margin",
      r.targetPrice === null ? "Unreachable" : dollars(r.targetPrice),
    ],
  ];
  return (
    <>
      <div className="panel overflow-hidden p-0 md:p-0">
        <div className="bg-foreground p-6 text-white print:bg-white print:text-black">
          <div className="row">
            <h2 className="text-base font-medium tracking-normal">
              Profit per order
            </h2>
            <span
              className={
                "rounded-md bg-white/10 px-2.5 py-1.5 text-sm font-semibold " +
                (r.margin < 0 ? "text-red-200" : "")
              }
            >
              {percent(r.margin)}
            </span>
          </div>
          <div className="num my-2 text-4xl font-semibold tracking-tight">
            {dollars(r.net)}
          </div>
          <p className="text-sm text-slate-300 print:text-black">
            {r.margin >= s.target
              ? "Target margin reached"
              : percent(s.target - r.margin).slice(0, -1) +
                " percentage points below target"}
          </p>
        </div>
        <dl className="px-6 py-3">
          {rows.map(([k, v], i) => (
            <div
              key={k}
              className={
                "row py-3 text-sm " +
                ([2, 4].includes(i) ? "border-b pb-5" : "")
              }
            >
              <dt className="text-muted-foreground">{k}</dt>
              <dd className="num text-right font-semibold">{v}</dd>
            </div>
          ))}
        </dl>
      </div>
      <div className="rounded-xl border border-blue-200 bg-accent p-5 text-sm leading-relaxed">
        <h3 className="mb-2 flex items-center gap-2 text-base font-semibold tracking-tight text-accent-foreground">
          <Lightbulb size={18} />
          Packaging insight
        </h3>
        {r.penalty > 0
          ? `Box size adds ${dollars(r.penalty)} per order. ` +
            (r.limit > 0
              ? `With the same footprint and weight, a height of ${r.limit} ${size} or less removes that extra cost if your product fits.`
              : "Try a smaller footprint.")
          : "A smaller box alone won’t reduce this estimated rate. Try adjusting the weight or carrier rate."}
      </div>
      <p className="sub">
        Estimates use whole {mass} rounded up. Confirm carrier rates before
        purchasing a label.
      </p>
      <Link
        className="no-print flex items-center gap-2 text-sm font-semibold text-primary"
        href="/compare"
      >
        Compare saved scenarios <ArrowRight size={16} />
      </Link>
    </>
  );
}
