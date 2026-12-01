// The report card's judgments, kept apart from its layout so they can be tested on their own
// and reused (a monthly "what changed" page would ask the same questions).
import type { Area, City, Lang, Service, Stat, ChangeSet, Speed, Backlog } from "./data";

/** More than this share of a service's requests handed on, and its figure carries a caution by rule. */
export const TRANSFER_CAUTION = 0.5;
/** Share of a group's requests handed to another department or system, where this site loses sight of them. */
export const handedOnShare = (st?: Stat) => (st && !st.suppressed && st.n ? (st.transferred ?? 0) / st.n : 0);
function handedOnNote(share: number, lang: Lang): string {
  const k = Math.round(share * 10);
  return lang === "es"
    ? `${k} de cada 10 de estas solicitudes pasaron a otro departamento o sistema, donde este sitio les pierde el rastro. La espera mostrada se calcula con el resto, así que puede quedarse corta respecto a lo que tarda el trabajo.`
    : `${k} in 10 of these requests were handed to another department or system, where this site loses sight of them. The wait shown is worked out from the rest, so it may understate how long the work takes.`;
}
/**
 * The caution on one service: the city file's own words if it has any, otherwise one added by rule
 * when more than half of the requests were handed on, citywide or in the area being shown (`here`).
 */
export function noteFor(c: City, slug: string, lang: Lang, here?: Stat): string | null {
  const hand = c.meta.notes?.services?.[slug]?.[lang];
  if (hand) return hand;
  const local = handedOnShare(here), city = handedOnShare(c.services.find((x) => x.slug === slug)?.city);
  const share = local > TRANSFER_CAUTION ? local : city;
  return share > TRANSFER_CAUTION ? handedOnNote(share, lang) : null;
}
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

/**
 * Does this service's figure carry a caution, written in the city file or added by rule (most requests
 * handed on, citywide or in the area `here`)? Such a figure is never singled out anywhere.
 */
export function isNoted(c: City, slug: string, here?: Stat): boolean {
  return noteFor(c, slug, "en", here) != null;
}

export interface CardRow { svc: Service; st: Stat; city: Stat; versus: Versus; noted: boolean }

/** The area's busiest services that have enough requests to report, most requested first. */
export function cardRows(c: City, a: Area, max = 8): CardRow[] {
  return c.services
    .filter((svc) => a.services[svc.slug] && !a.services[svc.slug].suppressed)
    .map((svc) => ({ svc, st: a.services[svc.slug], city: svc.city, versus: versusCity(a.services[svc.slug], svc.city), noted: isNoted(c, svc.slug, a.services[svc.slug]) }))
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

// ---- What changed this month ----

export interface ChangeRow { svc: Service; speed?: Speed; backlog?: Backlog; noted: boolean }

/** Every service with a clear change in one month, for the city (area null) or one area, busiest first. */
export function changeRows(c: City, set: ChangeSet | undefined, area?: Area): ChangeRow[] {
  if (!set) return [];
  return c.services
    .filter((svc) => set.speed[svc.slug] || set.backlog[svc.slug])
    .map((svc) => ({ svc, speed: set.speed[svc.slug], backlog: set.backlog[svc.slug], noted: isNoted(c, svc.slug, area?.services[svc.slug]) }))
    .sort((x, y) => (y.svc.city.n ?? 0) - (x.svc.city.n ?? 0));
}

export interface Headline { kind: "slower" | "faster" | "backlog_up" | "backlog_down"; row: ChangeRow }

/**
 * Up to five lines worth leading with, one per service: slower first (biggest change), then a growing
 * old backlog, then faster, then a shrinking backlog. Backlog lines are capped at two so a change in
 * speed is not crowded out. A cautioned service is never a headline; it stays in the table.
 */
export function headlines(rows: ChangeRow[], max = 5): Headline[] {
  const clean = rows.filter((r) => !r.noted);
  const ratio = (r: ChangeRow) => r.speed!.now_days / Math.max(r.speed!.then_days, 0.1);
  const net = (r: ChangeRow) => r.backlog!.entered - r.backlog!.left;
  const ordered: Headline[] = [
    ...clean.filter((r) => r.speed?.change === "slower").sort((a, b) => ratio(b) - ratio(a)).map((row) => ({ kind: "slower" as const, row })),
    ...clean.filter((r) => r.backlog && net(r) > 0).sort((a, b) => net(b) - net(a)).map((row) => ({ kind: "backlog_up" as const, row })),
    ...clean.filter((r) => r.speed?.change === "faster").sort((a, b) => ratio(a) - ratio(b)).map((row) => ({ kind: "faster" as const, row })),
    ...clean.filter((r) => r.backlog && net(r) < 0).sort((a, b) => net(a) - net(b)).map((row) => ({ kind: "backlog_down" as const, row })),
  ];
  const out: Headline[] = [];
  for (const h of ordered) {
    const backlogs = out.filter((x) => x.kind.startsWith("backlog")).length;
    if (out.length >= max || out.some((x) => x.row === h.row) || (h.kind.startsWith("backlog") && backlogs >= 2)) continue;
    out.push(h);
  }
  return out;
}
