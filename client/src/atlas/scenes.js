// Little scenes at the journeys' great moments, played at a stop while its caption shows and the company waits
// there (journeys.js, with the company only). Each is drawn from the text, in the board-game look of the figures:
//  - the Front Gate: Smaug bursts out of the Mountain, flies to Lake-town and burns it, and falls on the town and into
//    the lake to Bard's black arrow (Hobbit ch. 12, 14);
//  - Weathertop: the five Riders close in on the dell at night, Frodo puts on the Ring and is gone, Strider leaps at
//    them with a flaming brand in either hand, and they draw back; Frodo is found lying wounded (FR I-11);
//  - Mount Doom: Frodo vanishes with the Ring at the Cracks, Gollum falls with it into the fire, the Mountain
//    erupts, a vast shadow rises over the Dark Tower and blows away, and the Eagles come (RotK VI-3, VI-4);
//  - Isengard: the Ents let the Isen in, and the ring fills with water, steam rising from its pits (TT III-9).
import * as THREE from "three/webgpu";
import {
  instanceIndex, hash, fract, vec3, float, mix, smoothstep, uniform, sin, cos, color, uv, length, sqrt, step,
  attribute, max, abs, sign, select, positionGeometry,
} from "three/tsl";
import { loadModel } from "./creatures.js";
import { FLYERS, effectUniforms } from "./effects.js";
import { heroScale } from "./heroes.js";
import { M, SCALE } from "./travel.js";
import { t } from "../i18n.js";

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const ease = (a, b, x) => THREE.MathUtils.smootherstep(x, a, b);

/** Puffs worked out on the GPU from the scene's clock: each born in a ball `r0` about `origin`, going along `vel`
 * (km over its life) and spreading by `spread`, falling by `drop`, from size `s0` to `s1`. `glow`: lit from within
 * (fire, embers) and brightened for the bloom; else coloured by the day's light (smoke, steam). `amount` (0..1): how
 * many are out, set by the scene. */
function puffs({ n, r0 = 0.1, vel = [0, 1, 0], spread = 0.2, drop = 0, s0 = 0.1, s1 = 0.3, rate = 0.8, col, glow = null, opacity = 0.8, up = false }) {
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false });
  const origin = uniform(V()), dir = uniform(V(...vel)), clock = uniform(0), amount = uniform(0), k = uniform(1);
  const i = float(instanceIndex), h1 = hash(instanceIndex), h2 = hash(instanceIndex.add(7)), h3 = hash(instanceIndex.add(13)), h4 = hash(instanceIndex.add(19));
  const age = fract(clock.mul(rate).mul(h4.mul(0.5).add(0.75)).add(i.div(n)));
  const th = h2.mul(6.2832), cz = h3.mul(2).sub(1), sz = sqrt(float(1).sub(cz.mul(cz)));
  const rnd = vec3(cos(th).mul(sz), up ? abs(cz) : cz, sin(th).mul(sz));
  const pos = rnd.mul(r0).mul(sqrt(h1)).add(dir.mul(age)).add(rnd.mul(spread).mul(age)).sub(vec3(0, drop, 0).mul(age.mul(age)));
  m.positionNode = origin.add(pos.mul(k));
  const on = step(h1, amount);
  m.scaleNode = mix(float(s0), float(s1), age).mul(h3.mul(0.5).add(0.75)).mul(on).mul(k);
  const d = length(uv().sub(0.5)).mul(2);
  const soft = float(1).sub(smoothstep(0.3, 1.0, d));
  const fade = smoothstep(0.0, 0.06, age).mul(float(1).sub(smoothstep(0.5, 1.0, age)));
  m.colorNode = glow ? mix(color(glow).mul(2.4), color(col).mul(1.4), smoothstep(0.1, 0.8, age)) : color(col).mul(effectUniforms.light);
  m.opacityNode = soft.mul(fade).mul(opacity);
  const s = new THREE.Sprite(m);
  s.count = n;
  s.frustumCulled = false;
  s.renderOrder = 4;
  return { obj: s, origin: origin.value, dir: dir.value, clock, amount, k };
}

