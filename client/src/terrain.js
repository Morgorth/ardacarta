// Terrain mesh + physically based, data-driven ground material (TSL).
import * as THREE from "three/webgpu";
import { groundLayer, groundTriplanar } from "./ground-kit.js";
import {
  texture, vec2, vec3, float, color, positionWorld, normalWorld, mix, smoothstep, clamp, sin, step,
  mx_fractal_noise_float, mx_cell_noise_float, transformNormalToView, normalize, uniform,
} from "three/tsl";

/**
 * A terrain grid mesh. `t` = { heights, width, height, res, sizeX, sizeZ, offsetX, offsetZ,
 * normalTex, maskTex }. Options: stride (vertex step in pixels), hole (skip triangles inside
 * |x|<hole.x, |z|<hole.z, used by the context ring), skirt (metres of wall hung from the edges).
 */
export function buildTerrainMesh(t, { stride = 2, hole = null, holes = [], skirt = 0, geomNormals = false, kit = null } = {}) {
  const { heights, width: W, height: H, res, sizeX, sizeZ, offsetX = 0, offsetZ = 0 } = t;
  const nx = Math.floor((W - 1) / stride) + 1;
  const nz = Math.floor((H - 1) / stride) + 1;
  const pos = new Float32Array((nx * nz + (skirt ? 2 * (nx + nz) : 0)) * 3);
  for (let j = 0; j < nz; j++) {
    for (let i = 0; i < nx; i++) {
      const c = i * stride, r = j * stride, k = (j * nx + i) * 3;
      pos[k] = (c + 0.5) * res - sizeX / 2 + offsetX;
      pos[k + 1] = heights[r * W + c];
      pos[k + 2] = (r + 0.5) * res - sizeZ / 2 + offsetZ;
    }
  }
  const idx = [];
  for (let j = 0; j < nz - 1; j++) {
    for (let i = 0; i < nx - 1; i++) {
      const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1;
      const x = pos[a * 3] + stride * res / 2, z = pos[a * 3 + 2] + stride * res / 2;
      if (hole && Math.abs(x) < hole.x && Math.abs(z) < hole.z) continue;
      if (holes.length && holes.some((h) => x > h.x0 && x < h.x1 && z > h.z0 && z < h.z1)) continue;
      idx.push(a, c, b, b, c, d);
    }
  }
  if (skirt) {
    // Hang a wall below each edge so seams with the surrounding land never show.
    let v = nx * nz;
    const edge = (list) => {
      const first = v;
      for (const e of list) {
        pos[v * 3] = pos[e * 3]; pos[v * 3 + 1] = pos[e * 3 + 1] - skirt; pos[v * 3 + 2] = pos[e * 3 + 2];
        v++;
      }
      for (let k = 0; k < list.length - 1; k++) {
        const a = list[k], b = list[k + 1], a2 = first + k, b2 = first + k + 1;
        idx.push(a, a2, b, b, a2, b2, a, b, a2, b, b2, a2); // both windings: visible from either side
      }
    };
    edge([...Array(nx).keys()]);
    edge([...Array(nx).keys()].map((i) => (nz - 1) * nx + i));
    edge([...Array(nz).keys()].map((j) => j * nx));
    edge([...Array(nz).keys()].map((j) => j * nx + nx - 1));
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setIndex(new THREE.BufferAttribute(new Uint32Array(idx), 1));
  geo.computeVertexNormals();
  geo.computeBoundingSphere();
  const mesh = new THREE.Mesh(geo, terrainMaterial(t, geomNormals, kit));
  mesh.receiveShadow = true;
  mesh.castShadow = true;
  return mesh;
}

export function buildTerrain(region, holes = [], kit = null) {
  const { meta } = region;
  const group = new THREE.Group();
  group.add(buildTerrainMesh({
    heights: region.heights, width: meta.width, height: meta.height, res: meta.res_m,
    sizeX: region.sizeX, sizeZ: region.sizeZ, normalTex: region.normalTex, maskTex: region.maskTex,
    mask2Tex: region.mask2Tex,
  }, { stride: 2, skirt: 150, holes, kit }));
  const c = region.context;
  if (c) {
    const ring = buildTerrainMesh({
      heights: c.heights, width: c.width, height: c.height, res: c.res_m, sizeX: c.sizeX, sizeZ: c.sizeZ,
      offsetX: c.offset[0], offsetZ: c.offset[1], normalTex: c.normalTex, maskTex: c.maskTex, mask2Tex: c.mask2Tex,
    }, { stride: 1, hole: { x: region.sizeX / 2 - c.res_m, z: region.sizeZ / 2 - c.res_m }, kit });
    ring.castShadow = false;
    group.add(ring);
  }
  return group;
}

export const terrainUniforms = {
  snowLine: uniform(0.0), // reserved for seasons
};

export function terrainMaterial(t, geomNormals = false, kit = null) {
  const { sizeX, sizeZ, normalTex, maskTex, mask2Tex, offsetX = 0, offsetZ = 0 } = t;
  const m = new THREE.MeshStandardNodeMaterial();

  const p = positionWorld.xz;
  const uvT = p.sub(vec2(offsetX, offsetZ)).div(vec2(sizeX, sizeZ)).add(0.5);
  // Detail patches carry their own (finer) geometry, so they use its normals.
  const nW = geomNormals ? normalize(normalWorld) : normalize(texture(normalTex, uvT).xyz.mul(2).sub(1));
  const masks = texture(maskTex, uvT);
  const forestW = masks.r, farmW = masks.g, snowM = masks.b, wetW = masks.a;
  const masks2 = texture(mask2Tex, uvT);
  const builtW = masks2.r, burntW = masks2.g, barrenW = masks2.b;
  const h = positionWorld.y;
  const slope = float(1).sub(nW.y); // 0 flat .. 1 vertical

  // Noise at three scales so nothing looks tiled from any distance.
  const nL = mx_fractal_noise_float(p.mul(0.0006), 4, 2.0, 0.5).mul(0.5).add(0.5);  // ~1.5 km
  const nM = mx_fractal_noise_float(p.mul(0.007), 3, 2.0, 0.55).mul(0.5).add(0.5);  // ~150 m
  const nF = mx_fractal_noise_float(p.mul(0.06), 3, 2.0, 0.5).mul(0.5).add(0.5);    // ~15 m

  // Grassland: green with dry patches (sRGB hex is converted to linear by three).
  let grass = mix(color(0x4f6328), color(0x758638), nM);
  grass = mix(grass, color(0x8b8350), smoothstep(0.55, 0.8, nL).mul(0.7));
  grass = mix(grass, color(0x3f5223), smoothstep(0.6, 0.9, nF).mul(0.35));

  // Fields of Dale: a patchwork of plots with hedgerow-dark edges.
  // Field plots: rotated, slightly warped cells so they don't read as a grid.
  const rp = vec2(p.x.mul(0.83).sub(p.y.mul(0.56)), p.x.mul(0.56).add(p.y.mul(0.83)));
  const cellUV = rp.div(vec2(460.0, 280.0)).add(vec2(nL.mul(1.2), nM.mul(0.5)));
  const cellId = mx_cell_noise_float(cellUV);
  const fieldTone = mix(color(0x6c7a33), color(0x8e8c45), cellId);           // pasture .. ripening
  const field = mix(fieldTone, color(0x9b8a55), step(0.82, cellId).mul(0.6)); // a few ploughed plots

  // Forest canopy as seen from above (instanced trees add the 3D near the camera).
  const canopy = mix(color(0x223318), color(0x34471f), nF).mul(mix(float(0.75), float(1.1), nM));

  // Rock: layered, warm-grey stone with strata following height.
  const strata = sin(h.mul(0.045).add(nM.mul(5.0))).mul(0.5).add(0.5);
  let rock = mix(color(0x5b5650), color(0x8b857c), nM);
  rock = mix(rock, color(0x6e655a), strata.mul(0.45));
  rock = mix(rock, color(0x3d3a37), smoothstep(0.65, 0.95, nF).mul(0.5));
  const scree = mix(color(0x80786d), color(0x9b9386), nF);

  const snow = mix(color(0xe9eef4), color(0xf7f9fc), nF);
  // The Desolation: dry, grey-brown ground with a few dead tufts; charred at its heart.
  const barren = mix(mix(color(0x6f6450), color(0x8d8166), nM), color(0x6b6a45), smoothstep(0.62, 0.85, nF).mul(0.5));
  const burnt = mix(mix(color(0x2a2623), color(0x4a4540), nM), color(0x5b4030), smoothstep(0.7, 0.9, nF).mul(0.4));
  const built = mix(color(0x6a6155), color(0x857b6c), nF);
  const wet = color(0x3e4d24);

  // Layer weights.
  const rockW = smoothstep(0.16, 0.32, slope.add(nF.sub(0.5).mul(0.12)));
  const screeW = smoothstep(0.12, 0.2, slope).mul(float(1).sub(rockW)).mul(smoothstep(900, 1300, h));
  // Snow only holds on gentler ground; crags and gullies stay dark rock.
  const snowW = smoothstep(0.55, 0.9, snowM.add(nM.sub(0.5).mul(0.5)).add(nF.sub(0.5).mul(0.2)))
    .mul(float(1).sub(smoothstep(0.22, 0.42, slope.add(nF.sub(0.5).mul(0.1)))));

  let albedo = grass;
  albedo = mix(albedo, field, clamp(farmW.mul(0.9).sub(nL.mul(0.15)), 0, 0.7));
  albedo = mix(albedo, wet, wetW.mul(0.55));
  albedo = mix(albedo, barren, clamp(barrenW.mul(1.2).add(nM.sub(0.5).mul(0.3)), 0, 1));
  albedo = mix(albedo, burnt, clamp(burntW.mul(1.2).add(nM.sub(0.5).mul(0.4)), 0, 1));
  albedo = mix(albedo, built, builtW.mul(0.85));
  albedo = mix(albedo, canopy, clamp(forestW.mul(1.2), 0, 1));
  albedo = mix(albedo, scree, screeW);
  albedo = mix(albedo, rock, rockW);
  albedo = mix(albedo, snow, snowW);
  albedo = albedo.mul(mix(float(0.82), float(1.12), nL));

  if (kit) return photoMaterial(m, kit, { p, nW, h, slope, forestW, farmW, wetW, builtW, burntW, barrenW, snowW, rockW, screeW, nL, nM, nF, cellId });
  m.colorNode = albedo;
  m.roughnessNode = mix(mix(float(0.95), float(0.82), rockW), float(0.42), snowW);
  m.metalnessNode = float(0);
  // Per-pixel normal from the 38 m normal map, plus a little fine relief noise.
  const fine = vec3(nF.sub(0.5).mul(0.25), 0, nM.sub(0.5).mul(0.25)).mul(float(1).sub(snowW.mul(0.7)));
  m.normalNode = transformNormalToView(normalize(nW.add(fine)));
  return m;
}

/** The photo-scanned ground (CC0): same weights as the procedural look, real materials. */
function photoMaterial(m, kit, w) {
  const { p, nW, h, slope, forestW, farmW, wetW, builtW, burntW, barrenW, snowW, rockW, screeW, nL, nM, nF, cellId } = w;
  const L = (id, o) => groundLayer(kit, id, p, o);
  const blend = (a, b, k) => (!b ? a : !a ? b : {
    albedo: mix(a.albedo, b.albedo, k), rough: mix(a.rough, b.rough, k), normal: mix(a.normal, b.normal, k), ao: mix(a.ao, b.ao, k),
  });
  let g = blend(L("grass-lush"), L("meadow"), smoothstep(0.35, 0.75, nM).mul(0.7));
  g = blend(g, L("grass-dry"), smoothstep(0.55, 0.85, nL).mul(0.6));
  // Fields: each plot ploughed, ripening or in pasture.
  const plot = blend(blend(L("grass-dry"), L("dirt", { scale: 3 }), step(0.62, cellId)), L("meadow"), step(0.86, cellId));
  g = blend(g, plot, clamp(farmW.mul(0.9).sub(nL.mul(0.15)), 0, 0.85));
  g = blend(g, L("mud"), wetW.mul(0.55));
  g = blend(g, L("grass-dry"), barrenW.mul(0.7));
  g = blend(g, L("ash"), clamp(burntW.mul(1.2).add(nM.sub(0.5).mul(0.4)), 0, 1));
  g = blend(g, L("dirt", { scale: 3 }), builtW.mul(0.9));
  g = blend(g, blend(L("forest-floor"), L("needles"), smoothstep(600, 900, h)), clamp(forestW.mul(1.2), 0, 1));
  g = blend(g, L("scree"), screeW);
  const rock = blend(L("rock-granite", { scale: 1.2 }), L("moss-rock"), clamp(forestW.add(wetW).mul(0.8), 0, 0.8));
  g = blend(g, rock, rockW);
  g = blend(g, groundTriplanar(kit, "cliff", positionWorld, nW), smoothstep(0.42, 0.6, slope));
  g = blend(g, L("snow"), snowW);

  let albedo = g.albedo.mul(mix(float(0.86), float(1.1), nL)).mul(mix(float(0.55), float(1.0), g.ao));
  m.colorNode = albedo;
  m.roughnessNode = g.rough;
  m.metalnessNode = float(0);
  m.normalNode = transformNormalToView(normalize(nW.add(vec3(g.normal.x, 0, g.normal.y.negate()).mul(0.9))));
  return m;
}
