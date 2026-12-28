import { test } from "node:test";
import assert from "node:assert/strict";
import {
  estimate,
  example,
  specSchema,
  csv,
  switchUnits,
} from "../lib/margin.ts";
test("dimensional weight, extra shipping, fees and profit", () => {
  const r = estimate(example);
  assert.equal(r.bill, 14);
  assert.equal(r.shipping, 21);
  assert.equal(r.fees, 4);
  assert.equal(r.net, 17);
  assert.equal(r.margin, 21.25);
  assert.equal(r.penalty, 12);
  assert.equal(r.breakEven, 62.11);
  assert.equal(r.targetPrice, 90.77);
  assert.equal(estimate({ ...example, height: r.limit }).penalty, 0);
});
test("actual weight takes precedence and rounds up", () => {
  const r = estimate({ ...example, weight: 14.01 });
  assert.equal(r.bill, 15);
  assert.equal(r.penalty, 0);
});
test("flat rates, negative profit and impossible target", () => {
  const r = estimate({
    ...example,
    base: 10,
    rate: 0,
    price: 25,
    fee: 10,
    target: 90,
  });
  assert.equal(r.shipping, 10);
  assert.equal(r.net, -25.5);
  assert.equal(r.targetPrice, null);
});
test("reject invalid values and excess precision", () => {
  for (const bad of [
    { fee: 100 },
    { price: 0 },
    { divisor: 0 },
    { weight: -1 },
    { length: NaN },
    { rate: 0.001 },
    { target: 120 },
  ]) {
    assert.equal(specSchema.safeParse({ ...example, ...bad }).success, false);
  }
});
test("metric conversion and exact billing threshold", () => {
  const metric = switchUnits(example);
  assert.equal(metric.divisor, 5000);
  assert.equal(metric.length, 40.64);
  assert.equal(
    estimate({ ...metric, length: 50, height: 10, width: 20 }).dim,
    2,
  );
});
test("quoted exports protect text fields from spreadsheet formulas", () => {
  const result = csv([
    { name: '=SUM("2")', id: "test", spec: example, updated: 0, photo: false },
  ]);
  assert.ok(result.includes(`"'=SUM(""2"")"`));
});
