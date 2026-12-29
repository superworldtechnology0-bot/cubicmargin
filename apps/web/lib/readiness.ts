export type Metrics = {
  sheets: number;
  calibrated: number;
  grounded: number;
  citations: number;
  critical: number;
  checks: number;
  measured: boolean;
};
export function readiness(s: Metrics, done = s.checks) {
  return Math.round(
    ((s.sheets ? s.calibrated / s.sheets : 0) +
      (s.citations ? s.grounded / s.citations : s.sheets ? 1 : 0) +
      (s.measured && s.critical === 0 ? 1 : 0) +
      done / 8) *
      25,
  );
}
export function timeLeft(due: string, now: number) {
  const mins = Math.ceil((Date.parse(due) - now) / 60000);
  const days = Math.floor(mins / 1440);
  const hours = Math.floor(mins / 60) % 24;
  return {
    urgent: mins <= 720,
    label:
      mins <= 0
        ? "Past due"
        : days > 0
          ? days + "d " + hours + "h"
          : hours + "h " + (mins % 60) + "m",
  };
}
