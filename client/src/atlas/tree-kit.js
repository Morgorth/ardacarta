// The Atlas's trees, built here as board-game miniatures: faceted crowns, tapered trunks and
// tiered conifers, flat-shaded with one colour per facet. Every species comes at two levels of
// detail (near, and a light piece for afar) in the same style, so the woods keep one look from
// the close-up to the whole map. Sizes are in metres (the forest scales them to the map).
//
// Species follow the text where it speaks:
//  - Fangorn: "ancient", huge gnarled trees, "hung with ragged beards of lichen" (TT III-4);
//    Treebeard's rowans grow there too.
//  - Mirkwood: dark, "the trunks were huge and gnarled, the branches twisted" (Hobbit ch. 8).
//  - The Old Forest: old grey trees by the Withywindle, willows by its banks (FR I-6).
//  - Lothlórien: mallorns, the greatest of trees, silver-grey bark, gold leaves (FR II-6).
//  - Ithilien and the south: "cedars, cypresses ... olive and bay" (TT IV-4); palms on the far southern shores.
//  - Hollin: "the land of Hollin ... holly-trees" (FR II-3, II-4).
import * as THREE from "three/webgpu";
import { quality } from "./quality.js";
// The Light tier (phones): the far pieces barest, one crown and a stick. From afar the woods drew ~35,000 of them at
// ~500 vertices each, some 17 million vertices a frame, more than a phone's GPU can carry.
let LITE = quality.tier === "low";      // (let: buildFarTrees may ask for the light pieces on any tier)

function rng(seed) {
  let s = (seed * 2654435761) >>> 0 || 1;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
/** Smooth-ish noise from a position (consistent for vertices shared between faces). */
function n3(x, y, z, s) {
  return Math.sin(x * 1.7 + s) * Math.cos(y * 2.3 - s * 0.7) * 0.5 + Math.sin(y * 3.1 + z * 1.9 + s * 1.3) * 0.3 +
    Math.cos(z * 2.9 - x * 1.1 + s * 2.1) * 0.2;
}

const V = THREE.Vector3;
const tmpC = new THREE.Color();

/** Collects triangles with one colour each; `shade(c, n)` picks a face's colour from its centre and normal. */
export class Kit {
  constructor(seed) { this.P = []; this.C = []; this.r = rng(seed); }
  tri(a, b, c, color) {
    this.P.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z);
    for (let i = 0; i < 3; i++) this.C.push(color.r, color.g, color.b);
  }
  /** Add a geometry's faces, each coloured by shade(centre, normal, rand) -> THREE.Color. */
  add(geo, shade) {
    const g = geo.index ? geo.toNonIndexed() : geo, p = g.attributes.position;
    const a = new V(), b = new V(), c = new V(), e1 = new V(), e2 = new V(), m = new V();
    for (let i = 0; i < p.count; i += 3) {
      a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
      e1.subVectors(b, a); e2.subVectors(c, a);
      const n = e1.cross(e2);
      if (n.lengthSq() < 1e-12) continue;
      n.normalize();
      m.copy(a).add(b).add(c).multiplyScalar(1 / 3);
      this.tri(a, b, c, shade(m, n, this.r()));
    }
  }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(this.P, 3));
    g.setAttribute("color", new THREE.Float32BufferAttribute(this.C, 3));
    g.computeVertexNormals();
    g.computeBoundingSphere();
    return g;
  }
}

/** A gradient from `lo` at y0 to `hi` at y1, each facet nudged by `jit`; faces turned down darker. */
export function grad(lo, hi, y0, y1, jit = 0.08, under = 0.75) {
  const L = new THREE.Color(lo), H = new THREE.Color(hi), out = new THREE.Color();
  return (m, n, r) => {
    const t = THREE.MathUtils.clamp((m.y - y0) / (y1 - y0), 0, 1);
    out.copy(L).lerp(H, t);
    const k = (1 + (r - 0.5) * 2 * jit) * (n.y < -0.2 ? under : 1);
    return out.multiplyScalar(k).clone();
  };
}
/** Colour picked per facet from weighted choices: [[hex, weight], ...] on top of a base shade. */
function speckle(base, spots) {
  const total = spots.reduce((s, [, w]) => s + w, 0);
  return (m, n, r) => {
    let u = (r * 7.31) % 1;
    for (const [hex, w] of spots) { if (u < w) return tmpC.set(hex).clone(); u -= w; }
    return base(m, n, (r * 3.7) % 1);
  };
}

