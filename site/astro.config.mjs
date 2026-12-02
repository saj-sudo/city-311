import { defineConfig } from "astro/config";

// Static output: every page is plain HTML built from the pipeline's JSON.
// SITE_URL is the site's full address, set at build time once it has a home. On GitHub Pages
// without a custom domain that address ends in /city-311/, and every link is built under it.
const SITE = process.env.SITE_URL?.replace(/\/?$/, "/");
export default defineConfig({
  output: "static",
  trailingSlash: "always",
  build: { format: "directory" },
  site: SITE,
  base: SITE ? new URL(SITE).pathname : "/",
});
