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
  transferred?: number; open?: number; open_past_due?: number; open_30?: number; open_90?: number;
  /** [day, share closed by that day], citywide figures only. */
  done_by?: [number, number][];
}
export interface Service { slug: string; label: string; label_es: string; types: string[]; what?: string; what_es?: string; funding?: string; year_on_year?: { month: string; now_days: number; then_days: number; change: "slower" | "faster" | "same" } | null; city: Stat; trend: { month: string; n: number; median_days: number | null; on_time: number | null }[]; }
export interface Area { slug: string; name: string; requests: number; services: Record<string, Stat>; people?: Record<string, number | null>; }
export interface Meta { city: string; name: string; area_kind: AreaKind; timezone: string; state?: string; stale_after_days?: number; has_deadlines?: boolean; day_precision?: boolean; report?: Report | null; notes?: Notes | null; newest_request: string; as_of: string; window_days: number; min_n: number; rows_total: number; rows_in_window: number; rows_covered: number; rows_without_area: number; records_outcomes: boolean; source: { name: string; url: string }; unmapped_outcomes: Record<string, number>; last_run: null | { ran_at: string; rows_read: number; rows_rejected: number }; }
export interface EquityGroup extends Stat { per_1000: number }
export interface Equity { areas_used: number; measures: Record<string, { cuts: { areas: number; share_lo: number; share_hi: number; residents: number }[]; services: Record<string, { groups: EquityGroup[]; high_vs_low: "slower" | "faster" | "same" | null }> }>; }
export interface Shapes { width: number; height: number; paths: Record<string, string>; names?: Record<string, string>; proj?: { min_lon: number; max_lat: number; kx: number; ky: number } }
export interface Notes { city?: string; city_es?: string; services?: Record<string, { en: string; es: string }> }
/** One clear change against a year earlier, over CHANGE_MONTHS full months. */
export interface Speed { now_days: number; then_days: number; now_n: number; then_n: number; change: "slower" | "faster" }
/** Requests that passed 90 days open in the month, old ones that closed or were handed on, and what was left over 90 days. */
export interface Backlog { entered: number; left: number; open_90: number }
export interface ChangeSet { speed: Record<string, Speed>; backlog: Record<string, Backlog> }
export interface ChangeMonth { month: string; window?: [string, string]; city: ChangeSet; areas: Record<string, ChangeSet> }
export interface Agency extends Stat { name: string; services: number }
export type AreaKind = "neighborhood" | "ward" | "council_district";
export interface Report { phone?: string; phone_outside?: string; url?: string; checked?: string }
export interface Grant { title: string; agency: string | null; status: "open" | "forecasted"; closes: string | null; kind: string | null; url: string; atlas_url: string | null }
export interface Funding { state: string; atlas_generated: string; read_at: string; source: { name: string; url: string; license: string }; by_category: Record<string, Grant[]> }
export interface City { meta: Meta & { people_source?: { name: string; url: string } }; services: Service[]; areas: Area[]; equity: Equity | null; shapes: Shapes | null; funding: Funding | null; agencies: Agency[] | null; changes: ChangeMonth[]; }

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
    cache.set(id, { meta: read(path.join(dir, "meta.json")), services: read(path.join(dir, "services.json")), // "District 2" before "District 10": names are sorted the way a person reads them.
      areas: (read(path.join(dir, "areas.json")) as Area[]).sort((a, b) => a.name.localeCompare(b.name, "en", { numeric: true })), equity: opt("equity.json"), shapes: opt("shapes.json"), funding: opt("funding.json"), agencies: opt("agencies.json"), changes: opt("changes.json")?.months ?? [] });
  }
  return cache.get(id)!;
}
export const cities = () => cityIds().map(city);
export const label = (s: Service, lang: Lang) => (lang === "es" ? s.label_es : s.label);
/** Where the site lives under its host: "" at a domain's root, "/city-311" on a project page. */
export const BASE = ((import.meta.env?.BASE_URL as string | undefined) ?? "/").replace(/\/$/, "");
export const href = (lang: Lang, p: string) => BASE + (lang === "es" ? "/es" : "") + p;
/** A file at the site's root (a download, the icon), under the same base. */
export const asset = (p: string) => BASE + p;
/** The site's scheme and host, for the few places that need full addresses; "" until SITE_URL is set. */
export const ORIGIN = process.env.SITE_URL ? new URL(process.env.SITE_URL).origin : "";

