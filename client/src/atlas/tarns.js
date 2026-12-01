// Mountain tarns: still, dark water in the hollows the carving left high in the ranges, and in
// lakes too small for the land-cover grid to show (the Mirrormere). The pipeline lists each one's
// cells on the height grid (pipeline/arda/streampower.py find_tarns); the ground shader paints
// them as water from this mask. (A mesh of water was tried first: further out the terrain mesh is
// coarser than the height grid and bridges a hollow a few cells across, so it showed in pieces.)
import * as THREE from "three/webgpu";

/** An R8 mask on the terrain's height grid: 255 on tarn cells, 0 elsewhere (null if no tarns). */
export function tarnTexture(atlas) {
  const T = atlas.terrain, W = T.width, H = (c, r) => atlas.heightsM[r * W + c];
  const tarns = (atlas.meta.tarns || []).filter((t) => {
    // A hero model's levelled ground may have reshaped the hollow (filled it, or cut its rim):
    // then it no longer holds water, so paint none.
    const inside = new Set(t.cells.map(([c, r]) => r * W + c));
    if (t.cells.some(([c, r]) => H(c, r) > t.level_m + 1)) return false;
    for (const [c, r] of t.cells) {
      for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
        if (!inside.has((r + dr) * W + c + dc) && H(c + dc, r + dr) < t.level_m - 0.5) return false;
      }
    }
    return true;
  });
  if (!tarns.length) return null;
  const data = new Uint8Array(W * T.height);
  for (const t of tarns) for (const [c, r] of t.cells) data[r * W + c] = 255;
  const tex = new THREE.DataTexture(data, W, T.height, THREE.RedFormat, THREE.UnsignedByteType);
  tex.colorSpace = THREE.NoColorSpace;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.needsUpdate = true;
  return tex;
}