/** A flyer from its Blender model (creatures/): its wings beat about their hinge by `beat` (radians, set each frame),
 * its tail sways. Nose along +Z (a model whose tail lies ahead is turned round). */
function flyer(name, span) {
  const F = FLYERS[name];
  const mat = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: F.rough ?? 0.9, metalness: 0, side: THREE.DoubleSide, flatShading: true });
  if (F.tint) mat.color.setRGB(...F.tint);
  const beat = uniform(0), swing = uniform(0);
  const part = attribute("part", "float"), g = positionGeometry;
  const isWing = part.greaterThan(0.5).and(part.lessThan(2.5)), isTail = part.greaterThan(2.5);
  const d = max(abs(g.x).sub(F.hinge), 0), a = beat.mul(d.div(F.half).mul(0.5).add(0.75));
  const wx = sign(g.x).mul(d.mul(cos(a)).add(F.hinge)), wy = g.y.add(d.mul(sin(a)));
  const sw = sin(swing.add(g.z.mul(2.5))).mul(F.sway).mul(max(g.z.negate().sub(0.1), 0));
  mat.positionNode = vec3(select(isWing, wx, g.x.add(select(isTail, sw, float(0)))), select(isWing, wy, g.y), g.z);
  const obj = new THREE.Group();
  obj.rotation.order = "YXZ";
  const out = { obj, beat, swing, head: span * 0.5, mat };
  loadModel(name).then((geo) => {
    if (!geo) return;
    const P = geo.attributes.position, Q = geo.attributes.part;
    let zt = 0, nt = 0, zmax = -Infinity, zmin = Infinity;
    for (let k = 0; k < P.count; k++) {
      if (Q.getX(k) > 2.5) { zt += P.getZ(k); nt++; }
      zmax = Math.max(zmax, P.getZ(k)); zmin = Math.min(zmin, P.getZ(k));
    }
    const back = nt && zt / nt > 0;                          // (the tail ahead: the model faces -Z)
    const s = span / (2 * F.half);
    const mesh = new THREE.Mesh(geo, mat);
    mesh.scale.setScalar(s);
    if (back) mesh.rotation.y = Math.PI;
    mesh.castShadow = true;
    obj.add(mesh);
    out.head = (back ? -zmin : zmax) * s;
  });
  return out;
}

/** Point a flyer along its velocity (vx, vy, vz), banked by `roll`. */
function aim(f, vx, vy, vz, roll = 0) {
  const h = Math.hypot(vx, vz);
  if (h > 1e-6) f.obj.rotation.y = Math.atan2(vx, vz);
  f.obj.rotation.x = -Math.atan2(vy, Math.max(h, 1e-6));
  f.obj.rotation.z = roll;
}

// ------------------------------------------------------------------ the scenes
// Each takes the context (atlas, byId, company, effects, the company's centre) and gives { T: its length in s,
// update(s, dt, grow) -> the view { focus, dist, elev, shake, words }, end() }, or null where it cannot be played.

/** Hobbit ch. 12, 14: out of the Front Gate, south down the valley to Lake-town, round it breathing fire, Bard's
 * black arrow, and the dragon falling on the town and into the lake in steam. */
