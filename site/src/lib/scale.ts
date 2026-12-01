// Small helpers every graphic shares, so two pictures of the same numbers agree.

/** Cut points that split sorted values into `parts` equal groups. */
export function quantileBreaks(values: number[], parts = 5): number[] {
  const v = [...values].sort((a, b) => a - b);
  if (!v.length) return [];
  return Array.from({ length: parts - 1 }, (_, i) => v[Math.min(v.length - 1, Math.floor(((i + 1) / parts) * v.length))]);
}
/** Which group a value falls in. No value (most still open) counts as the slowest group. */
export const binOf = (breaks: number[], d: number | null | undefined) => (d == null ? breaks.length : breaks.filter((b) => d > b).length);

/** A round number at or above `max` that makes a sensible top for an axis of days. */
export function niceTop(max: number): number {
  for (const step of [1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120, 180, 270, 365, 540, 730]) if (step >= max) return step;
  return Math.ceil(max / 365) * 365;
}
/** Map a value in 0..top onto a pixel span. */
export const linear = (top: number, from: number, to: number) => (v: number) => from + (Math.min(Math.max(v, 0), top) / top) * (to - from);
