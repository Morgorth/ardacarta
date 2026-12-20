import { defineConfig } from "vite";
import { fileURLToPath } from "node:url";

// The pipeline writes region data to ../build/regions/<id>/; serve ../build as static files.
export default defineConfig({
  publicDir: fileURLToPath(new URL("../build", import.meta.url)),
  // (Document-Policy js-profiling: lets ?profile sample the start-up with the JS Self-Profiling API, dev only)
  server: { port: 5173, host: "127.0.0.1", headers: { "Document-Policy": "js-profiling" }, watch: { ignored: ["**/assets/models/**", "**/assets/textures/**"] } },
  build: {
    target: "es2022",
    // (build/ is the pipeline's whole output, ~6 GB: scripts/stage-site.mjs copies the part the site serves itself)
    copyPublicDir: false,
    rollupOptions: { input: { region: fileURLToPath(new URL("region.html", import.meta.url)), atlas: fileURLToPath(new URL("atlas.html", import.meta.url)), earth: fileURLToPath(new URL("earth.html", import.meta.url)) } },
  },
});
