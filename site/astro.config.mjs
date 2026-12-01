import { defineConfig } from "astro/config";

// Static output: every page is plain HTML built from the pipeline's JSON.
export default defineConfig({
  output: "static",
  trailingSlash: "always",
  build: { format: "directory" },
});
