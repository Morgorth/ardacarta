// Hill country from afar, as a board-game map draws it. Real hills are in the terrain, but at
// their true height (100-500 m) the Downs and the Emyn Muil vanish once the whole land is in
// view. So, like the woods, each named hill country gets hill pieces that grow as the view
// widens and sink away as you come close, where the terrain's own hills take over.
// Rolling country (the Downs) gets rounded green hills; rugged country (Emyn Muil, the
// Ettenmoors, the Trollshaws) gets craggy grey-brown knolls.
import * as THREE from "three/webgpu";
import { seasonLook } from "./weather.js";
import { attribute as tslAttribute, normalGeometry as tslNormal } from "three/tsl";
import { Kit, grad, lump } from "./tree-kit.js";

const BASE_SPACING = 7;            // km between pieces when every one is shown
const FROM = 300;                  // view distance where the pieces start to rise

function hash(i, salt) {
  let h = (i * 374761393 + salt * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

function inside(x, z, ring) {
  let c = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, zi] = ring[i], [xj, zj] = ring[j];
    if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c;
  }
  return c;
}

/** A hill piece, faceted like the tree miniatures: radius 1, height 1 (scaled per instance).
 * Rolling: a green swell, paler on its crown. Rugged: a heath-brown mound crowned with
 * angular grey tors (the Ettenmoors, the Trollshaws, the Emyn Muil). */
function hillGeometry(rugged, variant) {
  const k = new Kit(71 + variant * 13 + (rugged ? 500 : 0)), r = k.r;
  if (!rugged) {
    k.add(lump(0, -0.12, 0, 1, 1.05, 1, 1, variant * 3.3, 0.1), grad(0x3f5a24, 0x7a9844, -0.1, 0.9, 0.08, 0.8));
    // A shoulder or two, so the downs roll rather than repeat.
    for (let i = 0; i < 1 + variant % 2; i++) {
      const a = r() * 6.283, d = 0.45 + r() * 0.2;
      k.add(lump(Math.cos(a) * d, -0.15, Math.sin(a) * d, 0.55, 0.62, 0.55, 1, variant + i * 7, 0.1), grad(0x3f5a24, 0x72903f, -0.1, 0.6, 0.08, 0.8));
    }
    return k.build();
  }
  // The mound: olive turf at the foot, heather and dead bracken higher.
  const heath = grad(0x46562a, 0x66643a, -0.05, 0.4, 0.12, 0.8);
  k.add(lump(0, -0.1, 0, 1, 0.48, 1, 1, variant * 2.1, 0.1), heath);
  for (let i = 0; i < 2; i++) {
    const a = r() * 6.283, d = 0.5 + r() * 0.2;
    k.add(lump(Math.cos(a) * d, -0.1, Math.sin(a) * d, 0.5, 0.4, 0.5, 1, variant + i * 5, 0.1), heath);
  }
  // Tors: angular blocks of grey rock, leaning together on the crown.
  const rock = grad(0x4f4a42, 0x80776a, 0.2, 1.0, 0.16, 0.7);
  const n = 2 + (variant % 2);
  for (let i = 0; i < n; i++) {
    const a = r() * 6.283, d = i === 0 ? 0 : 0.18 + r() * 0.32;
    const w = (i === 0 ? 0.32 : 0.18 + r() * 0.1), h = (i === 0 ? 0.62 : 0.3 + r() * 0.25);
    k.add(lump(Math.cos(a) * d, 0.32 + h * 0.35 - d * 0.35, Math.sin(a) * d, w, h, w * (0.7 + r() * 0.5), 0, variant * 11 + i, 0.6), rock);
  }
  return k.build();
}
/** Every hill piece, for the development sheet. */
export function hillPieces() {
  const out = {};
  for (let v = 0; v < VARIANTS; v++) { out[`rolling-${v}`] = hillGeometry(false, v); out[`rugged-${v}`] = hillGeometry(true, v); }
  return out;
}
const VARIANTS = 3;

// Lone mountains that must read from afar as what the story makes them: a great peak standing
// alone (the Lonely Mountain, Hobbit ch. 1, 11). The terrain has it at its true size; this
// piece rises over it as the view widens.
const PEAKS = [{ place: "place/erebor", R: 20, tall: 1.4 }];

