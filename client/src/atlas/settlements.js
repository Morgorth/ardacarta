// Campaign-map settlements: a hand-crafted hero piece where one exists for the
// place, otherwise the town kit of the place's culture, scaled up as miniatures.
import * as THREE from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const SCALE = 0.009;          // scene units (km) per metre: miniatures ~9x life size
const HERO_SCALE = 0.011;
// Which way a hero's front (+Z) faces, as a compass bearing (180 = south).
const FACING = { "place/minas-tirith": 90, "place/helms-deep": 0, "place/edoras": 180, "place/isengard": 180,
  "place/grey-havens": 270, "place/dol-amroth": 200, "place/lake-town": 180, "place/moria": 270, "place/argonath": 180 };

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

export async function buildSettlements(atlas) {
  const group = new THREE.Group();
  const catalogs = await Promise.all(["free", "shadow"].map(async (k) => {
    try {
      const r = await fetch(new URL(`../assets/models/map/${k}/catalog.json`, import.meta.url));
      return r.ok ? (await r.json()).map((e) => ({ ...e, dir: k })) : [];
    } catch { return []; }
  }));
  const all = catalogs.flat();
  const byId = Object.fromEntries(all.map((e) => [e.id, e]));
  const heroFor = Object.fromEntries(all.filter((e) => e.hero_for).flatMap((e) =>
    (Array.isArray(e.hero_for) ? e.hero_for : [e.hero_for]).map((h) => [h, e.id])));

  const want = {};
  for (const pl of atlas.meta.places) {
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
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      const im = new THREE.InstancedMesh(o.geometry, o.material, list.length);
      list.forEach((pl, k) => {
        const bearing = FACING[pl.id] ?? ((pl.x * 7.3 + pl.z * 3.1) % 360);
        p.set(pl.x, atlas.heightAt(pl.x, pl.z) - 0.02, pl.z);
        q.setFromAxisAngle(up, Math.PI - THREE.MathUtils.degToRad(bearing));
        s.setScalar(hero ? HERO_SCALE : SCALE);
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
