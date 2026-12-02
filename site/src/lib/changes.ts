// Words for the monthly "what changed" page and its feed. The judgments are in card.ts; this file
// only says them, in English and Spanish, so the page and the feed never disagree.
import { cities, days, num, label, type City, type ChangeMonth, type ChangeSet, type Lang } from "./data";
import { cardRows, noteFor, changeRows, headlines, type Headline, type ChangeRow } from "./card";

/** "October 2026" from "2026-10". */
export function monthName(m: string, lang: Lang): string {
  return new Intl.DateTimeFormat(lang === "es" ? "es-US" : "en-US", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(`${m}-15T12:00:00Z`));
}
const shortMonth = (m: string, lang: Lang) =>
  new Intl.DateTimeFormat(lang === "es" ? "es-US" : "en-US", { month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(`${m}-15T12:00:00Z`));
const yearBefore = (m: string) => `${Number(m.slice(0, 4)) - 1}${m.slice(4)}`;

/** "Aug 2026 to Oct 2026", and the same months a year earlier. */
export function windows(month: ChangeMonth, lang: Lang): [string, string] | null {
  if (!month.window) return null;
  const [a, b] = month.window, to = lang === "es" ? " a " : " to ";
  return [shortMonth(a, lang) + to + shortMonth(b, lang), shortMonth(yearBefore(a), lang) + to + shortMonth(yearBefore(b), lang)];
}

export const W = {
  en: {
    title: "What changed", kicker: "Month by month",
    lede: (w: string | null) => `Each month this page lists what changed clearly in the month just ended. Speed compares requests filed ${w ?? "in the last three full months"} with the same months a year earlier, and is named only when the difference is clear. The old backlog counts requests that passed 90 days open during the month, and old ones that were closed or handed on.`,
    nothing: "Nothing changed clearly this month.",
    no_history: "This city's records do not yet reach back far enough to compare with a year earlier, so only the old backlog is shown.",
    speed_h: "Against a year earlier", backlog_h: "The old backlog (open more than 90 days)",
    then: "A year earlier", change: "Change", slower: "Slower", faster: "Faster",
    entered: "Passed 90 days", left: "Closed or handed on", remain: "Over 90 days at month end",
    feed: "Follow this page in a feed reader (Atom)", feed_note: "A feed reader checks this page for you once a month. No account and no email address are asked for.",
    earlier: "Earlier months", cautions: "Read these figures with care", back_area: "Back to this area's figures", back_city: "Back to the city",
    city_link: "What changed across the city",
  },
  es: {
    title: "Qué cambió", kicker: "Mes a mes",
    lede: (w: string | null) => `Cada mes esta página indica lo que cambió con claridad en el mes que acaba de terminar. La rapidez compara las solicitudes presentadas ${w ? `de ${w}` : "en los últimos tres meses completos"} con los mismos meses un año antes, y solo se señala cuando la diferencia es clara. Los casos viejos cuentan las solicitudes que cumplieron 90 días abiertas durante el mes, y las antiguas que se cerraron o pasaron a otro sistema.`,
    nothing: "Nada cambió con claridad este mes.",
    no_history: "Los registros de esta ciudad todavía no llegan lo bastante atrás para comparar con un año antes, así que solo se muestran los casos viejos.",
    speed_h: "Frente a un año antes", backlog_h: "Casos viejos (abiertos más de 90 días)",
    then: "Un año antes", change: "Cambio", slower: "Más lento", faster: "Más rápido",
    entered: "Cumplieron 90 días", left: "Cerradas o traspasadas", remain: "Más de 90 días al cierre del mes",
    feed: "Siga esta página en un lector de noticias (Atom)", feed_note: "Un lector de noticias revisa esta página por usted una vez al mes. No se pide cuenta ni correo electrónico.",
    earlier: "Meses anteriores", cautions: "Lea estas cifras con cuidado", back_area: "Volver a las cifras de esta zona", back_city: "Volver a la ciudad",
    city_link: "Qué cambió en toda la ciudad",
  },
} as const;

/** One plain sentence per headline. */
export function sentence(h: Headline, month: ChangeMonth, lang: Lang): string {
  const es = lang === "es", n = label(h.row.svc, lang), sp = h.row.speed, bl = h.row.backlog;
  const m = monthName(month.month, lang);
  if (h.kind === "slower" || h.kind === "faster") {
    const [now] = windows(month, lang)!;
    const a = days(sp!.now_days, lang), b = days(sp!.then_days, lang);
    if (es) return `${n}: ${h.kind === "slower" ? "más lento" : "más rápido"} que hace un año. Las solicitudes de ${now} tardaron normalmente ${a}, frente a ${b} un año antes.`;
    return `${n}: ${h.kind} than a year ago. Requests filed ${now} typically took ${a}, against ${b} a year earlier.`;
  }
  const e = num(bl!.entered, lang), l = num(bl!.left, lang), r = num(bl!.open_90, lang);
  if (es) return `${n}: ${e} solicitudes cumplieron 90 días abiertas en ${m} y ${l} de las más antiguas se cerraron o pasaron a otro sistema. Al terminar el mes quedaban ${r} con más de 90 días.`;
  return `${n}: ${e} requests passed 90 days open in ${m}, and ${l} older ones were closed or handed on. ${r} had been open more than 90 days at the end of the month.`;
}

/** The month's rows and headlines for the city (area undefined) or one area. */
export function monthView(c: City, month: ChangeMonth, area?: string): { rows: ChangeRow[]; heads: Headline[]; set: ChangeSet | undefined } {
  const set = area ? month.areas[area] : month.city;
  const rows = changeRows(c, set, area ? c.areas.find((a) => a.slug === area) : undefined);
  return { rows, heads: headlines(rows), set };
}

/** The cautions that apply to the rows shown, each printed once. */
export const cautions = (c: City, rows: ChangeRow[], lang: Lang) =>
  rows.filter((r) => r.noted).map((r) => ({ name: label(r.svc, lang), text: noteFor(c, r.svc.slug, lang) }));

/** A change page exists wherever a report card does: some service in the area has enough requests to report. */
export const changePaths = () =>
  cities().flatMap((c) => c.areas.filter((a) => cardRows(c, a).length > 0).map((a) => ({ params: { city: c.meta.city, area: a.slug } })));
