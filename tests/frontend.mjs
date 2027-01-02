import test from "node:test";
import assert from "node:assert/strict";
import { lead } from "../apps/web/lib/lead.ts";
import { readiness, timeLeft } from "../apps/web/lib/readiness.ts";
const ready = {
  sheets: 5,
  calibrated: 5,
  grounded: 12,
  citations: 12,
  measured: true,
  critical: 0,
  checks: 8,
};
test("Full ready bid", () => assert.equal(readiness(ready), 100));
test("Missing measurement stays incomplete", () =>
  assert.equal(readiness({ ...ready, measured: false }), 75));
test("Critical quantity anomaly reduces readiness", () =>
  assert.equal(readiness({ ...ready, critical: 1 }), 75));
test("Partial checks count", () => assert.equal(readiness(ready, 4), 88));
test("Incomplete citation review", () =>
  assert.equal(readiness({ ...ready, grounded: 6 }), 88));
const now = Date.parse("2026-10-01T00:00:00Z");
test("Twelve-hour urgency boundary", () =>
  assert.deepEqual(timeLeft("2026-10-01T07:00:00-05:00", now), {
    urgent: true,
    label: "12h 0m",
  }));
test("Past deadline", () =>
  assert.equal(timeLeft("2026-09-30T13:00:00Z", now).label, "Past due"));
test("Distant deadline", () =>
  assert.equal(timeLeft("2026-10-03T01:30:00Z", now).label, "2d 1h"));
const input = {
  name: "Avery",
  email: "a@example.test",
  company: "General concrete",
  bids: "1–4",
  due: "2099-01-01",
  software: "Revu",
};
test("Valid bid lead", () => assert.equal(lead.safeParse(input).success, true));
for (const [field, val] of Object.entries({
  email: "bad",
  bids: "0",
  due: "2000-01-01",
  software: " ",
}))
  test("Reject invalid " + field, () =>
    assert.equal(lead.safeParse({ ...input, [field]: val }).success, false),
  );

import { newestProject } from "../apps/web/lib/revision.ts";
const saved = { id: "local-review", revision: 18, calibrated: 6 };
test("A late poll cannot undo the last successful save", () =>
  assert.equal(
    newestProject(saved, { ...saved, revision: 17, calibrated: 5 }),
    saved,
  ));
test("Later revisions and same-revision progress updates remain visible", () => {
  for (const revision of [18, 19]) {
    const refresh = { ...saved, revision, progress: 100 };
    assert.equal(newestProject(saved, refresh), refresh);
  }
});
test("A different project has an independent revision sequence", () => {
  const other = { id: "another-review", revision: 1 };
  assert.equal(newestProject(saved, other), other);
});
import { compareEstimate } from "../apps/web/lib/variance.ts";
test("Compare the verified amount against the in-house baseline", () =>
  assert.deepEqual(compareEstimate("833.90", "785.50"), {
    delta: "+48.40",
    percent: "+6.16%",
  }));
test("Decimal subtraction and rounding for small inputs", () =>
  assert.deepEqual(compareEstimate("0.1", "0.3"), {
    delta: "-0.20",
    percent: "-66.67%",
  }));
test("A zero estimate has no relative percentage", () =>
  assert.equal(compareEstimate("12", "0").percent, "N/A"));
test("Blank entries stay local and empty", () =>
  assert.equal(compareEstimate("12", " "), null));
test("Non-quantities and signed values are refused", () =>
  assert.ok(
    ["1e4", "42m", "-4", "9,5", "0x4", "NaN"].every(
      (v) => compareEstimate("3", v).error,
    ),
  ));
