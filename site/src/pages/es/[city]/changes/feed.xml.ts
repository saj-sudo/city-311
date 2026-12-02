import type { APIRoute } from "astro";
import { cities } from "../../../../lib/data";
import { atom } from "../../../../lib/feed";
export const getStaticPaths = () => cities().map((c) => ({ params: { city: c.meta.city } }));
export const GET: APIRoute = ({ params }) => atom(params.city!, "es");
