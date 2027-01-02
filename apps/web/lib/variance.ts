import Decimal from "decimal.js";

export function compareEstimate(verified: string, input: string) {
  const text = input.trim();
  if (!text) return null;
  if (!/^(?:\d{1,12}|\d{1,3}(?:,\d{3}){1,3})(?:\.\d{1,6})?$/.test(text))
    return { error: "Enter a nonnegative number." };
  const own = new Decimal(text.replaceAll(",", ""));
  const difference = new Decimal(verified.replaceAll(",", "")).minus(own);
  function fmt(value: Decimal) {
    const rounded = value.toDecimalPlaces(2, Decimal.ROUND_HALF_UP);
    return (rounded.gt(0) ? "+" : "") + rounded.toFixed(2);
  }
  return {
    delta: fmt(difference),
    percent: own.isZero() ? "N/A" : fmt(difference.div(own).times(100)) + "%",
  };
}
