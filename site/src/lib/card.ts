// The report card's judgments, kept apart from its layout so they can be tested on their own
// and reused (a monthly "what changed" page would ask the same questions).
import type { Area, City, Service, Stat } from "./data";

export type Versus = "slower" | "faster" | "same" | null;
const MIN_GAP_DAYS = 1; // a difference under a day is not called a difference
const MIN_GAP_SHARE = 0.2; // nor is one under a fifth of the wait

/** Is this area clearly slower or faster than its city for one service? Same rule as the equity view. */
export function versusCity(area: Stat, cityStat: Stat): Versus {
  const need = [area.median_days, area.median_lo, area.median_hi, cityStat.median_days, cityStat.median_lo, cityStat.median_hi];
  if (area.suppressed || cityStat.suppressed || need.some((v) => v == null)) return null;
  const gap = area.median_days! - cityStat.median_days!;
  const matters = Math.abs(gap) >= MIN_GAP_DAYS && Math.abs(gap) >= MIN_GAP_SHARE * Math.max(cityStat.median_days!, 0.1);
  const separate = area.median_lo! > cityStat.median_hi! || area.median_hi! < cityStat.median_lo!;
  return separate && matters ? (gap > 0 ? "slower" : "faster") : "same";
}

export interface CardRow { svc: Service; st: Stat; city: Stat; versus: Versus; noted: boolean }

/** The area's busiest services that have enough requests to report, most requested first. */
export function cardRows(c: City, a: Area, max = 8): CardRow[] {
  return c.services
    .filter((svc) => a.services[svc.slug] && !a.services[svc.slug].suppressed)
    .map((svc) => ({ svc, st: a.services[svc.slug], city: svc.city, versus: versusCity(a.services[svc.slug], svc.city), noted: Boolean(c.meta.notes?.services?.[svc.slug]) }))
    .sort((x, y) => y.st.n - x.st.n)
    .slice(0, max);
}

export interface Pick { kind: "deadline" | "slowest" | "backlog" | "versus"; row: CardRow }

/**
 * Up to three figures worth raising at a meeting, each a different service. A service whose
 * figure carries a caution is never picked: it prints in the table with its caution instead.
 */
export function picks(rows: CardRow[], hasDeadlines: boolean): Pick[] {
  const clean = rows.filter((r) => !r.noted);
  const out: Pick[] = [];
  const take = (kind: Pick["kind"], row: CardRow | undefined) => { if (row && !out.some((p) => p.row === row)) out.push({ kind, row }); };

  const late = clean.filter((r) => r.st.on_time != null).sort((x, y) => x.st.on_time! - y.st.on_time!)[0];
  if (hasDeadlines && late && late.st.on_time! < 0.8) take("deadline", late);
  else take("slowest", clean.filter((r) => r.st.median_days != null && r.st.median_days >= 7).sort((x, y) => y.st.median_days! - x.st.median_days!)[0]);

  take("backlog", clean.filter((r) => (r.st.open_90 ?? 0) >= 10 && !out.some((p) => p.row === r)).sort((x, y) => (y.st.open_90 ?? 0) - (x.st.open_90 ?? 0))[0]);

  const ratio = (r: CardRow) => r.st.median_days! / Math.max(r.city.median_days!, 0.1);
  take("versus", clean.filter((r) => r.versus === "slower" && !out.some((p) => p.row === r)).sort((x, y) => ratio(y) - ratio(x))[0]);
  return out;
}