function smaug(c) {
  const fg = c.byId["place/front-gate"], lt = c.byId["place/lake-town"];
  if (!fg || !lt) return null;
  const H = c.atlas.heightAt;
  const town = V(lt.x, H(lt.x, lt.z) + 0.15, lt.z);
  const gate = V(fg.x, H(fg.x, fg.z) + 0.5, fg.z);
  const dir = V(town.x - gate.x, 0, town.z - gate.z).normalize(), side = V(-dir.z, 0, dir.x);
  const R = 4.2, high = town.y + 3.2;
  const a0 = Math.atan2(-dir.z, -dir.x);                    // (into the circle from the north, as he comes)
  const circ = (a) => V(town.x + Math.cos(a) * R, high, town.z + Math.sin(a) * R);
  const path = new THREE.CatmullRomCurve3([gate.clone().addScaledVector(dir, -0.6), gate.clone().addScaledVector(dir, 3).setY(gate.y + 1.4),
    gate.clone().addScaledVector(dir, 16).setY(gate.y + 5), town.clone().addScaledVector(dir, -14).setY(high + 2.5),
    circ(a0 - 0.5), circ(a0)]);
  const T_OUT = 1.6, T_FLY = 9.4, T_RING = 18, T_ARROW = 18.6, T_FALL = 21.4, T_END = 28;
  const spin = 1.25 * Math.PI * 2 / (T_RING - T_FLY);       // (round the town once and a quarter)
  const sm = flyer("smaug", 5.2);
  const jet = puffs({ n: 60, r0: 0.12, vel: [0, 0, 0], spread: 0.5, s0: 0.25, s1: 0.9, rate: 1.6, col: 0x5a2a1a, glow: 0xffb040, opacity: 0.9 });
  const fire = puffs({ n: 80, r0: 1.4, vel: [0, 1.6, 0], spread: 0.3, s0: 0.35, s1: 0.8, rate: 0.9, col: 0x3a2a24, glow: 0xff8a2a, opacity: 0.85, up: true });
  const smoke = puffs({ n: 50, r0: 1.2, vel: [0.8, 5, 0.3], spread: 1.2, s0: 0.6, s1: 2.6, rate: 0.18, col: 0x2e2a28, opacity: 0.6, up: true });
  const steam = puffs({ n: 70, r0: 0.6, vel: [0, 5.5, 0], spread: 2.2, s0: 0.6, s1: 3.2, rate: 0.3, col: 0xeef0f2, opacity: 0.75, up: true });
  const burst = puffs({ n: 40, r0: 0.4, vel: [0, 1.2, 0], spread: 1.0, s0: 0.4, s1: 1.4, rate: 0.7, col: 0x6b6460, glow: 0xff9a3a, opacity: 0.8, up: true });
  for (const p of [fire, smoke, steam]) p.origin.copy(town);
  burst.origin.copy(gate).addScaledVector(dir, 0.3);
  const arrow = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.9, 4).rotateX(Math.PI / 2), new THREE.MeshBasicNodeMaterial({ color: 0x0c0a0a }));
  arrow.visible = false;
  c.group.add(sm.obj, jet.obj, fire.obj, smoke.obj, steam.obj, burst.obj, arrow);
  c.hide("smaug");                                           // (gone from about the Mountain for the rest of the journey)
  const P = V(), Pn = V(), head = V(), hit = V();
  let fallFrom = null;
  return {
    T: T_END,
    update(s) {
      for (const p of [jet, fire, smoke, steam, burst]) p.clock.value = s;
      burst.amount.value = s < T_OUT + 1.2 ? ease(0, 0.6, s) : 1 - ease(T_OUT + 1.2, T_OUT + 3, s);
      sm.swing.value = s * 1.3;
      let view;
      if (s < T_FLY) {                                     // out of the Gate and away south
        const u = ease(T_OUT * 0.4, T_FLY, s);
        const f = THREE.MathUtils.clamp(u * 0.15 + Math.pow(u, 1.35) * 0.85, 0, 1);
        path.getPointAt(f, P); path.getPointAt(Math.min(1, f + 0.01), Pn);
        sm.obj.visible = s > T_OUT * 0.4;
        sm.beat.value = Math.sin(s * 3.4) * 0.5;
        const v = Pn.clone().sub(P);
        aim(sm, v.x, v.y, v.z, 0);
        view = s < T_OUT ? { focus: gate.clone().setY(gate.y + 1), dist: 11, elev: 18, shake: 0.05 * ease(0.2, 0.8, s) }
          : { focus: P.clone(), dist: 14, elev: 20, follow: true };
      } else if (s < T_ARROW) {                            // round the town, breathing fire on it
        const a = a0 + (s - T_FLY) * spin;
        P.copy(circ(a)).setY(high + Math.sin(s * 0.9) * 0.4);
        aim(sm, -Math.sin(a), 0, Math.cos(a), -0.45);
        sm.beat.value = Math.sin(s * 2.8) * 0.4;
        view = { focus: town.clone().lerp(P, 0.35).setY(town.y + 1.2), dist: 17, elev: 22 };
      } else if (s < T_FALL) {                             // struck: he falls on the town
        if (!fallFrom) fallFrom = P.clone();
        const u = ease(T_ARROW + 0.5, T_FALL, s);
        P.copy(fallFrom).lerp(town, u).setY(THREE.MathUtils.lerp(fallFrom.y, town.y + 0.3, u * u));
        sm.beat.value = -0.5 + Math.sin(s * 9) * 0.3 * (1 - u);
        sm.obj.rotation.x = -0.4 - u * 1.0; sm.obj.rotation.z = -0.45 - u * 2.4;
        view = { focus: town.clone().setY(town.y + 1), dist: 15, elev: 20, shake: 0.06 * ease(T_FALL - 0.3, T_FALL, s) };
      } else {
        view = { focus: town.clone().setY(town.y + 1.4), dist: 15, elev: 20 };
      }
      sm.obj.position.copy(P);
      sm.obj.visible = s > T_OUT * 0.4 && s < T_FALL + 0.25;
      // the fire from his jaws, down on the town
      const breath = s > T_FLY + 0.8 && s < T_ARROW ? 1 - ease(T_ARROW - 0.6, T_ARROW, s) : 0;
      jet.amount.value = breath;
      head.set(0, 0, sm.head).applyEuler(sm.obj.rotation).add(P);
      jet.origin.copy(head);
      jet.dir.copy(town).sub(head).normalize().multiplyScalar(2.6);
      // the town burning, then the steam where he fell, the fire going out
      fire.amount.value = ease(T_FLY + 2, T_FLY + 6, s) * (1 - ease(T_FALL, T_FALL + 3, s) * 0.85);
      smoke.amount.value = ease(T_FLY + 3, T_FLY + 8, s);
      steam.amount.value = s > T_FALL ? ease(T_FALL, T_FALL + 0.6, s) * (1 - ease(T_END - 2.5, T_END, s) * 0.6) : 0;
      // Bard's black arrow, from the town up to the hollow of his breast
      arrow.visible = s > T_ARROW - 0.6 && s < T_ARROW + 0.05;
      if (arrow.visible) {
        hit.copy(P);
        const u = ease(T_ARROW - 0.6, T_ARROW, s), from = town.clone().setY(town.y + 0.2);
        arrow.position.copy(from).lerp(hit, u);
        arrow.lookAt(hit);
      }
      view.words = s < T_ARROW - 1 ? t("Smaug bursts out of the Mountain to burn Lake-town") : t("Bard's black arrow strikes the dragon, and he falls on the town");
      return view;
    },
    end() {},
  };
}

