// The Atom feed for a "what changed" page: one entry per month, written at build time.
// Ids are tag URIs, so they stay the same wherever the site is hosted. Links are absolute once
// SITE_URL is set; until then they are site-relative, which feed readers resolve against the feed.
import { city, href, type Lang } from "./data";
import { W, monthName, sentence, monthView } from "./changes";

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

export function atom(id: string, lang: Lang, area?: string): Response {
  const c = city(id), w = W[lang];
  const a = area ? c.areas.find((x) => x.slug === area) : undefined;
  const place = a ? a.name : c.meta.name;
  const base = (process.env.SITE_URL ?? "").replace(/\/$/, "");
  const page = base + href(lang, a ? `/${id}/${area}/changes/` : `/${id}/changes/`);
  const tag = `tag:city-311,2026:${lang}/${id}${a ? `/${area}` : ""}/changes`;
  const updated = c.changes.length ? `${c.meta.as_of.slice(0, 16)}:00${c.meta.as_of.slice(16)}` : new Date(0).toISOString();
  const entries = c.changes.map((m) => {
    const { heads } = monthView(c, m, area);
    const lines = heads.length ? heads.map((h) => sentence(h, m, lang)) : [w.nothing];
    const html = `<ul>${lines.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>`;
    return `<entry><id>${tag}/${m.month}</id><title>${esc(`${place}: ${w.title}, ${monthName(m.month, lang)}`)}</title>` +
      `<updated>${m.month}-01T00:00:00Z</updated><link rel="alternate" type="text/html" href="${esc(page)}"/>` +
      `<summary type="text">${esc(lines.join(" "))}</summary><content type="html">${esc(html)}</content></entry>`;
  });
  const xml = `<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="${lang}">` +
    `<id>${tag}</id><title>${esc(`${place}: ${w.title}`)}</title><updated>${updated}</updated>` +
    `<author><name>Fix Times</name></author><link rel="alternate" type="text/html" href="${esc(page)}"/>` +
    entries.join("") + `</feed>\n`;
  return new Response(xml, { headers: { "Content-Type": "application/atom+xml; charset=utf-8" } });
}
