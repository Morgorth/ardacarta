// Development aid: every species of the tree kit in a row (near and far pieces), lit like the
// Atlas, to tune the miniatures. Open /dev/trees.html (?far shows the light pieces too, ?only=ent).
import * as THREE from "three/webgpu";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { buildTreeKit, SPECIES_IDS, familyOf } from "./tree-kit.js";

const params = new URLSearchParams(location.search);
const renderer = new THREE.WebGPURenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.82;
renderer.shadowMap.enabled = true;
document.body.append(renderer.domElement);
await renderer.init();
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xbfcbd6);
const SUN = new THREE.Vector3(-0.42, 0.62, -0.66).normalize();
const sun = new THREE.DirectionalLight(0xffeed8, 3.6);
sun.position.copy(SUN).multiplyScalar(300);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
Object.assign(sun.shadow.camera, { left: -260, right: 260, top: 120, bottom: -120, far: 900 });
scene.add(sun, new THREE.HemisphereLight(0xc8daf0, 0x6b5e45, 0.9));
const ground = new THREE.Mesh(new THREE.PlaneGeometry(1200, 400).rotateX(-Math.PI / 2), new THREE.MeshStandardNodeMaterial({ color: 0x6f8f45, roughness: 1 }));
ground.receiveShadow = true;
scene.add(ground);

const kit = buildTreeKit();
const mat = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 0.88, flatShading: true });
const only = params.get("only");
const ids = SPECIES_IDS.filter((id) => !only || id.startsWith(only));
const step = 26;
ids.forEach((id, i) => {
  const m = new THREE.Mesh(kit.near[id], mat);
  m.position.set((i - (ids.length - 1) / 2) * step, 0, 0);
  m.castShadow = m.receiveShadow = true;
  scene.add(m);
  if (params.has("far")) {
    const f = new THREE.Mesh(kit.far[familyOf(id)], mat);
    f.position.set(m.position.x, 0, 40);
    f.castShadow = true;
    scene.add(f);
  }
});
if (params.has("hills")) {
  const { hillPieces } = await import("./hills.js");
  const hp = hillPieces();
  Object.values(hp).forEach((geo, i) => {
    const m = new THREE.Mesh(geo, mat);
    m.scale.setScalar(30);
    m.position.set((i - 2) * 70, 0, -80);
    m.castShadow = m.receiveShadow = true;
    scene.add(m);
  });
}
document.getElementById("l").textContent = ids.join("  ·  ");
const camera = new THREE.PerspectiveCamera(34, innerWidth / innerHeight, 0.5, 4000);
const cam = params.get("cam")?.split(",").map(Number) || [0, 70, 190, 0, 12, 0];
camera.position.set(cam[0], cam[1], cam[2]);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(cam[3], cam[4], cam[5]);
controls.update();
window.dev = { scene, camera, controls, kit };
renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
