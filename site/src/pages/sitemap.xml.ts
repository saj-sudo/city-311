// A sitemap needs full addresses. Set SITE_URL at build time once the site has a home;
// until then this file says so instead of guessing a domain.
import type { APIRoute } from "astro";
import { cities } from "../lib/data";

export const GET: APIRoute = () => {
  const base = (process.env.SITE_URL ?? "").replace(/\/$/, "");
  if (!base) return new Response("<!-- Set SITE_URL at build time to generate the sitemap. -->\n", { headers: { "Content-Type": "application/xml" } });
  const paths = ["/", "/method/"];
  for (const c of cities()) {
    const id = c.meta.city;
    paths.push(`/${id}/`);
    if (c.equity) paths.push(`/${id}/equity/`);
    for (const s of c.services) if (!s.city.suppressed) paths.push(`/${id}/service/${s.slug}/`);
    for (const a of c.areas) paths.push(`/${id}/${a.slug}/`);
  }
  const urls = paths.flatMap((p) => [p, "/es" + p]).map((p) => `<url><loc>${base}${p}</loc></url>`).join("");
  return new Response(`<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${urls}</urlset>\n`, { headers: { "Content-Type": "application/xml" } });
};
