// Every city and area name, for the find-your-area box. Names and public outlines only.
import { cities } from "../../lib/data";

export function GET() {
  const body = cities().map((c) => {
    const p = c.shapes?.proj;
    return {
      id: c.meta.city, name: c.meta.name, kind: c.meta.area_kind,
      // The corners of the city's boundary file, so a location can be matched to a city before its outlines load.
      box: p && c.shapes ? [p.min_lon, p.max_lat - c.shapes.height / p.ky, p.min_lon + c.shapes.width / p.kx, p.max_lat] : null,
      areas: c.areas.map((a) => [a.slug, a.name]),
    };
  });
  return new Response(JSON.stringify(body), { headers: { "Content-Type": "application/json" } });
}
