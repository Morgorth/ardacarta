// Campaign-map settlements: a hand-crafted hero piece where one exists for the
// place, otherwise the town kit of the place's culture, scaled up as miniatures.
import * as THREE from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { SCALE, HERO_SCALE } from "./heroes.js";
import { positionGeometry, abs, pow, smoothstep, step, mix, float } from "three/tsl";

// Landforms are scaled like the terrain (about 1.6x across, 7.5x up) rather than as miniatures.
const SCALE_OVERRIDE = { "place/mount-doom": [0.0016, 0.0075, 0.0016] };
// Places drawn by the terrain itself: Erebor is the terrain's Mountain; its Front Gate
// (a place of its own) carries the miniature.
// (The Front Porch model does not yet sit well on the exaggerated crest of the Misty Mountains.)
const NO_MODEL = new Set(["place/erebor", "place/moria", "place/front-porch"]);
// Heroes set into a slope: lowered (scene units) so the back sinks into the mountain and
// the front terrace meets the falling ground instead of overhanging it.
const Y_OFFSET = {};
// Which way a hero's front (+Z) faces, as a compass bearing (180 = south).
const FACING = { "place/minas-tirith": 90, "place/helms-deep": 0, "place/edoras": 180, "place/isengard": 180,
  "place/grey-havens": 270, "place/dol-amroth": 200, "place/lake-town": 180, "place/moria": 270, "place/west-gate": 270, "place/argonath": 180, "place/front-gate": 180,
  "place/dale": 180, "place/dale-ruins": 180, "place/ravenhill": 180,
  "place/osgiliath-ruins": 90, "place/osgiliath": 90, "place/dunharrow": 0, "place/erech": 180,
  "place/cair-andros": 143, "place/rauros": 180, "place/minas-morgul": 270, "place/morannon": 0,
  "place/bree": 270 };   // Bree on the western side of its hill (FR I-9)

/**
 * The model's material, with its ground plate dissolving into the land at the rim (dithered,
 * so no sorting): the square or round plate of every miniature otherwise reads as a tile.
 * Only near ground level (walls and towers at the edge stay whole). `half` in model metres.
 */
function edgeFaded(src, half) {
  const m = new THREE.MeshStandardNodeMaterial();
  for (const k of ["name", "map", "vertexColors", "roughness", "metalness", "roughnessMap", "metalnessMap", "normalMap",
    "normalScale", "emissiveMap", "emissiveIntensity", "aoMap", "side", "alphaTest"]) {
    if (src[k] !== undefined && src[k] !== null) m[k] = src[k];
  }
  m.color.copy(src.color);
  if (src.emissive) m.emissive.copy(src.emissive);
  const g = positionGeometry.toVarying();          // instancing rewrites positionLocal: use the raw geometry
  const e = pow(pow(abs(g.x).div(half[0]), 4).add(pow(abs(g.z).div(half[1]), 4)), 0.25);   // 1 at a square or round rim
  const nearGround = float(1).sub(step(30.0, g.y));   // raised banks and plates too; tall walls stand above
  m.opacityNode = mix(float(1), smoothstep(1.0, 0.9, e), nearGround);
  m.alphaHash = true;
  return m;
}

function kitFor(pl, byId) {
  const c = pl.culture, t = pl.type;
  const tries = {
    gondor: { city: "town-gondor", town: "town-gondor", village: "village-gondor", fortress: "fort-gondor", haven: "haven-gondor", ruin: "ruin-town" },
    rohan: { town: "town-rohan", village: "village-rohan", fortress: "town-rohan", dwelling: "village-rohan" },
    northmen: { town: "town-northmen", village: "village-northmen", dwelling: "village-northmen", ruin: "ruin-town" },
    hobbit: { village: "village-hobbit", town: "village-hobbit", dwelling: "village-hobbit" },
    elf: { city: "town-elven", town: "town-elven", haven: "haven-elven", dwelling: "town-elven" },
    dwarf: { delving: "delving-dwarf", landmark: "delving-dwarf" },
    dark: { fortress: "fortress-dark", tower: "tower-dark", city: "fortress-dark" },
    numenorean: { city: "ruin-town", town: "ruin-town", ruin: "ruin-town", fortress: "fortress-numenorean", landmark: "ruin-tower" },
    corsair: { haven: "haven-gondor" },
  }[c] || {};
  const id = tries[t] || (t === "ruin" ? "ruin-tower" : null);
  return id && byId[id] ? id : null;
}

export async function buildSettlements(atlas, catalog) {
  const group = new THREE.Group();
  const { all, byId, heroFor } = catalog;

  const want = {};
  for (const pl of atlas.meta.places) {
    if (NO_MODEL.has(pl.id)) continue;
    if (["realm", "range", "forest", "water", "peak", "pass", "crossing"].includes(pl.type) && !heroFor[pl.id]) continue;
    const id = heroFor[pl.id] || kitFor(pl, byId);
    if (id) (want[id] ||= []).push(pl);
  }
  const loader = new GLTFLoader();
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  let placed = 0;
  await Promise.all(Object.entries(want).map(async ([id, list]) => {
    const e = byId[id];
    let gltf;
    try { gltf = await loader.loadAsync(new URL(`../assets/models/map/${e.dir}/${e.file}`, import.meta.url).href); }
    catch (err) { console.warn("[ArdaMap] could not load", id, err); return; }
    const hero = !!e.hero_for;
    const half = [(e.size_m?.[0] || 400) / 2 * 1.04, (e.size_m?.[1] || 400) / 2 * 1.04];
    const fade = !SCALE_OVERRIDE[list[0].id];          // landforms (Mount Doom) keep their skirts
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      const im = new THREE.InstancedMesh(o.geometry, fade ? edgeFaded(o.material, half) : o.material, list.length);
      list.forEach((pl, k) => {
        const bearing = FACING[pl.id] ?? ((pl.x * 7.3 + pl.z * 3.1) % 360);
        p.set(pl.x, atlas.heightAt(pl.x, pl.z) - 0.02 + (Y_OFFSET[pl.id] || 0), pl.z);
        q.setFromAxisAngle(up, Math.PI - THREE.MathUtils.degToRad(bearing));
        const o = SCALE_OVERRIDE[pl.id];
        if (o) s.set(o[0], o[1], o[2]); else s.setScalar(hero ? HERO_SCALE : SCALE);
        m4.compose(p, q, s);
        im.setMatrixAt(k, m4);
      });
      im.castShadow = true;
      im.receiveShadow = true;
      im.computeBoundingSphere();
      group.add(im);
    });
    placed += list.length;
  }));
  console.info(`[ArdaMap] settlements: ${placed} placed from ${all.length} catalogue models`);
  return { group, count: placed };
}