/** A faceted crown lump: an icosahedron, lumpy, its underside flattened. */
export function lump(cx, cy, cz, rx, ry, rz, detail, seed, flatBelow = 0.35) {
  const g = new THREE.IcosahedronGeometry(1, detail);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const f = 1 + (detail ? 0.16 : 0.22) * n3(x * 2.1, y * 2.1, z * 2.1, seed);
    x *= f; y *= f; z *= f;
    if (y < -flatBelow) y = -flatBelow + (y + flatBelow) * 0.45;
    p.setXYZ(i, cx + x * rx, cy + y * ry, cz + z * rz);
  }
  return g;
}

/** A tube along `pts` (Vector3[]) with radii `rad`; `sides` facets; flare(angle, t) widens the foot. */
export function tube(pts, rad, sides, flare = null, twist = 0) {
  const pos = [], idx = [];
  const up = new V(0, 1, 0), t = new V(), nx = new V(), nz = new V();
  for (let i = 0; i < pts.length; i++) {
    t.subVectors(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)]).normalize();
    nx.crossVectors(Math.abs(t.y) > 0.95 ? new V(1, 0, 0) : up, t).normalize();
    nz.crossVectors(t, nx).normalize();
    for (let s = 0; s < sides; s++) {
      const a = (s / sides) * Math.PI * 2 + twist * i;
      const r = rad[i] * (flare ? flare(a, i / (pts.length - 1)) : 1);
      pos.push(pts[i].x + (nx.x * Math.cos(a) + nz.x * Math.sin(a)) * r,
        pts[i].y + (nx.y * Math.cos(a) + nz.y * Math.sin(a)) * r,
        pts[i].z + (nx.z * Math.cos(a) + nz.z * Math.sin(a)) * r);
    }
  }
  for (let i = 0; i + 1 < pts.length; i++) {
    for (let s = 0; s < sides; s++) {
      const a = i * sides + s, b = i * sides + ((s + 1) % sides);
      idx.push(a, a + sides, b, b, a + sides, b + sides);
    }
  }
  const top = pos.length / 3, L = pts[pts.length - 1];
  pos.push(L.x, L.y + rad[rad.length - 1] * 0.6, L.z);
  for (let s = 0; s < sides; s++) idx.push((pts.length - 1) * sides + s, top, (pts.length - 1) * sides + ((s + 1) % sides));
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
}

