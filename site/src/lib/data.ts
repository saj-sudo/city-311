// Everything the pages read. The JSON is written by the Python pipeline; nothing here fetches at runtime.
import fs from "node:fs";
import path from "node:path";

export type Lang = "en" | "es";
export interface Stat {
  n: number; duplicates: number; suppressed: boolean;
  median_days?: number | null; median_lo?: number | null; median_hi?: number | null; p90_days?: number | null;
  promised_days?: number | null; due_judged?: number; due_met?: number;
  on_time?: number | null; on_time_lo?: number | null; on_time_hi?: number | null;
  closed?: number; fixed?: number; no_action?: number; unspecified?: number;
  transferred?: number; open?: number; open_past_due?: number;
}
export interface Service { slug: string; label: string; label_es: string; types: string[]; city: Stat; trend: { month: string; n: number; median_days: number | null; on_time: number | null }[]; }
export interface Area { slug: string; name: string; requests: number; services: Record<string, Stat>; people?: Record<string, number | null>; }
export interface Meta { city: string; name: string; area_kind: "neighborhood" | "ward"; newest_request: string; as_of: string; window_days: number; min_n: number; rows_total: number; rows_in_window: number; rows_covered: number; rows_without_area: number; records_outcomes: boolean; source: { name: string; url: string }; unmapped_outcomes: Record<string, number>; last_run: null | { ran_at: string; rows_read: number; rows_rejected: number }; }
export interface EquityGroup extends Stat { per_1000: number }
export interface Equity { areas_used: number; measures: Record<string, { cuts: { areas: number; share_lo: number; share_hi: number; residents: number }[]; services: Record<string, { groups: EquityGroup[]; high_vs_low: "slower" | "faster" | "same" | null }> }>; }
export interface Shapes { width: number; height: number; paths: Record<string, string> }
export interface City { meta: Meta & { people_source?: { name: string; url: string } }; services: Service[]; areas: Area[]; equity: Equity | null; shapes: Shapes | null; }

const DATA = path.resolve("data");
const read = (p: string) => JSON.parse(fs.readFileSync(p, "utf8"));
const cache = new Map<string, City>();

export function cityIds(): string[] {
  return fs.readdirSync(DATA).filter((d) => fs.existsSync(path.join(DATA, d, "meta.json"))).sort();
}
export function city(id: string): City {
  if (!cache.has(id)) {
    const dir = path.join(DATA, id);
    const opt = (f: string) => (fs.existsSync(path.join(dir, f)) ? read(path.join(dir, f)) : null);
    cache.set(id, { meta: read(path.join(dir, "meta.json")), services: read(path.join(dir, "services.json")), areas: read(path.join(dir, "areas.json")), equity: opt("equity.json"), shapes: opt("shapes.json") });
  }
  return cache.get(id)!;
}
export const cities = () => cityIds().map(city);
export const label = (s: Service, lang: Lang) => (lang === "es" ? s.label_es : s.label);
export const href = (lang: Lang, p: string) => (lang === "es" ? "/es" : "") + p;

/** Data older than this is called out as stale on every page. */
export const STALE_AFTER_DAYS = 3;
export function ageDays(meta: Meta): number {
  return Math.floor((Date.now() - new Date(meta.newest_request).getTime()) / 86_400_000);
}
export function longDate(iso: string, lang: Lang): string {
  return new Intl.DateTimeFormat(lang === "es" ? "es-US" : "en-US", { dateStyle: "long", timeZone: "America/New_York" }).format(new Date(iso));
}
export const num = (n: number, lang: Lang) => new Intl.NumberFormat(lang === "es" ? "es-US" : "en-US").format(n);
export const pct = (x: number) => `${Math.round(x * 100)}%`;

/** Days in words a neighbour would use. */
export function days(d: number, lang: Lang): string {
  const es = lang === "es";
  if (d < 0.75) return es ? "menos de un día" : "under a day";
  if (d < 1.5) return es ? "1 día" : "1 day";
  if (d < 60) return `${Math.round(d)} ${es ? "días" : "days"}`;
  if (d < 320) { const m = Math.round(d / 30.4); return es ? `${m} meses` : `${m} months`; }
  return es ? "un año o más" : "a year or more";
}
/** "5 times in 10": easier to hold than a percentage. */
export function inTen(share: number, lang: Lang): string {
  const k = Math.round(share * 10);
  if (lang === "es") return k === 0 ? "casi nunca" : k === 10 ? "casi siempre" : `${k} de cada 10 veces`;
  return k === 0 ? "almost never" : k === 10 ? "almost every time" : k === 1 ? "1 time in 10" : `${k} times in 10`;
}

