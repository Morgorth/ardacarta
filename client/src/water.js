// Lakes (reflective WaterMesh) and rivers (ribbons following the terrain).
import * as THREE from "three/webgpu";
import { WaterMesh } from "three/addons/objects/WaterMesh.js";
import { color, float, positionWorld, mx_fractal_noise_float, time, vec2, normalize, vec3, transformNormalToView } from "three/tsl";

/** A tileable ripple normal map generated in code (sum of integer-frequency waves). */
function rippleNormals(size = 256) {
  const hgt = new Float32Array(size * size);
  const waves = [];
  let s = 12345;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 48; i++) {
    const fx = Math.round((rnd() * 2 - 1) * 14), fy = Math.round((rnd() * 2 - 1) * 14);
    waves.push([fx, fy, rnd() * Math.PI * 2, 1 / (1 + Math.hypot(fx, fy))]);
  }
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    let v = 0;
    for (const [fx, fy, ph, a] of waves) v += a * Math.sin(2 * Math.PI * (fx * x + fy * y) / size + ph);
    hgt[y * size + x] = v;
  }
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const dx = hgt[y * size + ((x + 1) % size)] - hgt[y * size + ((x - 1 + size) % size)];
    const dy = hgt[((y + 1) % size) * size + x] - hgt[((y - 1 + size) % size) * size + x];
    const n = new THREE.Vector3(-dx * 1.6, -dy * 1.6, 1).normalize();
    const k = (y * size + x) * 4;
    data[k] = (n.x * 0.5 + 0.5) * 255; data[k + 1] = (n.y * 0.5 + 0.5) * 255; data[k + 2] = (n.z * 0.5 + 0.5) * 255; data[k + 3] = 255;
  }
  const tex = new THREE.DataTexture(data, size, size);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.needsUpdate = true;
  return tex;
}

export function buildWater(region, sunDir) {
  const group = new THREE.Group();
  const normals = rippleNormals();
  const lakes = [];
  for (const lake of region.meta.water.lakes) {
    const shape = new THREE.Shape(lake.ring.map(([x, z]) => new THREE.Vector2(x, -z)));
    const geo = new THREE.ShapeGeometry(shape, 8);
    geo.rotateX(-Math.PI / 2);
    const water = new WaterMesh(geo, {
      waterNormals: normals, sunDirection: sunDir.clone(), sunColor: 0xfff1d8,
      waterColor: 0x16323d, distortionScale: 2.2, size: 0.6, resolutionScale: 0.5,
    });
    water.position.y = lake.surface + 0.6;
    water.receiveShadow = true;
    group.add(water);
    lakes.push(water);
  }

  // Rivers: a ribbon hugging the terrain, with a moving ripple normal.
  const riverMat = new THREE.MeshStandardNodeMaterial({ polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
  const flow = mx_fractal_noise_float(positionWorld.xz.mul(0.02).add(vec2(time.mul(0.6), time.mul(0.25))), 3, 2.0, 0.5);
  riverMat.colorNode = color(0x274650).mul(float(0.85).add(flow.mul(0.15)));
  riverMat.roughnessNode = float(0.12);
  riverMat.metalnessNode = float(0.0);
  riverMat.normalNode = transformNormalToView(normalize(vec3(flow.mul(0.25), 1, flow.mul(0.2))));
  for (const r of region.meta.water.rivers) {
    const geo = riverRibbon(region, r.points, Math.max(r.width_m, 45));
    if (geo) {
      const mesh = new THREE.Mesh(geo, riverMat);
      mesh.receiveShadow = true;
      group.add(mesh);
    }
  }
  return { group, lakes };
}

function riverRibbon(region, pts, width) {
  const { sizeX, sizeZ, heightAt } = region;
  const inside = ([x, z]) => Math.abs(x) < sizeX / 2 - 50 && Math.abs(z) < sizeZ / 2 - 50;
  // Densify to ~30 m steps, keep the part inside the region.
  const dense = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1];
    const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 30));
    for (let k = 0; k < n; k++) dense.push([ax + (bx - ax) * k / n, az + (bz - az) * k / n]);
  }
  dense.push(pts[pts.length - 1]);
  const run = dense.filter(inside);
  if (run.length < 2) return null;
  // Smooth the path a little so the ribbon doesn't kink.
  for (let pass = 0; pass < 3; pass++) {
    for (let i = 1; i < run.length - 1; i++) {
      run[i] = [(run[i - 1][0] + 2 * run[i][0] + run[i + 1][0]) / 4, (run[i - 1][1] + 2 * run[i][1] + run[i + 1][1]) / 4];
    }
  }
  const pos = [], idx = [];
  let yPrev = Infinity;
  for (let i = 0; i < run.length; i++) {
    const [x, z] = run[i];
    const [nx, nz] = run[Math.min(i + 1, run.length - 1)], [px, pz] = run[Math.max(i - 1, 0)];
    let tx = nx - px, tz = nz - pz;
    const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
    // A stream at the source, widening downstream.
    const w = width * Math.min(1, 0.25 + i / 120);
    const ox = -tz * w / 2, oz = tx * w / 2;
    // Hug the ground: the pipeline already carved the channel so it descends.
    const y = Math.min(heightAt(x, z), Math.max(heightAt(x + ox, z + oz), heightAt(x - ox, z - oz))) + 1.2;
    yPrev = y;
    pos.push(x + ox, y, z + oz, x - ox, y, z - oz);
    if (i > 0) { const a = (i - 1) * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  return geo;
}
