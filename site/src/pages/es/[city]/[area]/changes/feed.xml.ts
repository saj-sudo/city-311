import type { APIRoute } from "astro";
import { changePaths } from "../../../../../lib/changes";
import { atom } from "../../../../../lib/feed";
export const getStaticPaths = changePaths;
export const GET: APIRoute = ({ params }) => atom(params.city!, "es", params.area!);
