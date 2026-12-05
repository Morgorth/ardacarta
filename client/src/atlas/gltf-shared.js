// One GLTFLoader for every miniature, sharing identical textures between files.
//
// The Blender kits embed the same textures in every piece they make (the Free Peoples' paint, stone and thatch in
// fifty-odd files): loaded as they are, the 107 pieces made 501 textures of 79 distinct images, some 700 MB of GPU
// memory. Here a texture is keyed by the bytes of its image and its sampler, and every file asking for the same one
// gets the same THREE.Texture: decoded once, uploaded once, and its materials can share compiled shaders.
import * as THREE from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { quality } from "./quality.js";

const shared = new Map();          // key -> Promise<THREE.Texture>

/** FNV-1a over the image's bytes (a few MB in all, once per file). */
function hashBytes(buf) {
  const b = new Uint8Array(buf);
  let h = 0x811c9dc5;
  for (let i = 0; i < b.length; i++) h = Math.imul(h ^ b[i], 0x01000193);
  return (h >>> 0).toString(36) + ":" + b.length;
}

/** On the "low" tier the pieces' textures are drawn at half size (a quarter of their GPU memory; quality.js). */
async function shrink(t) {
  const img = t?.image;
  if (quality.tier !== "low" || !img || !(img.width > 128) || typeof createImageBitmap === "undefined") return t;
  try {
    t.image = await createImageBitmap(img, { resizeWidth: img.width >> 1, resizeHeight: img.height >> 1, resizeQuality: "medium" });
    img.close?.();
    t.needsUpdate = true;
  } catch { /* keep it whole */ }
  return t;
}

/** A miniature's vertices packed for the GPU: normals in a signed byte a component, colours in 16 bits, both read back
 * as floats by the shader and by `getX`. Written four wide (the normal's w 0, the colour's alpha 1): a vertex buffer's
 * stride is a multiple of 4 bytes, and three.js would otherwise pad each one on upload, a vertex at a time. The files
 * hold them as 32-bit floats: 44 bytes a vertex became 32, ~45 MB of the widest sheet's miniatures. */
const PACK = new URLSearchParams(location.search).get("pack") !== "0";      // (?pack=0: the files' floats as they are)
export function compactGeometry(g) {
  if (!PACK) return g;
  // (one pass each, rounding by the typed array's truncation of v ± 0.5; a value out of range keeps the floats: a
  // normal not of unit length, a colour above 1 for a glow)
  const n = g.attributes.normal;
  if (n && n.array instanceof Float32Array && n.itemSize === 3 && !n.isInterleavedBufferAttribute) {
    const a = n.array, cnt = n.count, out = new Int8Array(cnt * 4);
    let ok = true;
    for (let i = 0, j = 0, o = 0; i < cnt; i++, j += 3, o += 4) {
      const x = a[j], y = a[j + 1], z = a[j + 2];
      if (x > 1.003 || x < -1.003 || y > 1.003 || y < -1.003 || z > 1.003 || z < -1.003) { ok = false; break; }
      out[o] = x * 127 + (x < 0 ? -0.5 : 0.5); out[o + 1] = y * 127 + (y < 0 ? -0.5 : 0.5); out[o + 2] = z * 127 + (z < 0 ? -0.5 : 0.5);
    }
    if (ok) g.setAttribute("normal", new THREE.BufferAttribute(out, 4, true));
  }
  const c = g.attributes.color;
  if (c && c.array instanceof Float32Array && (c.itemSize === 3 || c.itemSize === 4) && !c.isInterleavedBufferAttribute) {
    const a = c.array, w = c.itemSize, cnt = c.count, out = new Uint16Array(cnt * 4);
    let ok = true;
    for (let i = 0, j = 0, o = 0; i < cnt && ok; i++, j += w, o += 4) {
      for (let k = 0; k < w; k++) {
        const v = a[j + k];
        if (!(v >= 0 && v <= 1)) { ok = false; break; }
        out[o + k] = v * 65535 + 0.5;
      }
      if (w === 3) out[o + 3] = 65535;
    }
    if (ok) g.setAttribute("color", new THREE.BufferAttribute(out, 4, true));
  }
  return g;
}

export function sharedLoader() {
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);       // (for pieces packed with EXT_meshopt_compression: none are yet)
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
        if (!p) { p = get(type, index).then(shrink); shared.set(key, p); }
        return p;
      });
    };
    return { name: "ARDACARTA_shared_textures" };
  });
  return loader;
}
