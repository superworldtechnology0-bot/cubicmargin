import { z } from "zod";

const money = z.number().min(0).max(1000000).multipleOf(0.01);
const dimension = z.number().min(0.01).max(500).multipleOf(0.01);
export const specSchema = z.object({
  metric: z.boolean(),
  length: dimension,
  width: dimension,
  height: dimension,
  weight: z.number().min(0.01).max(10000).multipleOf(0.01),
  divisor: z.number().int().min(1).max(50000),
  rate: money,
  base: money,
  price: money.min(0.01),
  product: money,
  packing: money,
  fee: z.number().min(0).max(99).multipleOf(0.01),
  target: z.number().min(0).max(99).multipleOf(0.01),
});
export type Spec = z.infer<typeof specSchema>;
export type Field = Exclude<keyof Spec, "metric">;
export const example: Spec = {
  metric: false,
  length: 16,
  width: 12,
  height: 10,
  weight: 6,
  divisor: 139,
  rate: 1.5,
  base: 0,
  price: 80,
  product: 36,
  packing: 2,
  fee: 5,
  target: 30,
};
export const recordSchema = z.object({
  id: z.string().uuid(),
  name: z.string().trim().min(1).max(70),
  spec: specSchema,
  updated: z.number().int().nonnegative().max(8640000000000000),
  photo: z.boolean(),
});
export type Scenario = z.infer<typeof recordSchema>;
export const units = (s: Spec) =>
  s.metric ? { size: "cm", mass: "kg" } : { size: "in", mass: "lb" };
export const dollars = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 2,
}).format;
export const percent = (n: number) => n.toFixed(1) + "%";
export function switchUnits(s: Spec): Spec {
  const x = s.metric ? 1 / 2.54 : 2.54,
    m = s.metric ? 1 / 0.45359237 : 0.45359237;
  const round = (v: number) => Math.round(v * 100) / 100;
  return {
    ...s,
    metric: !s.metric,
    length: round(s.length * x),
    width: round(s.width * x),
    height: round(s.height * x),
    weight: round(s.weight * m),
    rate: round(s.rate / m),
    divisor: s.metric ? 139 : 5000,
  };
}

export function estimate(s: Spec) {
  // Hundredths of a unit keep exact divisibility at billing thresholds.
  const hundred = (x: number) => Math.round(x * 100);
  const volume = hundred(s.length) * hundred(s.width) * hundred(s.height);
  const dim = Math.ceil(volume / (1000000 * s.divisor));
  const actual = Math.ceil(s.weight),
    bill = Math.max(dim, actual);
  const freight = hundred(s.base) + bill * hundred(s.rate);
  const fixed = freight + hundred(s.product) + hundred(s.packing);
  const sale = hundred(s.price),
    fee = Math.round((sale * hundred(s.fee)) / 10000);
  const net = sale - fixed - fee;
  const divisor = 10000 - hundred(s.fee) - hundred(s.target);
  const targetPrice =
    divisor <= 0 ? null : Math.ceil((fixed * 10000) / divisor) / 100;
  return {
    dim,
    actual,
    bill,
    volume: volume / 1e6,
    shipping: freight / 100,
    net: net / 100,
    fees: fee / 100,
    margin: (net * 100) / sale,
    targetPrice,
    breakEven: Math.ceil((fixed * 10000) / (10000 - hundred(s.fee))) / 100,
    penalty: ((bill - actual) * hundred(s.rate)) / 100,
    limit:
      Math.floor(
        (actual * s.divisor * 1000000) / (hundred(s.length) * hundred(s.width)),
      ) / 100,
  };
}

export function csv(records: Scenario[]) {
  const columns = [
    "Name",
    "Date (UTC)",
    "Dimensions unit",
    "Weight unit",
    "Length",
    "Width",
    "Height",
    "Weight",
    "DIM divisor",
    "Rate USD",
    "Base USD",
    "Sale USD",
    "Product USD",
    "Packing USD",
    "Fee %",
    "Target %",
    "Billable weight",
    "Shipping USD",
    "Profit USD",
    "Margin %",
  ];
  const rows = records.map(({ name, updated, spec: s }) => {
    const r = estimate(s),
      u = units(s);
    const title = /^[=+@-]/.test(name.trim()) ? "'" + name : name;
    return [
      title,
      new Date(updated).toISOString(),
      u.size,
      u.mass,
      s.length,
      s.width,
      s.height,
      s.weight,
      s.divisor,
      s.rate,
      s.base,
      s.price,
      s.product,
      s.packing,
      s.fee,
      s.target,
      r.bill,
      r.shipping,
      r.net,
      r.margin.toFixed(2),
    ];
  });
  return [columns, ...rows]
    .map((row) =>
      row.map((v) => '"' + String(v).replaceAll('"', '""') + '"').join(","),
    )
    .join("\r\n");
}