/** FR I-11: the camp-fire in the dell; five tall black figures coming up out of the dark toward it; Frodo puts on the
 * Ring and is gone; Strider leaps out with a flaming brand of wood in either hand, and the Riders draw back; Frodo lies
 * wounded on the ground. */
function weathertop(c) {
  const C = c.centre, frodo = c.company.member("Frodo"), strider = c.company.member("Aragorn");
  if (!frodo) return null;
  const b = c.bearing(C, 1.8, 22);                          // (the side the view will be from)
  const away = Math.atan2(-Math.cos(b), -Math.sin(b));      // (they come from beyond the company, toward the view)
  const W = Array.from({ length: 5 }, (_, k) => {
    const f = c.company.figure(M("wraith", 0x0e0e10, 0x0e0e10));
    c.group.add(f);
    return { f, a: away + (k - 2) * 0.42 + (k % 2 ? 0.08 : -0.05), lag: [0.3, 0, 0.5, 0.15, 0.6][k] };
  });
  const camp = puffs({ n: 22, r0: 0.02, vel: [0, 0.1, 0], spread: 0.03, s0: 0.04, s1: 0.012, rate: 1.4, col: 0x3a2418, glow: 0xffa040, opacity: 0.95 });
  const brands = [0, 1].map(() => puffs({ n: 14, r0: 0.006, vel: [0, 0.06, 0], spread: 0.015, s0: 0.022, s1: 0.008, rate: 1.8, col: 0x6a3a1a, glow: 0xffc050, opacity: 1 }));
  const motes = puffs({ n: 26, r0: 0.03, vel: [0, 0.12, 0], spread: 0.1, s0: 0.03, s1: 0.008, rate: 1.2, col: 0xd9b84a, glow: 0xffe9a0, opacity: 1 });
  c.group.add(camp.obj, motes.obj, ...brands.map((b) => b.obj));
  const T_RING = 5.2, T_BRAND = 6.6, T_BACK = 8, T_FOUND = 10.2;
  const at = V();
  return {
    T: 13,
    update(s, dt, g) {
      for (const p of [camp, motes, ...brands]) { p.clock.value = s; p.k.value = g; }
      const gy = c.ground(C.x, C.z);
      camp.origin.set(C.x, gy, C.z);
      camp.amount.value = 1;
      W.forEach((w, k) => {
        // closing in on the dell, slow; then drawing back from the fire and fading into the dark
        const inn = ease(0.6 + w.lag, 6 + w.lag * 0.5, s), out = ease(T_BACK + w.lag * 0.4, T_BACK + 2.6, s);
        const r = (1.15 - 0.82 * inn + 1.0 * out) * g;
        at.set(C.x + Math.cos(w.a) * r, 0, C.z + Math.sin(w.a) * r);
        at.y = c.ground(at.x, at.z) + Math.abs(Math.sin(s * 3 + k)) * 0.004 * g * (inn < 1 ? 1 : 0);
        w.f.position.copy(at);
        w.f.rotation.set(0, Math.atan2(C.x - at.x, C.z - at.z), 0);
        w.f.scale.setScalar(SCALE * g * (1 - out * 0.7));
        w.f.visible = s > 0.5 + w.lag && out < 0.98;
      });
      // the Ring: Frodo gone in a glint of gold; found again, wounded, lying on the ground
      const gone = s > T_RING && s < T_FOUND;
      motes.amount.value = (s > T_RING - 0.2 && s < T_RING + 0.7) || (s > T_FOUND - 0.2 && s < T_FOUND + 0.7) ? 1 : 0;
      motes.origin.copy(frodo.position).setY(frodo.position.y + 0.04 * g);
      frodo.visible = !gone;
      if (s >= T_FOUND) { frodo.rotation.x = -Math.PI / 2; frodo.position.y += 0.012 * g; }
      // Strider's brands, one in either hand; he steps out toward them
      const lit = s > T_BRAND ? 1 : 0;
      if (strider) {
        const step_ = ease(T_BRAND, T_BRAND + 1, s) * (1 - ease(T_BACK + 2, T_BACK + 3.5, s));
        strider.position.x += Math.cos(away) * 0.2 * g * step_;
        strider.position.z += Math.sin(away) * 0.2 * g * step_;
        strider.position.y = c.ground(strider.position.x, strider.position.z);
        strider.rotation.y = Math.atan2(Math.cos(away), Math.sin(away));
        brands.forEach((b, k) => {
          b.amount.value = lit;
          const sx = (k ? 0.22 : -0.22), lift = 0.58 + 0.08 * Math.sin(s * 5 + k * 2);
          at.set(sx, lift, 0.12).applyEuler(strider.rotation).multiplyScalar(SCALE * g).add(strider.position);
          b.origin.copy(at);
        });
      }
      const words = s < T_RING ? t("The Black Riders close in on the dell") : s < T_BRAND ? t("Frodo puts on the Ring, and is gone")
        : s < T_FOUND ? t("Strider leaps at them with a burning brand in either hand") : t("The Riders are gone; Frodo lies wounded");
      return { focus: C.clone().setY(C.y + 0.08 * g), dist: 1.8, elev: 22, words };
    },
    end() {
      frodo.visible = true; frodo.rotation.x = 0;
    },
  };
}