/** A conifer tier: a cone whose rim is a star of `pts` points, the points drooping. */
function tier(cx, y, cz, r, h, pts, droop, seed) {
  const pos = [cx, y + h, cz], idx = [];
  const rr = rng(seed);
  const n = pts * 2, rot = rr() * 6.283;
  for (let i = 0; i < n; i++) {
    const a = rot + (i / n) * Math.PI * 2, out = i % 2 === 0;
    const R = r * (out ? 1 + (rr() - 0.5) * 0.18 : 0.62);
    pos.push(cx + Math.cos(a) * R, y + (out ? -droop : droop * 0.4), cz + Math.sin(a) * R);
  }
  pos.push(cx, y + h * 0.12, cz);                                   // the underside's centre, tucked up
  const c = n + 1;
  for (let i = 0; i < n; i++) {
    const a = 1 + i, b = 1 + ((i + 1) % n);
    idx.push(0, b, a, a, b, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
}

/** A hanging strand (lichen beard, willow switch): a thin three-sided spike pointing down. */
function strand(x, y, z, len, r, lean = 0, la = 0) {
  const pos = [], idx = [0, 1, 3, 1, 2, 3, 2, 0, 3, 0, 2, 1];
  for (let i = 0; i < 3; i++) { const a = (i / 3) * 6.283; pos.push(x + Math.cos(a) * r, y, z + Math.sin(a) * r); }
  pos.push(x + Math.cos(la) * lean, y - len, z + Math.sin(la) * lean);
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
}

/** A path from `a` heading out and up, with kinks (a gnarled bough). */
function bough(a, dir, len, segs, kink, r) {
  const pts = [a.clone()], d = dir.clone().normalize();
  for (let i = 1; i <= segs; i++) {
    d.x += (r() - 0.5) * kink; d.z += (r() - 0.5) * kink; d.y += (r() - 0.45) * kink * 0.6;
    d.normalize();
    pts.push(pts[i - 1].clone().addScaledVector(d, len / segs));
  }
  return pts;
}
const taper = (n, r0, r1) => Array.from({ length: n }, (_, i) => r0 + (r1 - r0) * (i / (n - 1)) ** 0.8);

// ---------------------------------------------------------------- species

function conifer(seed, near, o) {
  const k = new Kit(seed), r = k.r;
  const H = o.H * (0.92 + r() * 0.16);
  const lean = new V((r() - 0.5) * 0.4, 0, (r() - 0.5) * 0.4);
  const trunkPts = [new V(0, 0, 0), new V(lean.x * 0.5, H * 0.5, lean.z * 0.5), new V(lean.x, H * 0.92, lean.z)];
  k.add(tube(trunkPts, [o.trunk, o.trunk * 0.6, o.trunk * 0.15], near ? 6 : LITE ? 3 : 4), grad(o.bark, o.bark, 0, H, 0.12));
  const tiers = near ? o.tiers : LITE ? 2 : Math.max(3, Math.round(o.tiers / 2));
  const shade = grad(o.lo, o.hi, H * o.base, H, 0.1, 0.62);
  for (let i = 0; i < tiers; i++) {
    const t = i / (tiers - 1);
    const y = H * (o.base + (1 - o.base - 0.16) * t ** 0.92);
    const R = o.R * ((1 - t) ** 0.85 * 0.88 + 0.12) * (0.92 + r() * 0.16);
    const h = H * o.tierH * (near ? 1 : 1.5) * (1 - t * 0.35);
    k.add(tier(lean.x * (y / H), y, lean.z * (y / H), R, h, near ? o.points : LITE ? 4 : 5, R * o.droop, seed * 31 + i), shade);
  }
  return k.build();
}

/** Broadleaf trees: a trunk, boughs out to the crown. o: H (height), R (crown radius), trunk (radius),
 * forkY (fraction of H where the trunk splits), boughs, lumps, crown: "mass" (one lumpy dome,
 * most trees) or "clusters" (a clump at each bough's end: old spreading trees), roots, gnarl, colours. */
function broadleaf(seed, near, o) {
  const k = new Kit(seed), r = k.r;
  const H = o.H * (0.9 + r() * 0.2), Rc = o.R * (0.88 + r() * 0.24);
  const lean = new V((r() - 0.5) * (o.lean ?? 0.5) * 0.4, 0, (r() - 0.5) * (o.lean ?? 0.5) * 0.4);   // offset per metre up
  const fork = new V(lean.x * o.forkY * H, o.forkY * H, lean.z * o.forkY * H);
  const gn = o.gnarl ?? 0;
  const trunkN = near ? 5 : 3;
  const trunkPts = Array.from({ length: trunkN }, (_, i) => {
    const t = i / (trunkN - 1), w = Math.sin(t * Math.PI);
    return new V(fork.x * t + Math.sin(t * 5 + seed) * gn * 0.5 * w, fork.y * t, fork.z * t + Math.cos(t * 4 + seed) * gn * 0.5 * w);
  });
  const barkShade = o.barkShade || grad(o.bark[0], o.bark[1], 0, fork.y, 0.14);
  const T = o.trunk * (near ? 1 : 1.5);                              // afar the trunk is thickened to read
  const flare = (a, t) => 1 + (o.roots ?? 0.2) * 0.6 * Math.max(0, 1 - t * 4);
  k.add(tube(trunkPts, taper(trunkN, T, T * 0.7), near ? (o.sides ?? 7) : LITE ? 3 : 5, flare, gn * 0.25), barkShade);
  // Root buttresses: short spurs running out and down from the foot.
  if (near && (o.roots ?? 0) > 0.3) {
    const nR = 4 + Math.floor(r() * 3), rot = r() * 6.283;
    for (let i = 0; i < nR; i++) {
      const a = rot + (i / nR) * 6.283 + (r() - 0.5) * 0.5, L = T * (1.6 + o.roots * 1.4) * (0.7 + r() * 0.5);
      const pts = [new V(Math.cos(a) * T * 0.3, T * 1.3 * o.roots, Math.sin(a) * T * 0.3),
        new V(Math.cos(a) * L * 0.6, T * 0.35, Math.sin(a) * L * 0.6), new V(Math.cos(a) * L, -0.2, Math.sin(a) * L)];
      k.add(tube(pts, [T * 0.42, T * 0.28, T * 0.1], 4), barkShade);
    }
  }
  // Boughs from the fork, out and up.
  const crownY = fork.y + (H - fork.y) * 0.5, Vc = (H - fork.y) * 0.55;
  const C = new V(lean.x * H * 0.6, crownY, lean.z * H * 0.6);
  const ends = [];
  const nb = near ? o.boughs : LITE ? 0 : Math.min(o.boughs, 3);
  const clusters = o.crown === "clusters";
  for (let i = 0; i < nb; i++) {
    const a = (i / nb) * 6.283 + r() * 0.8;
    const out = Rc * (clusters ? 0.55 + r() * 0.3 : 0.3 + r() * 0.25);
    const up = (H - fork.y) * (o.boughUp ?? 0.6) * (0.6 + r() * 0.5) * (clusters ? 0.7 : 1);
    const dir = new V(C.x - fork.x + Math.cos(a) * out, up, C.z - fork.z + Math.sin(a) * out);
    const pts = near ? bough(fork, dir, dir.length(), 3, gn ? 0.4 + gn * 0.25 : 0.3, r) : [fork.clone(), fork.clone().add(dir)];
    k.add(tube(pts, taper(pts.length, T * 0.5, T * 0.2), near ? 5 : 3), barkShade);
    ends.push(pts[pts.length - 1]);
  }
  // The crown.
  const sq = o.squash ?? 0.8;
  const shade = grad(o.lo, o.hi, fork.y + (H - fork.y) * 0.1, H + 1, 0.1, 0.62);
  const lumps = [];
  const det = near ? 1 : 0;
  if (!near && LITE) {
    lumps.push([C.x, C.y, C.z, Rc * 0.95]);                        // (the Light tier: one crown)
  } else if (!near) {
    // Afar: three or four big lumps in a tight clump.
    lumps.push([C.x, C.y + Vc * 0.15, C.z, Rc * 0.78]);
    for (let i = 0; i < 3; i++) {
      const a = (i / 3) * 6.283 + r();
      lumps.push([C.x + Math.cos(a) * Rc * 0.42, C.y - Vc * 0.15, C.z + Math.sin(a) * Rc * 0.42, Rc * 0.6]);
    }
  } else if (clusters) {
    for (const e of ends) {
      const s = Rc * (0.42 + r() * 0.12);
      lumps.push([e.x, e.y + s * 0.25, e.z, s]);
      for (let j = 0; j < 3; j++) {
        const a = r() * 6.283;
        lumps.push([e.x + Math.cos(a) * s * 0.75, e.y + s * (0.05 + r() * 0.45), e.z + Math.sin(a) * s * 0.75, s * (0.6 + r() * 0.25)]);
      }
    }
    // The crown's top: a dome over the leader.
    const top = new V(C.x, H - Rc * 0.42, C.z);
    lumps.push([top.x, top.y, top.z, Rc * (o.dome === false ? 0.45 : 0.62)]);
    for (let j = 0; j < (o.dome === false ? 0 : 4); j++) {
      const a = (j / 4) * 6.283 + r();
      lumps.push([top.x + Math.cos(a) * Rc * 0.5, top.y - Rc * 0.15 + r() * Rc * 0.2, top.z + Math.sin(a) * Rc * 0.5, Rc * (0.42 + r() * 0.1)]);
    }
    const lead = near ? bough(fork, top.clone().sub(fork), top.distanceTo(fork), 3, 0.25, r) : [fork.clone(), top];
    lead[lead.length - 1].copy(top);
    k.add(tube(lead, taper(lead.length, T * 0.6, T * 0.25), near ? 5 : 3), barkShade);
  } else {
    // A dome of lumps on an ellipsoid shell about the crown's centre, one filling its heart.
    lumps.push([C.x, C.y, C.z, Rc * 0.7]);
    const n = o.lumps, ga = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < n; i++) {
      const yy = 0.85 - (i / (n - 1)) * 1.3, rad = Math.sqrt(Math.max(0, 1 - yy * yy)), a = i * ga + r() * 0.5;
      lumps.push([C.x + Math.cos(a) * rad * Rc * 0.62, C.y + yy * Vc * 0.62, C.z + Math.sin(a) * rad * Rc * 0.62, Rc * (0.4 + r() * 0.14)]);
    }
  }
  for (const [i, [x, y, z, s2]] of lumps.entries()) k.add(lump(x, y, z, s2, s2 * sq, s2, near || i > 0 ? 0 : 1, seed + x * 3.1 + z, clusters ? 0.3 : 0.5), shade);
  // Hanging strands under the crown: lichen beards (Fangorn), switches (willows).
  if (o.strands && near) {
    const sShade = grad(o.strands.lo, o.strands.hi, 0, H, 0.15);
    for (const [x, y, z, s2] of lumps) {
      for (let j = 0; j < o.strands.per; j++) {
        const a = r() * 6.283, d = s2 * (0.45 + r() * 0.45);
        const len = o.strands.len * (0.6 + r() * 0.7);
        k.add(strand(x + Math.cos(a) * d, y - s2 * sq * 0.2, z + Math.sin(a) * d, len, o.strands.r, 0.3, a), sShade);
      }
    }
  }
  if (o.berries && near) {                                          // rowan: bunches of red berries on the crown
    const bShade = grad(o.berries, o.berries, 0, 1, 0.12, 1);
    for (const [x, y, z, s2] of lumps) for (let j = 0; j < 2; j++) {
      const a = r() * 6.283, el = (r() - 0.1) * 1.1;
      k.add(lump(x + Math.cos(a) * Math.cos(el) * s2 * 0.95, y + Math.sin(el) * s2 * sq * 0.95, z + Math.sin(a) * Math.cos(el) * s2 * 0.95, 0.45, 0.45, 0.45, 0, seed + j), bShade);
    }
  }
  return k.build();
}

/** Palms: a ringed trunk curving up to a crown of long drooping fronds (Umbar and the Harad coast). o: H, bend
 * (fraction of H the top stands off), trunk (radius), fronds (count), F (frond length), W (half width), colours. */
function palm(seed, near, o) {
  const k = new Kit(seed), r = k.r;
  const H = o.H * (0.85 + r() * 0.3), a = r() * 6.283, bend = H * o.bend * (0.5 + r());
  const n = near ? 7 : 3;
  const pts = Array.from({ length: n }, (_, i) => {
    const t = i / (n - 1);
    return new V(Math.cos(a) * bend * t * t, H * t, Math.sin(a) * bend * t * t);
  });
  const bark = new THREE.Color(o.bark), band = new THREE.Color(o.bark).multiplyScalar(0.72);
  k.add(tube(pts, taper(n, o.trunk * (near ? 1 : 1.6), o.trunk * 0.7), near ? 6 : LITE ? 3 : 4),
    (m, nn, rr) => (Math.floor(m.y / 0.9) % 2 ? band : bark).clone().multiplyScalar(0.92 + rr * 0.16));
  const top = pts[n - 1];
  const lo = new THREE.Color(o.lo), hi = new THREE.Color(o.hi), tmp = new THREE.Color();
  const nf = near ? o.fronds : LITE ? 4 : 6, segs = near ? 4 : 2;
  for (let i = 0; i < nf; i++) {
    const fa = (i / nf) * 6.283 + r() * 0.4, L = o.F * (0.8 + r() * 0.4), rise = 0.35 + r() * 0.3;
    const dir = new V(Math.cos(fa), 0, Math.sin(fa)), side = new V(-Math.sin(fa), 0, Math.cos(fa));
    const at = (t) => new V(top.x + dir.x * L * t, top.y + L * (rise * t - 0.95 * t * t), top.z + dir.z * L * t);
    for (let j = 0; j < segs; j++) {
      const t0 = j / segs, t1 = (j + 1) / segs;
      const p0 = at(t0), p1 = at(t1), w0 = o.W * Math.sin(Math.PI * Math.min(0.92, t0 + 0.08)), w1 = o.W * Math.sin(Math.PI * Math.min(0.92, t1 + 0.04)) * (j === segs - 1 ? 0.15 : 1);
      const fold = new V(0, -o.W * 0.25, 0);
      const l0 = p0.clone().addScaledVector(side, w0).add(fold), r0 = p0.clone().addScaledVector(side, -w0).add(fold);
      const l1 = p1.clone().addScaledVector(side, w1).add(fold), r1 = p1.clone().addScaledVector(side, -w1).add(fold);
      tmp.copy(lo).lerp(hi, 0.3 + 0.7 * (1 - t0)).multiplyScalar(0.9 + r() * 0.2);
      const c1 = tmp.clone(), c2 = tmp.clone().multiplyScalar(0.82);
      // both sides of each half-leaf (the fronds are seen from below as well as above)
      k.tri(p0, l0, l1, c1); k.tri(p0, l1, p1, c1); k.tri(p0, p1, r1, c2); k.tri(p0, r1, r0, c2);
      k.tri(p0, l1, l0, c2); k.tri(p0, p1, l1, c2); k.tri(p0, r1, p1, c1); k.tri(p0, r0, r1, c1);
    }
  }
  if (near) k.add(lump(top.x, top.y - 0.3, top.z, 0.8, 0.7, 0.8, 0, seed), grad(0x4a3a24, 0x5e4a2e, 0, 1, 0.1, 1));
  return k.build();
}

/** Birch bark: white with black flecks. */
const birchBark = speckle(grad(0x7d7a72, 0x8c8880, 0, 12, 0.06), [[0x2b2926, 0.3]]);   // (well under white: in the map's sun a whiter bark glinted, a scatter of white sticks through every wood)
/** ...and from afar a soft grey: there the trunks are drawn thicker to read, and white they glinted through every
 * wood like a scatter of white sticks. */
const birchBarkFar = grad(0x77746c, 0x86827a, 0, 12, 0.06);
/** Fangorn's bark: old grey-brown, moss green at the foot. */
const mossy = (y1) => {
  const bark = grad(0x4b3f33, 0x655848, 0, y1, 0.16), moss = new THREE.Color(0x4d5f2e);
  return (m, n, r) => (m.y < y1 * 0.55 && r < 0.42 - m.y / y1 * 0.5 ? moss.clone().multiplyScalar(0.85 + r * 0.4) : bark(m, n, r));
};

// The species, by id: each a builder(seed, near). Heights and spreads in metres.
const SPECIES = {
  "spruce-a": (s, n) => conifer(s, n, { H: 24.2, R: 5.1, trunk: 0.5, tiers: 7, base: 0.12, tierH: 0.26, points: 8, droop: 0.22, lo: 0x173022, hi: 0x2d5a3a, bark: 0x4a3626 }),
  "spruce-b": (s, n) => conifer(s, n, { H: 20.9, R: 4.8, trunk: 0.5, tiers: 6, base: 0.1, tierH: 0.3, points: 7, droop: 0.3, lo: 0x1a3324, hi: 0x30603d, bark: 0x4a3626 }),
  fir: (s, n) => conifer(s, n, { H: 15.4, R: 4.3, trunk: 0.4, tiers: 6, base: 0.08, tierH: 0.32, points: 9, droop: 0.12, lo: 0x1c3a34, hi: 0x3a6a52, bark: 0x4a3a2c }),
  "pine-a": (s, n) => broadleaf(s, n, { crown: "clusters", dome: false, H: 22, R: 5.6, trunk: 0.55, forkY: 0.62, boughs: 4, boughUp: 0.45, lumps: 6, squash: 0.5, lean: 0.9,
    bark: [0x6a4a34, 0xb0603a], lo: 0x1f3d2a, hi: 0x3a6a40 }),
  "pine-b": (s, n) => broadleaf(s, n, { crown: "clusters", dome: false, H: 18.7, R: 5, trunk: 0.5, forkY: 0.58, boughs: 3, boughUp: 0.5, lumps: 5, squash: 0.52, lean: 1.4,
    bark: [0x6a4a34, 0xa8583a], lo: 0x223f2c, hi: 0x3d6c42 }),
  "oak-a": (s, n) => broadleaf(s, n, { H: 17.6, R: 5.6, trunk: 0.85, forkY: 0.3, boughs: 5, boughUp: 0.55, lumps: 9, roots: 0.5, gnarl: 0.5,
    bark: [0x4a3c2c, 0x5e4c38], lo: 0x2d5426, hi: 0x5f9440 }),
  "oak-b": (s, n) => broadleaf(s, n, { H: 15.4, R: 4.9, trunk: 0.75, forkY: 0.32, boughs: 4, boughUp: 0.6, lumps: 8, roots: 0.4, gnarl: 0.4,
    bark: [0x4a3c2c, 0x5e4c38], lo: 0x335a28, hi: 0x6a9a42 }),
  "beech-a": (s, n) => broadleaf(s, n, { H: 23.1, R: 4.5, trunk: 0.6, forkY: 0.42, boughs: 4, boughUp: 0.75, lumps: 7, squash: 0.95, roots: 0.25,
    bark: [0x7a776c, 0x8f8c80], lo: 0x355f28, hi: 0x6c9c3e }),
  "beech-b": (s, n) => broadleaf(s, n, { H: 19.8, R: 4.2, trunk: 0.55, forkY: 0.45, boughs: 4, boughUp: 0.7, lumps: 6, squash: 0.9, roots: 0.25,
    bark: [0x7a776c, 0x8f8c80], lo: 0x3a6428, hi: 0x74a442 }),
  "birch-a": (s, n) => broadleaf(s, n, { H: 16.5, R: 3.1, trunk: 0.3, forkY: 0.32, boughs: 3, boughUp: 0.8, lumps: 5, squash: 1.05, lean: 0.9,
    barkShade: n ? birchBark : birchBarkFar, lo: 0x5a8a36, hi: 0x9cc458 }),
  "birch-b": (s, n) => broadleaf(s, n, { H: 14.3, R: 2.8, trunk: 0.28, forkY: 0.35, boughs: 3, boughUp: 0.85, lumps: 4, squash: 1.1, lean: 1.2,
    barkShade: n ? birchBark : birchBarkFar, lo: 0x6a9238, hi: 0xa8c85a }),
  willow: (s, n) => broadleaf(s, n, { H: 13.2, R: 4.5, trunk: 0.8, forkY: 0.28, boughs: 4, boughUp: 0.45, lumps: 7, squash: 0.72, lean: 1.2, gnarl: 0.6,
    bark: [0x5a5446, 0x6e6858], lo: 0x587c38, hi: 0x8cb452, strands: { per: 4, len: 5, r: 0.45, lo: 0x5f8538, hi: 0x9abd5a } }),
  rowan: (s, n) => broadleaf(s, n, { H: 11, R: 2.7, trunk: 0.32, forkY: 0.45, boughs: 3, boughUp: 0.7, lumps: 5, squash: 0.85, lean: 0.8,
    bark: [0x6e665a, 0x847a6a], lo: 0x3e6a2c, hi: 0x6e9c40, berries: 0xc8321e }),
  // Fangorn: the old trees, huge and gnarled, hung with beards of lichen.
  "ent-a": (s, n) => broadleaf(s, n, { crown: "clusters", H: 28.6, R: 9.8, trunk: 2.6, forkY: 0.24, boughs: 6, boughUp: 0.38, lumps: 13, roots: 1.0, gnarl: 1.4, sides: 9, squash: 0.7,
    barkShade: mossy(9), lo: 0x2a4224, hi: 0x5a7a38, strands: { per: 3, len: 4.5, r: 0.5, lo: 0x55603f, hi: 0x76805a } }),
  "ent-b": (s, n) => broadleaf(s, n, { crown: "clusters", H: 25.3, R: 8.8, trunk: 2.3, forkY: 0.22, boughs: 5, boughUp: 0.4, lumps: 11, roots: 1.1, gnarl: 1.6, sides: 9, squash: 0.68,
    barkShade: mossy(7), lo: 0x2e4626, hi: 0x62823c, strands: { per: 3, len: 4, r: 0.5, lo: 0x55603f, hi: 0x76805a } }),
  "ent-c": (s, n) => broadleaf(s, n, { H: 33, R: 6.3, trunk: 1.7, forkY: 0.42, boughs: 5, boughUp: 0.7, lumps: 10, roots: 0.9, gnarl: 1.2, sides: 8, squash: 0.85,
    barkShade: mossy(12), lo: 0x263e26, hi: 0x4e7040, strands: { per: 2, len: 5, r: 0.45, lo: 0x55603f, hi: 0x76805a } }),
  // Mirkwood: dark and close, the trunks huge and gnarled, the boughs twisted.
  "mirk-a": (s, n) => broadleaf(s, n, { crown: "clusters", H: 27.5, R: 5.6, trunk: 1.5, forkY: 0.4, boughs: 5, boughUp: 0.65, lumps: 10, roots: 0.9, gnarl: 1.5, sides: 8, squash: 0.85,
    bark: [0x2a2622, 0x3a342c], lo: 0x142218, hi: 0x2e4228, strands: { per: 1, len: 4, r: 0.35, lo: 0x2a3424, hi: 0x3f4a34 } }),
  "mirk-b": (s, n) => broadleaf(s, n, { H: 24.2, R: 4.9, trunk: 1.3, forkY: 0.36, boughs: 4, boughUp: 0.7, lumps: 8, roots: 0.8, gnarl: 1.7, sides: 8, squash: 0.9,
    bark: [0x2e2824, 0x3e362e], lo: 0x18261a, hi: 0x33482c }),
  // The Old Forest: grey, old and watchful.
  "old-a": (s, n) => broadleaf(s, n, { crown: "clusters", H: 22, R: 6.3, trunk: 1.5, forkY: 0.3, boughs: 5, boughUp: 0.5, lumps: 10, roots: 0.9, gnarl: 1.6, sides: 8, squash: 0.72,
    bark: [0x585448, 0x6c6858], lo: 0x2c4626, hi: 0x587a38, strands: { per: 2, len: 3, r: 0.4, lo: 0x4e5a3a, hi: 0x6a7650 } }),
  // Ithilien and the south (TT IV-4: "cedars, cypresses ... olive and bay"): dark spires of cypress, cedars spreading
  // their boughs in flat layers, silver-green olives on gnarled trunks; palms on the far southern shores.
  cypress: (s, n) => conifer(s, n, { H: 17, R: 1.9, trunk: 0.3, tiers: 9, base: 0.05, tierH: 0.32, points: 7, droop: 0.04, lo: 0x162e1e, hi: 0x2a4e32, bark: 0x4a3a2c }),
  cedar: (s, n) => conifer(s, n, { H: 19, R: 7.2, trunk: 0.75, tiers: 5, base: 0.3, tierH: 0.09, points: 9, droop: 0.04, lo: 0x1e3a2c, hi: 0x3a5e46, bark: 0x5a4636 }),
  olive: (s, n) => broadleaf(s, n, { crown: "clusters", dome: false, H: 8, R: 3.8, trunk: 0.6, forkY: 0.24, boughs: 4, boughUp: 0.5, lumps: 6, squash: 0.66, gnarl: 1.4, roots: 0.4,
    bark: [0x5c5448, 0x726a5a], lo: 0x56623e, hi: 0x97a274 }),
  // Hollin (Eregion): "holly-trees ... the land of Hollin" (FR II-3, II-4): dark glossy domes with red berries.
  holly: (s, n) => broadleaf(s, n, { H: 9.5, R: 3.4, trunk: 0.35, forkY: 0.1, boughs: 3, boughUp: 0.9, lumps: 10, squash: 1.5, roots: 0.2,
    bark: [0x6a675e, 0x7c786c], lo: 0x12301a, hi: 0x2a5430, berries: 0xc01e14 }),
  "palm-a": (s, n) => palm(s, n, { H: 15, bend: 0.16, trunk: 0.42, fronds: 9, F: 5.6, W: 0.9, bark: 0x7a6248, lo: 0x2c4a1c, hi: 0x6a8a32 }),
  "palm-b": (s, n) => palm(s, n, { H: 11, bend: 0.26, trunk: 0.38, fronds: 8, F: 5, W: 0.85, bark: 0x6e5840, lo: 0x2e4c1e, hi: 0x728e38 }),
  // Lothlórien: the mallorns, smooth silver-grey and crowned with gold.
  "mallorn-a": (s, n) => broadleaf(s, n, { H: 44, R: 7.5, trunk: 1.6, forkY: 0.4, boughs: 5, boughUp: 0.7, lumps: 11, roots: 0.6, sides: 9, squash: 0.62, lean: 0.25,
    bark: [0x7c776b, 0xa59f90], lo: 0x8a5a0e, hi: 0xdca632 }),
  "mallorn-b": (s, n) => broadleaf(s, n, { H: 37.4, R: 6.8, trunk: 1.4, forkY: 0.38, boughs: 4, boughUp: 0.75, lumps: 9, roots: 0.5, sides: 8, squash: 0.66, lean: 0.25,
    bark: [0x7c776b, 0xa59f90], lo: 0x946412, hi: 0xe4b03a }),
};

/** The far-view family of a species: the light pieces are drawn in batches per family. */
export function familyOf(id) {
  if (/^(spruce|fir|cypress)/.test(id)) return "conifer";
  if (/^(pine|cedar)/.test(id)) return "pine";
  if (/^palm/.test(id)) return "palm";
  if (/^birch/.test(id)) return "birch";
  if (/^(ent|old)/.test(id)) return "ancient";
  if (/^mirk/.test(id)) return "mirk";
  if (/^mallorn/.test(id)) return "mallorn";
  return "broad";
}
const FAMILY_REP = { conifer: "spruce-a", pine: "pine-a", birch: "birch-a", ancient: "ent-a", mirk: "mirk-a", mallorn: "mallorn-a", broad: "oak-a", palm: "palm-a" };

export const SPECIES_IDS = Object.keys(SPECIES);

/** Only the families' light pieces (the "Arda and our Earth" film draws its woods with these, seen from afar). */
export function buildFarTrees({ lite = false } = {}) {
  const far = {}, was = LITE;
  LITE = lite || was;
  for (const fam in FAMILY_REP) far[fam] = SPECIES[FAMILY_REP[fam]](7 + fam.length * 13, false);
  LITE = was;
  return far;
}

/** Build every species' near geometry, and each family's light piece. */
export function buildTreeKit() {
  const near = {}, far = {};
  SPECIES_IDS.forEach((id, i) => { near[id] = SPECIES[id](101 + i * 17, true); });
  for (const fam in FAMILY_REP) far[fam] = SPECIES[FAMILY_REP[fam]](7 + fam.length * 13, false);
  return { near, far };
}
