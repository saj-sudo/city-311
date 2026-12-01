// A city's area outlines, in the same flat frame the maps are drawn in, plus how to place
// a latitude and longitude in that frame. Public boundary lines; nothing about any request.
import { cities, city } from "../../lib/data";

export const getStaticPaths = () => cities().filter((c) => c.shapes?.proj).map((c) => ({ params: { city: c.meta.city } }));
export function GET({ params }: { params: { city: string } }) {
  const { paths, proj } = city(params.city).shapes!;
  return new Response(JSON.stringify({ paths, proj }), { headers: { "Content-Type": "application/json" } });
}