/** RotK VI-3, VI-4: Frodo vanishes with the Ring at the Cracks; it falls with Gollum into the fire; the Mountain wakes
 * in fire, a vast shape of shadow rises over the Dark Tower and is blown away, and the Eagles come. */
function mountDoom(c) {
  const md = c.byId["place/mount-doom"], bd = c.byId["place/barad-dur"];
  const frodo = c.company.member("Frodo");
  if (!md) return null;
  const H = c.atlas.heightAt, C = c.centre;
  const top = V(md.x, H(md.x, md.z) + 11.2, md.z);         // (the crater: 1,220 m at 0.009 km/m up, settlements.js)
  const lava = puffs({ n: 90, r0: 0.5, vel: [0, 6, 0], spread: 5, drop: 9, s0: 0.35, s1: 0.2, rate: 0.55, col: 0x3a1a10, glow: 0xff6a1a, opacity: 1, up: true });
  const blaze = puffs({ n: 50, r0: 0.6, vel: [0, 3.5, 0], spread: 1, s0: 1.2, s1: 2.4, rate: 0.7, col: 0x4a2a20, glow: 0xff7a2a, opacity: 0.9, up: true });
  const reek = puffs({ n: 60, r0: 1, vel: [-3, 16, 1], spread: 5, s0: 2, s1: 7, rate: 0.12, col: 0x1e1a18, opacity: 0.7, up: true });
  const shadow = puffs({ n: 50, r0: 2, vel: [-6, 22, -2], spread: 9, s0: 4, s1: 11, rate: 0.1, col: 0x0e0c0c, opacity: 0.75, up: true });
  const motes = puffs({ n: 26, r0: 0.03, vel: [0, 0.12, 0], spread: 0.1, s0: 0.03, s1: 0.008, rate: 1.2, col: 0xd9b84a, glow: 0xffe9a0, opacity: 1 });
  for (const p of [lava, blaze, reek]) p.origin.copy(top);
  if (bd) shadow.origin.set(bd.x, H(bd.x, bd.z) + 6, bd.z);
  c.group.add(lava.obj, blaze.obj, reek.obj, shadow.obj, motes.obj);
  // the Eagles from the north-west (Gwaihir, Landroval, Meneldor), round over the hobbits
  const eagles = [0, 1, 2].map(() => flyer("eagle", 2.4));
  c.group.add(...eagles.map((e) => e.obj));
  const from = V(C.x - 36, C.y + 12, C.z - 26);
  const T_GONE = 1.2, T_BACK = 4, T_FIRE = 4.6, T_SHADOW = 7.5, T_EAGLES = 10, T_ROUND = 15;
  const P = V();
  return {
    T: 21,
    update(s, dt, g) {
      for (const p of [lava, blaze, reek, shadow, motes]) p.clock.value = s - T_FIRE;
      motes.k.value = g;
      if (frodo) {
        frodo.visible = !(s > T_GONE && s < T_BACK);
        motes.amount.value = (s > T_GONE - 0.2 && s < T_GONE + 0.7) || (s > T_BACK - 0.2 && s < T_BACK + 0.7) ? 1 : 0;
        motes.origin.copy(frodo.position).setY(frodo.position.y + 0.04 * g);
      }
      const fire = ease(T_FIRE, T_FIRE + 1.5, s);
      lava.amount.value = fire * (1 - 0.5 * ease(T_ROUND, 21, s));
      blaze.amount.value = fire;
      reek.amount.value = fire;
      shadow.amount.value = ease(T_SHADOW, T_SHADOW + 1.5, s) * (1 - ease(T_SHADOW + 5, T_SHADOW + 8, s));
      eagles.forEach((e, k) => {
        e.swing.value = s;
        const u = ease(T_EAGLES + k * 0.4, T_ROUND + k * 0.4, s);
        const a = (s - T_ROUND) * 0.5 + k * 2.1, r = 1.6 + 0.3 * k;
        const ring = V(C.x + Math.cos(a) * r, C.y + 1.6 + 0.3 * k, C.z + Math.sin(a) * r);
        if (s < T_ROUND + k * 0.4) {
          const ringIn = V(C.x + Math.cos(k * 2.1) * r, C.y + 1.6 + 0.3 * k, C.z + Math.sin(k * 2.1) * r);
          P.copy(from).add(V(k * 3, k * 1.5, -k * 2)).lerp(ringIn, u);
          aim(e, ringIn.x - P.x, (ringIn.y - P.y) * 0.3, ringIn.z - P.z, 0);
        } else {
          P.copy(ring);
          aim(e, -Math.sin(a), 0, Math.cos(a), -0.35);
        }
        e.obj.position.copy(P);
        e.obj.visible = s > T_EAGLES + k * 0.4;
        e.beat.value = Math.sin(s * 2.4 + k) * 0.45;
      });
      let view;
      if (s < T_FIRE) view = { focus: C.clone().setY(C.y + 0.1 * g), dist: 3.2, elev: 22 };
      else if (s < T_EAGLES + 1.5) view = { focus: C.clone().lerp(top, 0.6).setY((C.y + top.y) / 2 + 2.5), dist: 46, elev: 12,
        shake: 0.12 * ease(T_FIRE, T_FIRE + 0.6, s) * (1 - ease(T_FIRE + 2, T_EAGLES, s) * 0.7) };
      else view = { focus: C.clone().setY(C.y + 1.2), dist: 9, elev: 20 };
      view.words = s < T_BACK ? t("At the Cracks of Doom Frodo puts on the Ring") : s < T_SHADOW ? t("Gollum falls with the Ring into the fire, and the Mountain wakes")
        : s < T_EAGLES ? t("The Dark Tower falls, and its shadow is blown away") : t("The Eagles come for Frodo and Sam");
      return view;
    },
    end() { if (frodo) frodo.visible = true; },
  };
}