/** A lone mountain: a steep, ridged cone with long arms, rock going to scree at the foot. */
function peakGeometry() {
  const seg = 28, rings = 10;
  const pos = [], col = [], idx = [];
  const foot = new THREE.Color(0x5d5446), crown = new THREE.Color(0x8d8678), c = new THREE.Color();
  pos.push(0, 1, 0); col.push(crown.r, crown.g, crown.b);
  for (let r = 1; r <= rings; r++) {
    const t = r / rings;
    for (let s = 0; s < seg; s++) {
      const a = (s / seg) * Math.PI * 2;
      const arms = 1 + 0.35 * Math.max(0, Math.cos(a * 3 + 0.6)) ** 3 * t;      // spurs reaching out at the foot
      const ridge = 1 + 0.07 * Math.sin(a * 9 + r) * (1 - t * 0.5);
      const rad = t * arms * ridge;
      const h = Math.pow(1 - t, 1.45) * (1 + 0.06 * Math.sin(a * 7 + r * 2));
      pos.push(Math.cos(a) * rad, Math.max(0, h), Math.sin(a) * rad);
      c.copy(crown).lerp(foot, Math.pow(t, 0.9));
      col.push(c.r, c.g, c.b);
    }
  }
  for (let s = 0; s < seg; s++) idx.push(0, 1 + ((s + 1) % seg), 1 + s);
  for (let r = 1; r < rings; r++) {
    const a0 = 1 + (r - 1) * seg, a1 = 1 + r * seg;
    for (let s = 0; s < seg; s++) {
      const s1 = (s + 1) % seg;
      idx.push(a0 + s, a0 + s1, a1 + s, a0 + s1, a1 + s1, a1 + s);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

export function buildHills(atlas) {
  const group = new THREE.Group();
  const peaks = [];
  const peakMat = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 0.92, flatShading: true });
  peakMat.colorNode = seasonLook(tslAttribute("color", "vec3"), tslNormal.y);   // (snow on the peaks' shoulders after a fall)
  for (const pk of PEAKS) {
    const pl = atlas.meta.places.find((p) => p.id === pk.place);
    if (!pl) continue;
    let base = Infinity;                                          // the plain around the mountain's foot
    for (let a = 0; a < 16; a++) base = Math.min(base, atlas.heightAt(pl.x + Math.cos(a / 16 * 6.283) * pk.R * 1.4, pl.z + Math.sin(a / 16 * 6.283) * pk.R * 1.4));
    const mesh = new THREE.Mesh(peakGeometry(), peakMat);
    mesh.position.set(pl.x, base - 0.2, pl.z);
    mesh.receiveShadow = true;
    mesh.castShadow = true;
    group.add(mesh);
    peaks.push({ mesh, pk, top: atlas.heightAt(pl.x, pl.z) - base });
  }
  const kinds = { rolling: [], rugged: [] };
  let n = 0;
  for (const a of atlas.meta.areas || []) {
    if (!a.ring && !a.line) continue;
    const list = kinds[a.style === "rugged" ? "rugged" : "rolling"];
    if (a.ring) {
      const xs = a.ring.map((p) => p[0]), zs = a.ring.map((p) => p[1]);
      const sp = BASE_SPACING;
      for (let x = Math.min(...xs); x <= Math.max(...xs); x += sp) {
        for (let z = Math.min(...zs); z <= Math.max(...zs); z += sp * 0.87) {
          const k = n++;
          const px = x + (hash(k, 1) - 0.5) * sp * 0.7 + ((Math.round(z / (sp * 0.87)) % 2) * sp) / 2;
          const pz = z + (hash(k, 2) - 0.5) * sp * 0.6;
          if (!inside(px, pz, a.ring)) continue;
          list.push({ x: px, z: pz, r: hash(k, 3), s: 0.75 + hash(k, 4) * 0.5, rot: hash(k, 5) * 6.283 });
        }
      }
    } else {
      // Along a crest line, scattered across its width.
      for (let i = 0; i < a.line.length - 1; i++) {
        const [ax, az] = a.line[i], [bx, bz] = a.line[i + 1];
        const L = Math.hypot(bx - ax, bz - az), steps = Math.max(1, Math.round(L / (BASE_SPACING * 0.8)));
        for (let t = 0; t < steps; t++) {
          const k = n++, f = (t + hash(k, 6)) / steps;
          const off = (hash(k, 7) - 0.5) * a.width_km * 0.8;
          const nx = -(bz - az) / L, nz = (bx - ax) / L;
          list.push({ x: ax + (bx - ax) * f + nx * off, z: az + (bz - az) * f + nz * off, r: hash(k, 3), s: 0.75 + hash(k, 4) * 0.5, rot: hash(k, 5) * 6.283 });
        }
      }
    }
  }
  // No hills on water, and none burying a town or landmark (each piece keeps the distance to
  // the nearest place, and steps aside when it would grow over it).
  const names = atlas.biomeNames;
  const spots = atlas.meta.places.filter((pl) => !["realm", "range", "forest", "water"].includes(pl.type));
  const meshes = {};
  const hillMat = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 0.95, flatShading: true });
  hillMat.colorNode = seasonLook(tslAttribute("color", "vec3"), tslNormal.y);
  for (const kind of ["rolling", "rugged"]) {
    const all = kinds[kind].filter((h) => { const b = names[atlas.biomeAt(h.x, h.z)]; return b !== "lake" && b !== "ocean"; });
    for (const h of all) {
      h.y = atlas.heightAt(h.x, h.z);
      h.clear = Math.min(...spots.map((pl) => Math.hypot(pl.x - h.x, pl.z - h.z)));
    }
    for (let v = 0; v < VARIANTS; v++) {
      const list = all.filter((h) => Math.floor(hash(Math.round(h.x * 7 + h.z * 13), 9) * VARIANTS) === v);
      if (!list.length) continue;
      list.sort((p, q) => p.r - q.r);
      const im = new THREE.InstancedMesh(hillGeometry(kind === "rugged", v), hillMat, list.length);
      im.count = 0;
      im.visible = false;                 // (hidden while empty: an empty instanced mesh still costs a draw's setup)
      im.frustumCulled = false;
      im.receiveShadow = true;
      im.castShadow = true;
      group.add(im);
      meshes[`${kind}-${v}`] = { im, list, rugged: kind === "rugged" };
    }
  }
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  let lastKey = "";
  function update(viewDist) {
    const rise = THREE.MathUtils.smoothstep(viewDist, FROM, FROM * 2);
    const peakRise = THREE.MathUtils.smoothstep(viewDist, 180, 380);
    group.visible = peakRise > 0.01;
    if (!group.visible) return;
    for (const { mesh, pk, top } of peaks) {
      // Never smaller than the real mountain: from afar ~30 px across and standing tall over it.
      const R = Math.max(pk.R, viewDist / 24);
      mesh.scale.set(R, Math.max(top * 1.1, R * pk.tall) * peakRise, R);
    }
    if (rise < 0.01) { for (const k in meshes) { meshes[k].im.count = 0; meshes[k].im.visible = false; } lastKey = ""; return; }
    const S = Math.max(BASE_SPACING, viewDist / 42);             // km between pieces on screen
    const key = `${S.toPrecision(3)}|${rise.toFixed(3)}`;
    if (key === lastKey) return;
    lastKey = key;
    const keep = Math.min(1, (BASE_SPACING / S) ** 2);
    for (const kind in meshes) {
      const { im, list, rugged } = meshes[kind];
      let c = 0;
      for (const h of list) {
        if (h.r > keep) break;
        // Pieces about to be thinned out, or about to grow over a town, shrink away smoothly.
        const fade = (1 - THREE.MathUtils.smoothstep(h.r, keep * 0.7, keep));
        const R0 = S * 0.55 * h.s;                                 // footprint radius, km
        const clearFade = THREE.MathUtils.smoothstep(h.clear, R0 * 0.9 + 2, R0 * 1.3 + 4);
        const R = R0 * fade * clearFade;
        if (R < 0.05) continue;
        // They rise out of the ground as you zoom out, whole (squashed flat, they read as pale discs).
        const H = R * (rugged ? 0.55 : 0.28);
        p.set(h.x, h.y - 0.1 - (1 - rise) * H * 1.05, h.z);
        q.setFromAxisAngle(up, h.rot);
        s.set(R, Math.max(H, 0.01), R);
        m4.compose(p, q, s);
        im.setMatrixAt(c++, m4);
      }
      im.count = c;
      im.visible = c > 0;
      im.instanceMatrix.clearUpdateRanges();
      im.instanceMatrix.addUpdateRange(0, Math.max(c, 1) * 16);
      im.instanceMatrix.needsUpdate = true;
    }
  }
  return { group, update };
}
