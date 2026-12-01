// Every model, texture and catalogue under src/assets, by its path inside src/assets
// ("models/arch/dale-hall.glb" -> URL the browser can load). The catalogues name files
// by their source name, but a production build renames each file with a content hash,
// so code that reads a catalogue looks the real URL up here (works in dev and builds).
const files = import.meta.glob("./assets/**/*.{glb,json,webp}", { query: "?url", import: "default", eager: true });

export function assetUrl(path) {
  return files[`./assets/${path}`] ?? null;
}