/** TT III-9: the Ents breaking the dam, the Isen pouring into the ring, the pits and shafts steaming as they fill;
 * the Ents standing about the ring. `already`: come after, when the water stands in it (TT III-8). */
function isengard(c, already = false) {
  const pl = c.byId["place/isengard"];
  if (!pl) return null;
  const H = c.atlas.heightAt, base = H(pl.x, pl.z);
  const R = 760 * heroScale(pl.id) * 0.985;                // (the ring wall's inner face, tools/blender make_map_shadow.py)
  const water = new THREE.Mesh(new THREE.CircleGeometry(R, 72).rotateX(-Math.PI / 2),
    new THREE.MeshStandardNodeMaterial({ color: 0x4e6e7c, roughness: 0.2, metalness: 0.05, transparent: true, opacity: 0.88, flatShading: true }));
  water.position.set(pl.x, base - 0.05, pl.z);
  const steam = puffs({ n: 80, r0: R * 0.8, vel: [0.4, 3.2, 0.2], spread: 1.0, s0: 0.5, s1: 2.2, rate: 0.22, col: 0xeef0f2, opacity: 0.55, up: true });
  steam.origin.set(pl.x, base, pl.z);
  c.group.add(water, steam.obj);
  const ents = Array.from({ length: 9 }, (_, k) => {
    const f = c.company.figure(M("ent", [0x5a4630, 0x4e3e2a, 0x5e4a34][k % 3], [0x4a7a3a, 0x3f6a32, 0x5a8a42, 0x6a7a3a][k % 4]));
    c.group.add(f);
    return { f, a: (k / 9) * Math.PI * 2 + 0.2 + (k % 2) * 0.12 };
  });
  const rise = already ? [0.2, 0.32] : [-0.05, 0.36];
  return {
    T: already ? 9 : 15,
    update(s, dt, g) {
      steam.clock.value = s;
      const u = ease(1, already ? 4 : 11, s);
      water.position.y = base + THREE.MathUtils.lerp(rise[0], rise[1], u);
      steam.amount.value = ease(already ? 0 : 2, already ? 2 : 6, s) * (already ? 0.5 : 1);
      steam.origin.y = water.position.y;
      ents.forEach((e, k) => {
        const r = R + 1.6 + (k % 3) * 0.5;
        const x = pl.x + Math.cos(e.a) * r, z = pl.z + Math.sin(e.a) * r;
        e.f.position.set(x, c.ground(x, z), z);
        e.f.rotation.set(0, Math.atan2(pl.x - x, pl.z - z), Math.sin(s * 0.7 + k) * 0.05);
        e.f.scale.setScalar(SCALE * g * 1.1);
      });
      return { focus: V(pl.x, base + 0.8, pl.z), dist: 30, elev: 34,
        words: already ? t("The waters of the Isen stand in the ring of Isengard") : t("The Ents break the dam, and the Isen pours into Isengard") };
    },
    end() {},
  };
}

