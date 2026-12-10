// Great walls the text describes across open country, drawn on the land: the Rammas Echor, the out-wall
// of the Pelennor (RotK V-1). A stone wall following the ground, towers along it, forts at its gates.
import * as THREE from "three/webgpu";
import { onSheet, yearsOf } from "./heroes.js";

const WALLS = [
  {
    id: "rammas-echor", near: "place/minas-tirith", when: (ys) => ys >= 7040,
    // RotK V-1: ten leagues about, from the mountains' feet round the Pelennor to the river; at its furthest
    // four leagues from the Great Gate, where the Causeway Forts guard the road to Osgiliath; a gate on the road
    // from Anórien in the north; down to the river by the Harlond, and across the South Road beyond it.
    runs: [
      [[397.6, 446.6], [401.1, 444.6], [405, 442.9], [409.5, 442.2], [415.4, 442.4], [418.8, 444.6], [423.4, 447.6],
        [427.4, 450.6], [429.8, 453.6], [429.4, 457.9], [426.8, 461.8], [424.4, 464.9]],
      [[415.0, 468.6], [411.4, 469.8], [407.6, 469.6], [403.6, 468.2]],
    ],
    // (Forannest, the north gate, and the Causeway Forts are the data's own places; their forts are drawn there)
    gates: [[409.6, 469.8, 1]],                                           // x, z, size
  },
];

const H = 0.2, W = 0.11;                  // the wall's height and thickness, scene units (km)

export function buildWalls(atlas, ys) {
  const group = new THREE.Group();
  const byId = Object.fromEntries(atlas.meta.places.map((p) => [p.id, p]));
  const mat = new THREE.MeshStandardNodeMaterial({ color: 0xcbc3b0, roughness: 0.92 });
  const towerMat = new THREE.MeshStandardNodeMaterial({ color: 0xc2baa6, roughness: 0.9 });
  const towers = [], whens = [];
  const T = onSheet(atlas.meta);                          // (the runs were drawn on the Third Age's sheet)
  for (const wall0 of WALLS) {
    const wall = { ...wall0, runs: wall0.runs.map((run) => run.map(T)),
      gates: wall0.gates.map(([x, z, k]) => [...T([x, z]), k]) };
    const near = byId[wall.near];
    if (!near || !wall.when(near.when ? yearsOf(near.when) : ys)) continue;     // (all the Ages: the place's own date)
    const pos = [], idx = [];
    for (const run of wall.runs) {
      // resample every ~0.2 km so the wall follows the ground
      const pts = [];
      for (let i = 0; i + 1 < run.length; i++) {
        const [ax, az] = run[i], [bx, bz] = run[i + 1], L = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.ceil(L / 0.2));
        for (let k = 0; k < n; k++) pts.push([ax + (bx - ax) * k / n, az + (bz - az) * k / n]);
      }
      pts.push(run[run.length - 1]);
      let along = 0, nextTower = 0;
      const base = pos.length / 3;
      pts.forEach(([x, z], i) => {
        const [px, pz] = pts[Math.max(i - 1, 0)], [nx, nz] = pts[Math.min(i + 1, pts.length - 1)];
        let tx = nx - px, tz = nz - pz;
        const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
        const ox = -tz * W / 2, oz = tx * W / 2;
        const y = Math.min(atlas.heightAt(x + ox, z + oz), atlas.heightAt(x - ox, z - oz), atlas.heightAt(x, z));
        // four corners: left-bottom, left-top, right-top, right-bottom
        pos.push(x + ox, y - 0.15, z + oz, x + ox, y + H, z + oz, x - ox, y + H, z - oz, x - ox, y - 0.15, z - oz);
        if (i > 0) {
          const a = base + (i - 1) * 4, b = base + i * 4;
          idx.push(a, b, a + 1, a + 1, b, b + 1);             // left face
          idx.push(a + 1, b + 1, a + 2, a + 2, b + 1, b + 2);     // top
          idx.push(a + 2, b + 2, a + 3, a + 3, b + 2, b + 3);     // right face
          along += Math.hypot(x - pts[i - 1][0], z - pts[i - 1][1]);
        }
        if (along >= nextTower) { towers.push([x, y, z, 1, Math.atan2(tx, tz)]); nextTower = along + 2.6; }
      });
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    const mesh = new THREE.Mesh(geo, mat);
    mesh.material.side = THREE.DoubleSide;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.userData.when = wall.when;
    whens.push(wall.when);
    group.add(mesh);
    for (const [x, z, k] of wall.gates) towers.push([x, atlas.heightAt(x, z), z, k === 2 ? 2.2 : 1.6, 0]);
  }
  if (towers.length) {
    // square towers with a battlemented crown; the gates' forts larger
    const tower = new THREE.BoxGeometry(0.16, 0.34, 0.16).translate(0, 0.1, 0);
    const im = new THREE.InstancedMesh(tower, towerMat, towers.length);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    towers.forEach(([x, y, z, k, yaw], i) => {
      q.setFromAxisAngle(up, yaw);
      m4.compose(new THREE.Vector3(x, y, z), q, new THREE.Vector3(k, k, k));
      im.setMatrixAt(i, m4);
    });
    im.castShadow = im.receiveShadow = true;
    im.userData.when = (y) => whens.some((w) => w(y));         // (the towers of every wall drawn, in one mesh)
    group.add(im);
  }
  /** The walls standing at a date (years since the First Age began; the political map's moments, period.js), or as
   * the sheet's own date has them (null). */
  function date(y) { for (const m of group.children) m.visible = y === null || !m.userData.when || m.userData.when(y); }
  return { group, date };
}