/** Data older than this is called out as stale. A city whose feed always runs behind sets its own limit. */
export const STALE_AFTER_DAYS = 3;
export const isStale = (meta: Meta) => ageDays(meta) > (meta.stale_after_days ?? STALE_AFTER_DAYS);
/** Cities grouped by state, for menus that have to hold many of them. */
export function byState(): [string, City[]][] {
  const groups = new Map<string, City[]>();
  for (const c of cities()) groups.set(c.meta.state ?? "", [...(groups.get(c.meta.state ?? "") ?? []), c]);
  return [...groups].sort((a, b) => a[0].localeCompare(b[0]));
}
/** True when our own read has not succeeded for two days: the figures are old because of us, not the city. */
export const readFailing = (meta: Meta) => !!meta.last_run && Date.now() - new Date(meta.last_run.ran_at).getTime() > 2 * 86_400_000;
export function ageDays(meta: Meta): number {
  return Math.floor((Date.now() - new Date(meta.newest_request).getTime()) / 86_400_000);
}
export function longDate(iso: string, lang: Lang, timeZone = "America/New_York"): string {
  return new Intl.DateTimeFormat(lang === "es" ? "es-US" : "en-US", { dateStyle: "long", timeZone }).format(new Date(iso));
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
    nav_method: "How this works", nav_equity: "Who waits longer", other_lang: "Español", theme: "Dark mode",
    skip: "Skip to content",
    fresh: (c: string, d: string) => `${c}: newest request ${d}`,
    stale: (c: string, n: number) => `${c}'s data is ${n} days old. The city's feed may have stalled.`,
    stale_ours: (c: string, n: number, d: string) => `${c}'s data is ${n} days old: our daily read of the city's feed has not worked since ${d}.`,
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
    still_open_plain: (n: string) => `${n} still open.`,
    nav_cities: "Cities", find_heading: "Find your part of town",
    find_name: "Neighborhood, ward or district name", find_name_hint: "Start typing. Works for every city here.",
    find_none: "No place by that name here. Check the spelling or pick a city below.",
    find_locate: "Use my location", find_locating: "Finding you…",
    find_address: "Street address, city and state", find_address_btn: "Look up address",
    find_address_note: "Looking up an address sends what you type from your browser to the US Census Bureau's address service. This site never receives it and nothing is saved. “Use my location” is worked out on your own device.",
    find_you_are: "That is in", find_wrong: "Not right? Type the name instead.",
    find_near: "That is in or near", find_near_tail: ", but not inside one of its mapped areas (a park, river or edge, perhaps). Type the name of yours instead.",
    find_outside: "That spot is not inside an area we have a map for. Type the name of your neighborhood, ward or district instead.",
    find_failed: "The lookup did not answer. Type the name of your neighborhood, ward or district instead.",
    find_denied: "Your browser did not share a location. Type the name of your neighborhood, ward or district instead.",
    report_heading: "How to report this", report_call: "Call", report_or: "or, from outside the city,", report_online: "Report online at the city's own site",
    report_checked: (d: string) => `Contact details checked ${d}.`,
    of_ten_heading: "Of every 10 requests, how many are done", of_ten: (k: number) => `${k} of 10`,
    by_day: (d: string) => `After ${d}`,
    trend_heading: "Month by month", show_numbers: "Show the numbers",
    funding_heading: "Money the city could apply for",
    funding_lede: "These are open state grant and loan programs that a city or county government can apply for, in the same line of work as this service. They are not help for residents, and a program being open does not mean the city has applied.",
    funding_open: "Open", funding_forecast: "Expected", funding_closes: (d: string) => `closes ${d}`, funding_rolling: "no closing date listed",
    where_heading: "Where this is", print: "Print this page",
    last_year: "Last 12 months",
    backlog: (n: string, mid: string, old: string) => `Of the ${n} still open: ${mid} have waited more than 30 days, ${old} of those more than 90.`,
    backlog_key: ["Under 30 days", "30 to 90 days", "Over 90 days"],
    yoy_slower: (m: string, a: string, b: string) => `Slower than a year ago: requests filed in ${m} typically took ${a}, against ${b} the year before.`,
    yoy_faster: (m: string, a: string, b: string) => `Faster than a year ago: requests filed in ${m} typically took ${a}, against ${b} the year before.`,
    yoy_same: (m: string) => `About the same as a year ago, for requests filed in ${m}.`,
    dept_heading: "By department", department: "Department",
    dept_lede: "Each department's figures cover every service on this page that it handles, so a department with slow kinds of work will look slower. Compare a department with its own deadline, not with another department.",
    expect: (d: string) => `Expect about ${d} here.`, expect_slow: (d: string) => `One in ten takes longer than ${d}.`,
    note_label: "Read this figure with care.",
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
    nav_method: "Cómo funciona", nav_equity: "Quién espera más", other_lang: "English", theme: "Modo oscuro",
    skip: "Saltar al contenido",
    fresh: (c: string, d: string) => `${c}: solicitud más reciente, ${d}`,
    stale: (c: string, n: number) => `Los datos de ${c} tienen ${n} días. Puede que la ciudad haya dejado de publicarlos.`,
    stale_ours: (c: string, n: number, d: string) => `Los datos de ${c} tienen ${n} días: nuestra lectura diaria del portal de la ciudad no funciona desde el ${d}.`,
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
    still_open_plain: (n: string) => `${n} siguen abiertas.`,
    nav_cities: "Ciudades", find_heading: "Encuentre su zona",
    find_name: "Nombre del vecindario o distrito", find_name_hint: "Empiece a escribir. Sirve para todas las ciudades de este sitio.",
    find_none: "No hay ningún lugar con ese nombre aquí. Revise cómo está escrito o elija una ciudad abajo.",
    find_locate: "Usar mi ubicación", find_locating: "Buscando su ubicación…",
    find_address: "Dirección, ciudad y estado", find_address_btn: "Buscar dirección",
    find_address_note: "Al buscar una dirección, su navegador envía lo que usted escribe al servicio de direcciones de la Oficina del Censo de EE. UU. Este sitio nunca la recibe y no se guarda nada. «Usar mi ubicación» se calcula en su propio dispositivo.",
    find_you_are: "Eso queda en", find_wrong: "¿No es correcto? Escriba el nombre.",
    find_near: "Eso queda en o cerca de", find_near_tail: ", pero no dentro de una de sus zonas del mapa (quizá un parque, un río o el borde). Escriba el nombre de la suya.",
    find_outside: "Ese punto no está dentro de una zona de la que tengamos mapa. Escriba el nombre de su vecindario o distrito.",
    find_failed: "La búsqueda no respondió. Escriba el nombre de su vecindario o distrito.",
    find_denied: "Su navegador no compartió una ubicación. Escriba el nombre de su vecindario o distrito.",
    report_heading: "Cómo reportar esto", report_call: "Llame al", report_or: "o, desde fuera de la ciudad, al", report_online: "Reporte en línea en el sitio de la ciudad",
    report_checked: (d: string) => `Datos de contacto revisados el ${d}.`,
    of_ten_heading: "De cada 10 solicitudes, cuántas están resueltas", of_ten: (k: number) => `${k} de 10`,
    by_day: (d: string) => `Después de ${d}`,
    trend_heading: "Mes a mes", show_numbers: "Ver las cifras",
    funding_heading: "Fondos que la ciudad podría solicitar",
    funding_lede: "Estos son programas estatales de subvenciones y préstamos, abiertos, que un gobierno municipal o de condado puede solicitar, en el mismo tipo de trabajo que este servicio. No son ayuda para residentes, y que un programa esté abierto no significa que la ciudad lo haya solicitado.",
    funding_open: "Abierto", funding_forecast: "Previsto", funding_closes: (d: string) => `cierra el ${d}`, funding_rolling: "sin fecha de cierre publicada",
    where_heading: "Dónde queda", print: "Imprimir esta página",
    last_year: "Últimos 12 meses",
    backlog: (n: string, mid: string, old: string) => `De las ${n} que siguen abiertas: ${mid} llevan más de 30 días esperando, y ${old} de ellas más de 90.`,
    backlog_key: ["Menos de 30 días", "De 30 a 90 días", "Más de 90 días"],
    yoy_slower: (m: string, a: string, b: string) => `Más lento que hace un año: las solicitudes de ${m} tardaron normalmente ${a}, frente a ${b} el año anterior.`,
    yoy_faster: (m: string, a: string, b: string) => `Más rápido que hace un año: las solicitudes de ${m} tardaron normalmente ${a}, frente a ${b} el año anterior.`,
    yoy_same: (m: string) => `Más o menos igual que hace un año, para las solicitudes de ${m}.`,
    dept_heading: "Por departamento", department: "Departamento",
    dept_lede: "Las cifras de cada departamento abarcan todos los servicios de esta página que atiende, así que uno con trabajos lentos parecerá más lento. Compare cada departamento con su propio plazo, no con otro departamento.",
    expect: (d: string) => `Calcule unos ${d} aquí.`, expect_slow: (d: string) => `Una de cada diez tarda más de ${d}.`,
    note_label: "Lea esta cifra con cuidado.",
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
/** Every kind of area needs its word in both languages, or the build fails here. */
const AREA_WORDS: Record<AreaKind, Record<Lang, [string, string]>> = {
  neighborhood: { en: ["Neighborhood", "Neighborhoods"], es: ["Vecindario", "Vecindarios"] },
  ward: { en: ["Ward", "Wards"], es: ["Distrito", "Distritos"] },
  council_district: { en: ["Council district", "Council districts"], es: ["Distrito del concejo", "Distritos del concejo"] },
};
export const areaWord = (meta: Meta, lang: Lang, plural = false) => (AREA_WORDS[meta.area_kind] ?? AREA_WORDS.neighborhood)[lang][plural ? 1 : 0];
/** Which deadline tag a figure earns. Intervals decide it, so a coin-flip is called a coin-flip. */
export function verdict(st: Stat): "kept" | "missed" | "mixed" | null {
  if (st.on_time == null || st.on_time_lo == null || st.on_time_hi == null) return null;
  if (st.on_time_lo > 0.6) return "kept";
  if (st.on_time_hi < 0.5) return "missed";
  return "mixed";
}