/** The Ring on a finger: its bearer gone in a glint of gold, a while unseen, and back. Bilbo in the Elvenking's halls
 * (Hobbit ch. 9), Frodo fleeing Boromir on Amon Hen (FR II-10). */
function ring(who, gone, back) {
  return (c) => {
    const f = c.company.member(who);
    if (!f) return null;
    const motes = puffs({ n: 26, r0: 0.03, vel: [0, 0.12, 0], spread: 0.1, s0: 0.03, s1: 0.008, rate: 1.2, col: 0xd9b84a, glow: 0xffe9a0, opacity: 1 });
    c.group.add(motes.obj);
    const T_ON = 1.2, T_OFF = 8.5;
    return {
      T: 10,
      update(s, dt, g) {
        motes.clock.value = s; motes.k.value = g;
        motes.amount.value = (s > T_ON - 0.2 && s < T_ON + 0.7) || (s > T_OFF - 0.2 && s < T_OFF + 0.7) ? 1 : 0;
        motes.origin.copy(f.position).setY(f.position.y + 0.04 * g);
        f.visible = !(s > T_ON && s < T_OFF);
        return { focus: c.centre.clone().setY(c.centre.y + 0.08 * g), dist: 1.8, elev: 22, words: s < T_OFF ? gone : back };
      },
      end() { f.visible = true; },
    };
  };
}

