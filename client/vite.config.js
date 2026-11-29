import { defineConfig } from "vite";
import { fileURLToPath } from "node:url";

// The pipeline writes region data to ../build/regions/<id>/; serve ../build as static files.
export default defineConfig({
  publicDir: fileURLToPath(new URL("../build", import.meta.url)),
  server: { port: 5173, host: "127.0.0.1", watch: { ignored: ["**/assets/models/**", "**/assets/textures/**"] } },
  build: {
    target: "es2022",
    rollupOptions: { input: { main: fileURLToPath(new URL("index.html", import.meta.url)), atlas: fileURLToPath(new URL("atlas.html", import.meta.url)) } },
  },
});
