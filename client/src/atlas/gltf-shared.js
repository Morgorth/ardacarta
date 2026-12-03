// One GLTFLoader for every miniature, sharing identical textures between files.
//
// The Blender kits embed the same textures in every piece they make (the Free Peoples' paint, stone and thatch in
// fifty-odd files): loaded as they are, the 107 pieces made 501 textures of 79 distinct images, some 700 MB of GPU
// memory. Here a texture is keyed by the bytes of its image and its sampler, and every file asking for the same one
// gets the same THREE.Texture: decoded once, uploaded once, and its materials can share compiled shaders.
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const shared = new Map();          // key -> Promise<THREE.Texture>

/** FNV-1a over the image's bytes (a few MB in all, once per file). */
function hashBytes(buf) {
  const b = new Uint8Array(buf);
  let h = 0x811c9dc5;
  for (let i = 0; i < b.length; i++) h = Math.imul(h ^ b[i], 0x01000193);
  return (h >>> 0).toString(36) + ":" + b.length;
}

export function sharedLoader() {
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);       // (pieces packed by scripts/pack-models.mjs)
  loader.register((parser) => {
    const get = parser.getDependency.bind(parser);
    const keyOf = async (index) => {
      const json = parser.json, td = json.textures[index];
      const ext = td.extensions || {};
      const src = ext.EXT_texture_webp?.source ?? ext.KHR_texture_basisu?.source ?? td.source;
      const img = json.images?.[src];
      if (!img || img.bufferView === undefined) return null;      // (an external image: left to the loader)
      const bytes = await get("bufferView", img.bufferView);
      return `${hashBytes(bytes)}|${img.mimeType}|${JSON.stringify(json.samplers?.[td.sampler] ?? {})}`;
    };
    parser.getDependency = (type, index) => {
      if (type !== "texture") return get(type, index);
      return keyOf(index).then((key) => {
        if (!key) return get(type, index);
        let p = shared.get(key);
        if (!p) { p = get(type, index); shared.set(key, p); }
        return p;
      });
    };
    return { name: "ARDACARTA_shared_textures" };
  });
  return loader;
}