const SCENES = {
  "journey/there-and-back-again|place/elvenking-halls": ring("Bilbo", t("Bilbo slips on his ring and is gone, unseen by the Wood-elves"),
    t("Bilbo has the keys: the dwarves are out, into the barrels")),
  "journey/road-to-mount-doom|place/amon-hen": ring("Frodo", t("Frodo puts on the Ring and flees from Boromir"),
    t("Frodo takes the Ring off, and goes on alone with Sam")),
  "journey/there-and-back-again|place/front-gate": smaug,
  "journey/the-ring-goes-south|place/weathertop": weathertop,
  "journey/road-to-mount-doom|place/mount-doom": mountDoom,
  "journey/merry-and-pippin|place/isengard": (c) => isengard(c, false),
  "journey/war-and-the-ring|place/isengard": (c) => isengard(c, true),
};

export function buildScenes(atlas, { byId, company, effects, rig, ground, bearing }) {
  const group = new THREE.Group();
  let cur = null, t0 = 0;
  const hidden = new Set();
  const hide = (model) => { hidden.add(model); effects?.hide(model, true); };
  const words = document.createElement("div");
  words.className = "scene-words parchment";
  words.hidden = true;
  document.body.append(words);
  /** End the scene playing (`all`: the journey's end too, what the scenes hid shown again). */
  function stop(all = false) {
    if (all) { for (const m of hidden) effects?.hide(m, false); hidden.clear(); }
    if (!cur) return;
    cur.scene.end();
    for (const o of [...group.children]) group.remove(o);
    cur = null;
    words.hidden = true;
  }
  return {
    group,
    has: (journey, place) => !!SCENES[`${journey}|${place}`],
    /** Play the scene at this stop, if it has one: the company standing there gathered about `centre`. */
    start(journey, place, centre) {
      stop();
      const make = SCENES[`${journey}|${place}`];
      if (!make) return false;
      const scene = make({ atlas, byId, company, effects, rig, ground, bearing, hide, group, centre: centre.clone() });
      if (!scene) return false;
      cur = { scene, key: `${journey}|${place}` };
      t0 = performance.now();
      return true;
    },
    /** Each frame, after the company is placed: the scene's actors, and the view it asks for (or null). */
    update(now, dt, grow) {
      if (!cur) return null;
      const s = (now - t0) / 1000;
      const view = cur.scene.update(Math.min(s, cur.scene.T), dt, grow);
      const show = view?.words && s < cur.scene.T + 2.5;
      words.hidden = !show;
      if (show && words.textContent !== view.words) words.textContent = view.words;
      if (s > cur.scene.T + 2.5) return null;                 // (played: its last state held while the company waits)
      return view;
    },
    /** Still playing (the journey waits for it before going on). */
    busy: () => !!cur && (performance.now() - t0) / 1000 < cur.scene.T + 2.5,   // (a moment to see how it ended)
    stop,
  };
}