const T = {
  en: {
    site: "Fix Times", tagline: "How long the city takes, against its own deadline",
    nav_method: "How this works", nav_equity: "Who waits longer", other_lang: "Español", theme: "Light / dark",
    skip: "Skip to content",
    fresh: (c: string, d: string) => `${c}: newest request ${d}`,
    stale: (c: string, n: number) => `${c}'s data is ${n} days old. The city's feed may have stalled.`,
    usually: (d: string) => `Usually closed in ${d}.`,
    about: "about ",
    no_median: "More than half of these requests are still open, so there is no typical time yet.",
    deadline: (d: string, k: string) => `The city's own deadline is ${d}. It met that ${k}.`,
    deadline_only: (d: string) => `The city's own deadline is ${d}.`,
    slow: (d: string) => `One in ten takes longer than ${d}.`,
    slow_open: "More than one in ten are still open.",
    not_enough: (n: number, min: number) => `Only ${n} requests here in the last year. Fewer than ${min} is not enough to say.`,
    none: "No requests here in the last year.",
    based_on: (n: string) => `Based on ${n} requests in the last 12 months.`,
    kept: "Usually meets its deadline", missed: "Usually misses its deadline", mixed: "Meets its deadline about half the time",
    how_closed: "How they closed",
    o_fixed: "say the work was done", o_no: "closed without the work being done", o_unk: "closed with no record of what was done",
    of_closed: (n: string) => `Of ${n} closed requests:`,
    no_record: "The city's records for this service almost never say what was done. A closed request here means the ticket was closed, not that anyone confirmed a fix.",
    jump: "Jump to a service",
    no_outcomes: "This city does not publish what was done when a request closed, only that it closed.",
    still_open: (n: string, late: string) => `${n} still open, ${late} of them past the deadline.`,
    dups: (n: string) => `${n} duplicate reports set aside.`,
    xfer: (n: string) => `${n} handed to another system, where we lose sight of them.`,
    strip_alt: "Days from report to close",
    k_typical: "Typical", k_range: "Middle of the range to slowest one in ten", k_deadline: "City's deadline",
    day0: "Reported", citywide: "Citywide", service: "Service", typical: "Typical time", on_time: "Met deadline", requests: "Requests",
    neighborhood: "Neighborhood", ward: "Ward", neighborhoods: "Neighborhoods", wards: "Wards",
    home: "Home", download: "Download these figures (CSV)",
  },
  es: {
    site: "Fix Times", tagline: "Cuánto tarda la ciudad, comparado con su propio plazo",
    nav_method: "Cómo funciona", nav_equity: "Quién espera más", other_lang: "English", theme: "Claro / oscuro",
    skip: "Saltar al contenido",
    fresh: (c: string, d: string) => `${c}: solicitud más reciente, ${d}`,
    stale: (c: string, n: number) => `Los datos de ${c} tienen ${n} días. Puede que la ciudad haya dejado de publicarlos.`,
    usually: (d: string) => `Normalmente se cierra en ${d}.`,
    about: "unos ",
    no_median: "Más de la mitad de estas solicitudes siguen abiertas, así que todavía no hay un tiempo típico.",
    deadline: (d: string, k: string) => `El plazo de la propia ciudad es de ${d}. Lo cumplió ${k}.`,
    deadline_only: (d: string) => `El plazo de la propia ciudad es de ${d}.`,
    slow: (d: string) => `Una de cada diez tarda más de ${d}.`,
    slow_open: "Más de una de cada diez siguen abiertas.",
    not_enough: (n: number, min: number) => `Solo ${n} solicitudes aquí en el último año. Menos de ${min} no alcanza para decir algo.`,
    none: "No hubo solicitudes aquí en el último año.",
    based_on: (n: string) => `Según ${n} solicitudes de los últimos 12 meses.`,
    kept: "Suele cumplir su plazo", missed: "Suele incumplir su plazo", mixed: "Cumple su plazo la mitad de las veces",
    how_closed: "Cómo se cerraron",
    o_fixed: "dicen que el trabajo se hizo", o_no: "se cerraron sin hacer el trabajo", o_unk: "se cerraron sin registrar qué se hizo",
    of_closed: (n: string) => `De ${n} solicitudes cerradas:`,
    no_record: "Los registros de la ciudad para este servicio casi nunca dicen qué se hizo. Aquí, una solicitud cerrada significa que se cerró el expediente, no que alguien confirmó el arreglo.",
    jump: "Ir a un servicio",
    no_outcomes: "Esta ciudad no publica qué se hizo al cerrar una solicitud, solo que se cerró.",
    still_open: (n: string, late: string) => `${n} siguen abiertas, ${late} de ellas fuera de plazo.`,
    dups: (n: string) => `${n} reportes duplicados apartados.`,
    xfer: (n: string) => `${n} pasaron a otro sistema, donde les perdemos el rastro.`,
    strip_alt: "Días desde el reporte hasta el cierre",
    k_typical: "Típico", k_range: "Del punto medio a la más lenta de cada diez", k_deadline: "Plazo de la ciudad",
    day0: "Reportado", citywide: "Toda la ciudad", service: "Servicio", typical: "Tiempo típico", on_time: "Cumplió el plazo", requests: "Solicitudes",
    neighborhood: "Vecindario", ward: "Distrito", neighborhoods: "Vecindarios", wards: "Distritos",
    home: "Inicio", download: "Descargar estas cifras (CSV)",
  },
} as const;
export const t = (lang: Lang) => T[lang];
export const areaWord = (meta: Meta, lang: Lang, plural = false) => {
  const s = t(lang);
  return meta.area_kind === "ward" ? (plural ? s.wards : s.ward) : plural ? s.neighborhoods : s.neighborhood;
};
/** Which deadline tag a figure earns. Intervals decide it, so a coin-flip is called a coin-flip. */
export function verdict(st: Stat): "kept" | "missed" | "mixed" | null {
  if (st.on_time == null || st.on_time_lo == null || st.on_time_hi == null) return null;
  if (st.on_time_lo > 0.6) return "kept";
  if (st.on_time_hi < 0.5) return "missed";
  return "mixed";
}
