// Rocks off the coasts: small clusters of faceted stacks and skerries standing in the shallows off steep and
// rocky shores, each with a ragged collar of foam where the sea breaks round it. Miniatures like the trees and
// tors (tree-kit.js), shown only close in. Never in a haven's waters or off a town.
import * as THREE from "three/webgpu";
import { Kit, grad, lump } from "./tree-kit.js";

const VARIANTS = 4;
const SHOW = 420;                  // view distance (km) beyond which they are hidden

function hash(i, salt) {
  let h = (i * 374761393 + salt * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** A cluster of stacks: radius ~1, the waterline at y = 0, the tallest ~1 high; a foam collar at the waterline. */
function rockGeometry(variant) {
  const k = new Kit(911 + variant * 37), r = k.r;
  // (grey-brown, dark and wet low down, weathered pale at the top)
  const rock = grad(0x3b3a37, 0x8a8478, -0.1, 1.0, 0.18, 0.7);
  const n = 1 + (variant % 3);
  for (let i = 0; i < n; i++) {
    const a = r() * 6.283, d = i === 0 ? 0 : 0.35 + r() * 0.35;
    const w = i === 0 ? 0.42 : 0.2 + r() * 0.14, h = i === 0 ? 0.75 + r() * 0.3 : 0.25 + r() * 0.35;
    k.add(lump(Math.cos(a) * d, h * 0.45 - 0.15, Math.sin(a) * d, w, h, w * (0.7 + r() * 0.5), 0, variant * 13 + i, 0.6), rock);
  }
  // The foam: a ragged ring round each stack's foot, lying on the water.
  const foam = new THREE.Color(0xeef3f2);
  const ring = (cx, cz, r0, seg) => {
    for (let s = 0; s < seg; s++) {
      const a0 = (s / seg) * 6.283, a1 = ((s + 1) / seg) * 6.283;
      const i0 = r0 * (0.95 + r() * 0.15), o0 = r0 * (1.35 + r() * 0.35), o1 = r0 * (1.35 + r() * 0.35);
      const P = (rad, a) => new THREE.Vector3(cx + Math.cos(a) * rad, 0.04, cz + Math.sin(a) * rad);
      k.tri(P(i0, a0), P(o1, a1), P(o0, a0), foam);
      k.tri(P(i0, a0), P(i0, a1), P(o1, a1), foam);
    }
  };
  ring(0, 0, 0.5, 9);
  return k.build();
}

export function buildSeaRocks(atlas) {
  const group = new THREE.Group();
  const T = atlas.terrain, hs = atlas.heightsM;
  const tx0 = T.offset_km[0] - T.sizeX / 2, tz0 = T.offset_km[1] - T.sizeZ / 2;
  /** Metres, signed (heightAt clamps the sea floor to sea level). */
  const hM = (x, z) => {
    const c = Math.min(Math.max((x - tx0) / T.res_km - 0.5, 0), T.width - 1.001), r = Math.min(Math.max((z - tz0) / T.res_km - 0.5, 0), T.height - 1.001);
    const c0 = Math.floor(c), r0 = Math.floor(r), fc = c - c0, fr = r - r0, i = r0 * T.width + c0;
    return (hs[i] * (1 - fc) + hs[i + 1] * fc) * (1 - fr) + (hs[i + T.width] * (1 - fc) + hs[i + T.width + 1] * fc) * fr;
  };
  const avoid = atlas.meta.places.filter((p) => ["haven", "city", "town", "fortress", "village"].includes(p.type) || /haven|harlond|lond/.test(p.id));
  const spots = [];
  const STEP = 0.7;
  // Only near a coast: the coast field's cells within reach of the band the rocks stand in (0.12 to 0.8 km out), the
  // jitter and the field's bilinear blend, are looked at; the rest of the map's ~20 million grid points are skipped
  // with a single lookup (it scanned them all, 0.7 s of the opening). The grid and its hashes are unchanged.
  const cf = atlas.coastField;
  let near = null;
  if (cf) {
    const { px, SW, SH } = cf;
    const band = new Uint8Array(SW * SH);
    for (let i = 0; i < SW * SH; i++) { const km = (px[i * 4] - 128) / 4; band[i] = km > -0.8 - 2.5 && km < -0.12 + 2.5 ? 1 : 0; }
    near = new Uint8Array(SW * SH);                         // (grown by a cell each way)
    for (let r = 0; r < SH; r++) for (let c = 0; c < SW; c++) {
      if (!band[r * SW + c]) continue;
      for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
        const rr = r + dr, cc = c + dc;
        if (rr >= 0 && cc >= 0 && rr < SH && cc < SW) near[rr * SW + cc] = 1;
      }
    }
  }
  const cellOf = (x, z) => {
    const c = Math.min(Math.max(Math.round((x / atlas.sizeX + 0.5) * cf.SW - 0.5), 0), cf.SW - 1);
    const r = Math.min(Math.max(Math.round((z / atlas.sizeZ + 0.5) * cf.SH - 0.5), 0), cf.SH - 1);
    return r * cf.SW + c;
  };
  // (the grid's columns, as the loop over the whole map made them, and which coast-field column each falls in: a row
  // then visits only the columns of its near cells, ~66 million grid points on the widest sheet, 1.2 s, not looked at.
  // Each point keeps its number k = row × columns + column, so the hashes and the rocks are the same)
  const xs = [];
  for (let x = -atlas.sizeX / 2 + 4; x < atlas.sizeX / 2 - 4; x += STEP) xs.push(x);
  const nx = xs.length, cols = [];
  if (near) {
    for (let i = 0; i < nx; i++) {
      const c = cellOf(xs[i], 0) % cf.SW;
      if (!cols[c]) cols[c] = [i, i + 1]; else cols[c][1] = i + 1;
    }
  }
  const visit = (row, z, fn) => {
    if (!near) { for (let i = 0; i < nx; i++) fn(row * nx + i, xs[i]); return; }
    const r0 = cellOf(0, z) - (cellOf(0, z) % cf.SW);
    for (let c = 0; c < cf.SW; c++) {
      if (!near[r0 + c] || !cols[c]) continue;
      for (let i = cols[c][0]; i < cols[c][1]; i++) fn(row * nx + i, xs[i]);
    }
  };
  let row = 0;
  for (let z = -atlas.sizeZ / 2 + 4; z < atlas.sizeZ / 2 - 4; z += STEP, row++) {
    visit(row, z, (k, x) => {
      const px = x + (hash(k, 1) - 0.5) * STEP, pz = z + (hash(k, 2) - 0.5) * STEP;
      const off = atlas.coastAt ? -atlas.coastAt(px, pz) : -hM(px, pz) / 20;
      if (off < 0.12 || off > 0.8 || hM(px, pz) > -0.8) return;           // in the water, just off the coastline
      // the shore close by, and how high and steep it stands
      let land = -Infinity;
      for (let a = 0; a < 8; a++) {
        const ax = Math.cos(a * 0.785), az = Math.sin(a * 0.785);
        for (const t of [0.6, 1.2, 2.0]) land = Math.max(land, hM(px + ax * t, pz + az * t));
      }
      if (land < 2) return;
      // Steep shores (high ground within 2 km) are rocky; low shores only along the odd stretch.
      const stretch = hash(Math.round(px / 12) * 7919 + Math.round(pz / 12) * 104729, 3);
      const p = land > 45 ? 0.35 : stretch > 0.7 ? 0.14 : 0;
      if (hash(k, 4) > p) return;
      if (avoid.some((pl) => (pl.x - px) ** 2 + (pl.z - pz) ** 2 < 8 * 8)) return;
      spots.push({ x: px, z: pz, s: 0.2 + hash(k, 5) * 0.28, h: 0.7 + hash(k, 6) * 0.9, rot: hash(k, 7) * 6.283, v: Math.floor(hash(k, 8) * VARIANTS) });
    });
  }
  const mat = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 0.9, flatShading: true });
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3(), p = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  for (let v = 0; v < VARIANTS; v++) {
    const list = spots.filter((s) => s.v === v);
    if (!list.length) continue;
    const im = new THREE.InstancedMesh(rockGeometry(v), mat, list.length);
    list.forEach((s, i) => {
      p.set(s.x, 0, s.z);
      q.setFromAxisAngle(up, s.rot);
      sc.set(s.s, s.s * s.h, s.s);
      m4.compose(p, q, sc);
      im.setMatrixAt(i, m4);
    });
    im.castShadow = true;
    im.receiveShadow = true;
    im.computeBoundingSphere();
    group.add(im);
  }
  console.info(`[Ardacarta] sea rocks: ${spots.length}`);
  return { group, update: (dist) => { group.visible = dist < SHOW; } };
}
