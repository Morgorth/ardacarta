// Rivers as water ribbons following the terrain, widening downstream.
import * as THREE from "three/webgpu";
import { color, float, vec2, vec3, positionWorld, time, normalize, mx_noise_float, transformNormalToView, mix } from "three/tsl";
import { groundUniforms } from "./ground-material.js";

export function buildRivers(atlas) {
  const m = new THREE.MeshStandardNodeMaterial({ polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const p = positionWorld.xz;
  const flow = mx_noise_float(p.mul(2.2).add(vec2(time.mul(0.25), time.mul(0.18))));
  m.colorNode = mix(color(0x24505a), color(0x335f66), flow.mul(0.5).add(0.5)).mul(float(1).sub(groundUniforms.far));
  m.roughnessNode = float(0.16);
  m.metalnessNode = float(0);
  m.normalNode = transformNormalToView(normalize(vec3(flow.mul(0.12), 1, flow.mul(0.08))));
  m.opacityNode = float(1).sub(groundUniforms.far);
  m.transparent = true;

  const group = new THREE.Group();
  for (const r of atlas.meta.rivers || []) {
    // Densify (~0.4 km), smooth, and keep only what lies on the map.
    const pts = [];
    for (let i = 0; i < r.points.length - 1; i++) {
      const [ax, az] = r.points[i], [bx, bz] = r.points[i + 1];
      const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 0.4));
      for (let k = 0; k < n; k++) pts.push([ax + (bx - ax) * k / n, az + (bz - az) * k / n]);
    }
    pts.push(r.points[r.points.length - 1]);
    for (let pass = 0; pass < 6; pass++) {
      for (let i = 1; i < pts.length - 1; i++) {
        pts[i] = [(pts[i - 1][0] + 2 * pts[i][0] + pts[i + 1][0]) / 4, (pts[i - 1][1] + 2 * pts[i][1] + pts[i + 1][1]) / 4];
      }
    }
    const inside = pts.filter(([x, z]) => Math.abs(x) < atlas.sizeX / 2 - 5 && Math.abs(z) < atlas.sizeZ / 2 - 5);
    if (inside.length < 2) continue;
    const pos = [], idx = [];
    for (let i = 0; i < inside.length; i++) {
      const [x, z] = inside[i];
      const [nx, nz] = inside[Math.min(i + 1, inside.length - 1)], [px, pz] = inside[Math.max(i - 1, 0)];
      let tx = nx - px, tz = nz - pz;
      const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
      const w = 0.3 + Math.min(1.0, i / 1100);            // km: a stream at the source, broad downstream
      const ox = -tz * w / 2, oz = tx * w / 2;
      const y = Math.min(atlas.heightAt(x, z), atlas.heightAt(x + ox, z + oz), atlas.heightAt(x - ox, z - oz)) + 0.12;
      pos.push(x + ox, y, z + oz, x - ox, y, z - oz);
      if (i > 0) { const a = (i - 1) * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    const mesh = new THREE.Mesh(geo, m);
    mesh.receiveShadow = true;
    mesh.renderOrder = 2;
    group.add(mesh);
  }
  return group;
}
