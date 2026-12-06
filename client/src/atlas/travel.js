// Travelling with the company: a journey's way along the map's own roads and rivers (or through the air with the
// Eagles), a little band of miniature figures going along it, and a camera that follows them low across the land.
import * as THREE from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { roadUniforms } from "./roads.js";
import { meshHeight } from "./rivers.js";
import { t } from "../i18n.js";

// ------------------------------------------------------------------ how each leg is travelled, and by whom
// Keyed by journey, then by the stop a leg arrives at. `by`: walk (default), ride, boat, barrels, eagles, and over the
// sea `isle` (the island Ulmo drew across it) and `sail` (the Teleri's swan-ships). A journey whose stops are points on
// the road and not named places (the Great Journey) gives `by` and `who` on the stops themselves. `via`: places
// the leg passes through on the way, where the text names them. `dark`: the leg goes under the earth from its start
// to the place `to` (followed alone, the view darkens there, with `words` to say where you are).
// `by: "wild"`: on foot across country, keeping off the roads (Frodo and Sam through Ithilien's woods, TT IV-7).
// `who`: the company for that leg and those after it (until another `who`). Each from the text cited.
const LEGS = {
  "journey/there-and-back-again": { who: "thorin", legs: {
    "relief/eagles-eyrie": { by: "eagles" },                    // Hobbit ch. 6: carried up to the eyrie
    "place/carrock": { by: "eagles" },                          // ch. 7: set down on the Carrock
    "place/beorns-hall": { by: "walk" },                        // ch. 7: on foot to Beorn's house
    "place/mirkwood": { by: "ride" },                           // ch. 7, 8: on Beorn's ponies to the forest gate
    "place/lake-town": { by: "barrels" },                       // ch. 9, 10: in barrels down the Forest River
    "place/back-door": { by: "boat" },                          // ch. 11: rowed up the Long Lake, then on foot to the Mountain
    "place/front-gate": { by: "walk" },
    // ch. 18, 19: riding home with Gandalf, by Beorn's house (where they stay till spring) and Rivendell, then the road
    // west (not straight across Mirkwood and the mountains)
    "place/hobbiton": { by: "ride", via: ["place/beorns-hall", "place/rivendell"] },
  } },
  "journey/the-ring-goes-south": { who: "hobbits", legs: {
    "place/rivendell": { who: "hobbits-strider" },              // FR I-10: Strider guides them from Bree
    "place/west-gate": { who: "fellowship" },                   // FR II-3: the nine walkers
    // FR II-4, II-5: through the Mines of Moria from the West-gate to the East-gate, in the dark under the mountains
    // (Gandalf falls on the Bridge), then down the Dimrill Dale to Lórien
    "place/caras-galadhon": { who: "fellowship-eight", via: ["place/east-gate"], dark: { to: "place/east-gate", words: t("Under the mountains, in the dark of Moria") } },
    "place/argonath": { by: "boat" },                           // FR II-9: in three elven boats down the Great River
    "place/rauros": { by: "boat" },                             // FR II-9, II-10
  } },
  "journey/war-and-the-ring": { who: "hunters", legs: {
    "place/edoras": { who: "hunters-gandalf", by: "ride" },     // TT III-5, III-6: riding with Gandalf to Edoras
    "place/helms-deep": { who: "rohirrim", by: "ride" },        // TT III-7: the king's riders
    "place/isengard": { who: "rohirrim", by: "ride" },          // TT III-8
    "place/minas-tirith": { who: "rohirrim", by: "ride" },      // RotK V-5: the ride of the Rohirrim
    "place/morannon": { who: "captains", by: "ride" },          // RotK V-10: the Captains of the West ride to the Black Gate
  } },
  // Frodo and Sam alone from Amon Hen; Gollum with them from the Emyn Muil to Shelob's Lair, where he betrays them; Sam
  // alone after Frodo to the tower; the two of them across Mordor; the Eagles bear them out of the fire
  "journey/road-to-mount-doom": { who: "frodo-sam-two", legs: {
    "place/dead-marshes": { who: "frodo-sam" },                 // TT IV-1, IV-2: Gollum leads them
    // TT IV-4 to IV-7: through Ithilien's woods and thickets beside the road, never on it, to the Cross-roads
    "place/henneth-annun": { by: "wild" }, "place/cross-roads": { by: "wild" },
    "place/cirith-ungol": { who: "sam" },                       // TT IV-10: Sam follows the orcs who carry Frodo off
    "place/isenmouthe": { who: "frodo-sam-two" },               // RotK VI-2
    "place/field-of-cormallen": { by: "eagles" },               // RotK VI-4: Gwaihir and his kin
  } },
  "journey/merry-and-pippin": { who: "merry-pippin", legs: {
    "place/isengard": { who: "ents" },                          // TT III-4: the march of the Ents
    "place/minas-tirith": { who: "gandalf-pippin", by: "ride" }, // RotK V-1: on Shadowfax
  } },
  "journey/paths-of-the-dead": { who: "grey-company", legs: {
    "place/dunharrow": { by: "ride" }, "place/erech": { by: "ride" }, "place/pelargir": { by: "ride" },   // RotK V-2
    "place/minas-tirith": { by: "boat" },                       // RotK V-6, V-9: up the Anduin in the black ships
  } },
  // Aman. Two of its journeys are tours of scenes, not one company's road (from the Trees to Taniquetil's summit and
  // over the bay to Eressëa; from Formenos to Avathar and back with the tale of the Darkening): `tour`, flown over.
  // The third is a march: the host of the Noldor going north from Tirion (Silm ch. 9), Fëanor's people before in red
  // and Fingolfin's greater host behind in blue and silver (the colours are ours).
  "journey/the-light-of-valinor": { who: "eldar", by: "ride", tour: true },
  "journey/the-darkening-of-valinor": { who: "eldar", tour: true },
  "journey/the-flight-of-the-noldor": { who: "noldor-host" },
  // The Great Journey (Silm ch. 3, 5; NoME, The March of the Quendi): three hosts, the Vanyar first and fewest, the
  // Noldor after them, the Teleri last and most. Oromë on Nahar goes before the first two as far as the shores of
  // Beleriand. How each leg is travelled is in data/journeys/great-journey.json.
  "journey/the-march-of-the-vanyar": { who: "vanyar-orome" },
  "journey/the-march-of-the-noldor": { who: "noldor-orome" },
  "journey/the-march-of-the-teleri": { who: "teleri" },
};
/** Whether a journey is a tour of scenes with no company on the road: followed from the air, or along the way alone. */
export const isTour = (journey) => !!LEGS[journey.id]?.tour;

// ------------------------------------------------------------------ the companies
// Hood and cloak colours where the text gives them: the dwarves' hoods (The Hobbit ch. 1, 2), Gandalf's grey and
// later white, the elven cloaks of Lórien (FR II-8), Boromir's, the Rohirrim's green.
const DWARF_HOODS = [[0x7ab3e0, 0x3a5a86], [0x2f5d36], [0xb32418], [0x6d4a9a], [0x6d4a9a], [0x8a8a8a], [0x7a5530], [0x7a5530],
  [0xeeeeee], [0xd9b62a], [0xd9b62a], [0x9fce86], [0x3866a8], [0x3866a8]];       // Thorin (sky blue), Dwalin, Balin, ...
const M = (kind, cloak, hood, extra = {}) => ({ kind, cloak, hood, ...extra });
const COMPANIES = {
  thorin: [M("wizard", 0x8c8c8c, 0x7d7d7d), M("hobbit", 0x5c7a3a, 0x6a4a2c), ...DWARF_HOODS.slice(0, 13).map(([h, c]) => M("dwarf", c ?? 0x7a5636, h))],
  hobbits: [M("hobbit", 0x4e6a3a, 0x6a4a2c), M("hobbit", 0x6b5a3c, 0x7a5a32), M("hobbit", 0x5a6f7a, 0x8a6a3a), M("hobbit", 0x7a4a3a, 0x6a4a2c)],
  "hobbits-strider": [M("ranger", 0x3b4a32, 0x2e3a28), M("hobbit", 0x4e6a3a, 0x6a4a2c), M("hobbit", 0x6b5a3c, 0x7a5a32),
    M("hobbit", 0x5a6f7a, 0x8a6a3a), M("hobbit", 0x7a4a3a, 0x6a4a2c)],
  fellowship: [M("wizard", 0x8c8c8c, 0x7d7d7d), M("ranger", 0x3b4a32, 0x2e3a28), M("hobbit", 0x4e6a3a, 0x6a4a2c), M("hobbit", 0x6b5a3c, 0x7a5a32),
    M("elf", 0x6e7d5e, 0xd8c070), M("dwarf", 0x6a4a30, 0x5a3a22), M("man", 0x7a2a22, 0x5a3a22), M("hobbit", 0x5a6f7a, 0x8a6a3a), M("hobbit", 0x7a4a3a, 0x6a4a2c)],
  "fellowship-eight": [M("ranger", 0x6e7d6a, 0x5e6d5a), M("hobbit", 0x6e7d6a, 0x6a4a2c), M("hobbit", 0x6e7d6a, 0x7a5a32), M("elf", 0x6e7d6a, 0xd8c070),
    M("dwarf", 0x6e7d6a, 0x5a3a22), M("man", 0x7a2a22, 0x5a3a22), M("hobbit", 0x6e7d6a, 0x8a6a3a), M("hobbit", 0x6e7d6a, 0x6a4a2c)],
  hunters: [M("ranger", 0x6e7d6a, 0x5e6d5a), M("elf", 0x6e7d6a, 0xd8c070), M("dwarf", 0x6e7d6a, 0x5a3a22)],
  "hunters-gandalf": [M("wizard", 0xf2f0ea, 0xe8e6e0), M("ranger", 0x6e7d6a, 0x5e6d5a), M("elf", 0x6e7d6a, 0xd8c070), M("dwarf", 0x6e7d6a, 0x5a3a22)],
  rohirrim: Array.from({ length: 9 }, (_, k) => M("man", k === 0 ? 0xe8d8a0 : 0x3f6a32, k === 0 ? 0xd8c070 : 0x8a6a3a)),
  "frodo-sam": [M("hobbit", 0x6e7d6a, 0x6a4a2c), M("hobbit", 0x6e7d6a, 0x7a5a32), M("gollum", 0x7f8a6a, 0x7f8a6a)],
  "frodo-sam-two": [M("hobbit", 0x6e7d6a, 0x6a4a2c), M("hobbit", 0x6e7d6a, 0x7a5a32)],
  sam: [M("hobbit", 0x6e7d6a, 0x7a5a32)],
  // the Captains of the West (RotK V-10): Gandalf, Aragorn, Legolas, Gimli, Pippin in the Tower's black and silver,
  // Éomer in the Mark's green, Imrahil in the blue and silver of Dol Amroth
  captains: [M("wizard", 0xf2f0ea, 0xe8e6e0), M("ranger", 0x2a2a2e, 0x2e3a28), M("elf", 0x6e7d6a, 0xd8c070), M("dwarf", 0x6e7d6a, 0x5a3a22),
    M("hobbit", 0x26262a, 0x6a4a2c), M("man", 0x3f6a32, 0xd8c070), M("man", 0x3a5a8a, 0xc8ccd4)],
  "merry-pippin": [M("hobbit", 0x6e7d6a, 0x8a6a3a), M("hobbit", 0x6e7d6a, 0x6a4a2c)],
  ents: [M("ent", 0x5a4630, 0x4a7a3a), M("ent", 0x4e3e2a, 0x3f6a32), M("ent", 0x5e4a34, 0x5a8a42), M("hobbit", 0x6e7d6a, 0x8a6a3a), M("hobbit", 0x6e7d6a, 0x6a4a2c)],
  "gandalf-pippin": [M("wizard", 0xf2f0ea, 0xe8e6e0), M("hobbit", 0x6e7d6a, 0x6a4a2c)],
  eldar: [M("elf", 0xf0ece0, 0xe6c860), M("elf", 0x3a5a9a, 0x2a2420), M("elf", 0xcfd8e4, 0xd8dce4)],     // a Vanya, a Noldo, a Teler
  "noldor-host": Array.from({ length: 12 }, (_, k) => M("elf", k < 4 ? 0x9a2a22 : k % 2 ? 0x3a5a9a : 0xb8c0cc, k === 0 ? 0x1a1614 : k % 5 === 4 ? 0xe6c860 : 0x2a2420)),
  // The three hosts of the Great Journey. From the text: the Vanyar golden-haired (Silm ch. 5), Elwë the tallest of
  // his people, his hair grey silver (ch. 4, 5), Oromë a mighty hunter on Nahar, white in the sun and shining silver at
  // night (Valaquenta). The cloaks' colours are ours: white and gold, the blues of the Noldor, sea-greys of the Teleri.
  vanyar: Array.from({ length: 8 }, (_, k) => M("elf", k === 0 ? 0xf6f2e6 : k % 2 ? 0xe9e2cc : 0xf0e8d2, k % 4 === 3 ? 0xd9b84a : 0xe6c860, k === 0 ? { tall: 1.12 } : {})),
  noldor: Array.from({ length: 12 }, (_, k) => M("elf", k === 0 ? 0x2e4a8a : k % 3 === 1 ? 0x52689a : k % 3 ? 0x3a5a9a : 0x7a86a4, k % 6 === 5 ? 0x4a3628 : 0x2a2420, k === 0 ? { tall: 1.12 } : {})),
  teleri: Array.from({ length: 16 }, (_, k) => M("elf", k < 2 ? 0xb9c4cf : k % 3 === 1 ? 0x8fb3b8 : k % 3 ? 0xcfd8e4 : 0xa9b7c4, k === 0 || k % 5 === 4 ? 0xd8dce4 : 0x3a322c, k === 0 ? { tall: 1.2 } : k === 1 ? { tall: 1.1 } : {})),
  "grey-company": Array.from({ length: 9 }, (_, k) => M(k === 1 ? "elf" : k === 2 ? "dwarf" : "ranger", 0x5e6458, k === 1 ? 0xd8c070 : 0x4e5448)),
};
const OROME = M("man", 0x2f5d36, 0xd9b84a, { tall: 1.5, mount: 0xf4f4f0 });
COMPANIES["vanyar-orome"] = [OROME, ...COMPANIES.vanyar];
COMPANIES["noldor-orome"] = [OROME, ...COMPANIES.noldor];

// ------------------------------------------------------------------ figures (faceted, one colour per facet)
const SKIN = 0xe2b48e;
function part(geo, col) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  g.deleteAttribute("uv");
  const c = new THREE.Color(col), n = g.attributes.position.count, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { a[i * 3] = c.r; a[i * 3 + 1] = c.g; a[i * 3 + 2] = c.b; }
  g.setAttribute("color", new THREE.BufferAttribute(a, 3));
  return g;
}
const cyl = (rt, rb, h, n, y) => new THREE.CylinderGeometry(rt, rb, h, n).translate(0, y + h / 2, 0);
const cone = (r, h, n, y) => new THREE.ConeGeometry(r, h, n).translate(0, y + h / 2, 0);
const ball = (r, y, x = 0, z = 0) => new THREE.IcosahedronGeometry(r, 0).translate(x, y, z);

/** A walker about 1 unit tall (a man), facing +Z. */
function walkerGeometry(m) {
  const P = [];
  const k = m.kind;
  if (k === "ent") {                                           // a tree-like herdsman of the trees (TT III-4): trunk, limbs, a crown
    P.push(part(cyl(0.12, 0.2, 1.5, 6, 0), m.cloak), part(cyl(0.05, 0.07, 0.7, 5, 0).rotateZ(0.9).translate(0.2, 1.0, 0), m.cloak),
      part(cyl(0.05, 0.07, 0.7, 5, 0).rotateZ(-0.9).translate(-0.2, 1.0, 0), m.cloak), part(ball(0.42, 1.75), m.hood),
      part(ball(0.28, 1.5, 0.3, 0.1), m.hood), part(ball(0.06, 1.25, 0.06, 0.15), 0x3a2a1a), part(ball(0.06, 1.25, -0.06, 0.15), 0x3a2a1a));
    return mergeGeometries(P).scale(1.3, 1.3, 1.3);
  }
  if (k === "gollum") {                                        // small, crouched, grey-green
    P.push(part(cyl(0.08, 0.14, 0.3, 6, 0), m.cloak), part(ball(0.1, 0.38, 0, 0.05), m.cloak), part(ball(0.025, 0.4, 0.04, 0.13), 0xd8e070),
      part(ball(0.025, 0.4, -0.04, 0.13), 0xd8e070));
    return mergeGeometries(P);
  }
  P.push(part(cyl(0.15, 0.27, 0.62, 6, 0), m.cloak));                          // cloak, wider at the hem
  P.push(part(ball(0.12, 0.74), SKIN));                                        // head
  if (k === "wizard") {
    P.push(part(cyl(0.3, 0.3, 0.025, 8, 0.82), m.hood), part(cone(0.15, 0.55, 6, 0.83), m.hood));   // broad brim, pointed hat
    P.push(part(cone(0.08, 0.28, 5, 0.5).rotateX(Math.PI).translate(0, 1.28, 0.1), 0xdedad0));        // beard
    P.push(part(cyl(0.018, 0.018, 1.25, 4, 0).translate(0.27, 0, 0.05), 0x6a4a2a));                   // staff
  } else if (k === "dwarf") {
    P.push(part(cone(0.15, 0.34, 6, 0.74), m.hood));                           // hood with its tassel-tip
    P.push(part(cone(0.1, 0.34, 5, 0.4).rotateX(Math.PI).translate(0, 1.08, 0.1), 0x7a5a3a));          // beard
  } else if (k === "hobbit") {
    P.push(part(ball(0.11, 0.82), m.hood));                                    // curly brown hair, no hat
  } else if (k === "elf") {
    P.push(part(ball(0.11, 0.8, 0, -0.03), m.hood), part(cyl(0.012, 0.012, 0.5, 4, 0.5).rotateX(0.4).translate(-0.12, 0.2, -0.2), 0x8a6a3a));   // golden hair, bow
  } else {                                                                     // a man or a ranger: hood up
    P.push(part(cone(0.16, 0.3, 6, 0.72), m.hood));
  }
  const g = mergeGeometries(P);
  // dwarves short and broad, hobbits small, elves tall
  const s = { dwarf: [1.15, 0.78], hobbit: [0.85, 0.6], elf: [0.92, 1.06], wizard: [1, 1.02] }[k] || [1, 1];
  const t = m.tall || 1;                                                       // (a lord taller than his people, a Vala than any)
  return g.scale(s[0] * (1 + (t - 1) * 0.6), s[1] * t, s[0] * (1 + (t - 1) * 0.6));
}
/** A horse or pony (+Z ahead), 1 unit = a man's height. */
function horseGeometry(col = 0x6a4a30, pony = false) {
  const P = [part(new THREE.BoxGeometry(0.34, 0.36, 0.95).translate(0, 0.78, 0), col),
    part(new THREE.BoxGeometry(0.2, 0.42, 0.24).rotateX(-0.6).translate(0, 1.05, 0.52), col),
    part(new THREE.BoxGeometry(0.17, 0.17, 0.36).translate(0, 1.22, 0.72), col),
    part(new THREE.BoxGeometry(0.08, 0.3, 0.1).rotateX(0.5).translate(0, 0.72, -0.55), 0x2a2018)];
  for (const [x, z] of [[-0.12, 0.36], [0.12, 0.36], [-0.12, -0.36], [0.12, -0.36]]) P.push(part(new THREE.BoxGeometry(0.09, 0.62, 0.09).translate(x, 0.31, z), col));
  const g = mergeGeometries(P);
  return pony ? g.scale(0.75, 0.7, 0.75) : g;
}
/** A boat of Lórien: a long grey hull, pointed at both ends (+Z ahead). */
function boatGeometry() {
  const hull = new THREE.CylinderGeometry(0.22, 0.22, 2.2, 6, 1, false, Math.PI / 2, Math.PI).rotateX(Math.PI / 2).rotateZ(Math.PI).scale(1, 0.55, 1)
    .translate(0, 0.12, 0);
  return mergeGeometries([part(hull, 0x9aa49a), part(new THREE.BoxGeometry(0.4, 0.03, 1.7).translate(0, 0.12, 0), 0x6a5a44)]);
}
/** A swan-ship of the Teleri (Silm ch. 5: made in the likeness of swans, drawn to the shore by swans): a white hull,
 * the prow a swan's neck with a golden beak, a small white sail. */
function swanShipGeometry() {
  // (riding high: the hull's round flank shows above the water, where a hull sunk to its deck read as a plank)
  const hull = new THREE.CylinderGeometry(0.3, 0.3, 2.3, 6, 1, false, Math.PI / 2, Math.PI).rotateX(Math.PI / 2).rotateZ(Math.PI).scale(1, 0.95, 1)
    .translate(0, 0.3, 0);
  const wing = (side) => new THREE.BoxGeometry(0.05, 0.34, 1.25).rotateX(-0.16).rotateZ(-side * 0.42).translate(side * 0.33, 0.44, -0.3);
  return mergeGeometries([part(hull, 0xf2f2ee), part(new THREE.BoxGeometry(0.54, 0.03, 1.8).translate(0, 0.3, 0), 0xd8d2c0),
    part(wing(1), 0xfafaf6), part(wing(-1), 0xfafaf6),                                              // the folded wings: its sides
    part(cone(0.17, 0.5, 4, 0).rotateX(-1.05).translate(0, 0.36, -1.08), 0xf6f6f2),                 // the tail, lifted astern
    part(cyl(0.055, 0.1, 0.78, 5, 0).rotateX(0.3).translate(0, 0.28, 1.0), 0xf6f6f2),               // the neck
    part(ball(0.1, 1.04, 0, 1.27), 0xf6f6f2), part(cone(0.04, 0.16, 4, 0).rotateX(Math.PI / 2).translate(0, 1.02, 1.39), 0xd9a520),
    part(cyl(0.016, 0.016, 1.05, 4, 0.3).translate(0, 0, -0.1), 0x8a7a5a),                          // mast and sail
    part(new THREE.BoxGeometry(0.62, 0.6, 0.02).translate(0, 0.98, -0.07), 0xfaf8f0)]);
}
/** The island Ulmo drew over the sea with the Eldar upon it (Silm ch. 5), as a token: green on grey rock, a few trees
 * (+Z ahead; 1 unit = a man's height, the figures stand on its top at y = `ISLE_TOP`). */
const ISLE_TOP = 0.5;
function isleGeometry() {
  const P = [part(new THREE.CylinderGeometry(3.3, 4.1, 0.5, 9).translate(0, 0.02, 0), 0x8f8d84),
    part(new THREE.CylinderGeometry(2.9, 3.3, 0.24, 9).translate(0, 0.38, 0), 0x7fa05a),
    part(new THREE.ConeGeometry(1.5, 0.9, 7).translate(0.7, 0.9, -1.1), 0x6f9450),                 // a green hill astern
    part(new THREE.ConeGeometry(0.9, 0.5, 6).translate(-1.6, 0.72, -0.2), 0x86a862)];
  for (const [x, z, h] of [[1.9, -0.4, 0.9], [1.5, -1.9, 1.1], [-0.6, -2.2, 0.95], [-1.9, -1.4, 0.8], [2.3, 0.9, 0.7], [-2.4, 0.8, 0.85]]) {
    P.push(part(cyl(0.05, 0.07, h * 0.4, 4, ISLE_TOP).translate(x, 0, z), 0x6a4a2c), part(new THREE.ConeGeometry(0.3, h, 6).translate(x, ISLE_TOP + h * 0.75, z), 0x3f6e3a));
  }
  return mergeGeometries(P);
}
const barrelGeometry = () => mergeGeometries([part(cyl(0.2, 0.2, 0.42, 8, -0.15).rotateX(Math.PI / 2), 0x8a6238),
  part(cyl(0.205, 0.205, 0.05, 8, -0.02).rotateX(Math.PI / 2).translate(0, 0, 0.12), 0x3a3a3a), part(ball(0.1, 0.12, 0, 0.05), 0xe2b48e)]);
/** A Great Eagle, wings spread (+Z ahead): body and two wings, each wing a separate geometry so it can beat. */
function eagleParts() {
  const body = mergeGeometries([part(new THREE.ConeGeometry(0.22, 1.2, 5).rotateX(Math.PI / 2), 0x6a4a2a), part(ball(0.16, 0, 0, 0.62), 0x8a6a3a),
    part(cone(0.06, 0.18, 4, 0).rotateX(Math.PI / 2).translate(0, -0.02, 0.8), 0xd8b040)]);
  const wing = (s) => {
    const g = new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute([
      0, 0, 0.3, s * 2.1, 0.05, -0.1, 0, 0, -0.35, 0, 0, 0.3, 0, 0, -0.35, s * 2.1, 0.05, -0.1], 3));   // (both faces)
    g.computeVertexNormals();
    return part(g, 0x5a3e22);
  };
  return { body, left: wing(-1), right: wing(1) };
}

// ------------------------------------------------------------------ routes along the map's roads and rivers
function graph(lines) {
  const nodes = [], key = new Map(), adj = [];
  const id = (x, z) => {
    const k = `${Math.round(x * 4)},${Math.round(z * 4)}`;
    let i = key.get(k);
    if (i === undefined) { i = nodes.length; key.set(k, i); nodes.push([x, z]); adj.push([]); }
    return i;
  };
  for (const pts of lines) for (let i = 0; i + 1 < pts.length; i++) {
    const a = id(pts[i][0], pts[i][1]), b = id(pts[i + 1][0], pts[i + 1][1]);
    if (a === b) continue;
    const d = Math.hypot(pts[i][0] - pts[i + 1][0], pts[i][1] - pts[i + 1][1]);
    adj[a].push([b, d]); adj[b].push([a, d]);
  }
  // junctions: roads that meet or cross without sharing a vertex
  const G = 2, cells = new Map();
  nodes.forEach(([x, z], i) => { const k = `${Math.floor(x / G)},${Math.floor(z / G)}`; (cells.get(k) || cells.set(k, []).get(k)).push(i); });
  nodes.forEach(([x, z], i) => {
    const cx = Math.floor(x / G), cz = Math.floor(z / G);
    for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++) for (const j of cells.get(`${cx + dx},${cz + dz}`) || []) {
      if (j <= i) continue;
      const d = Math.hypot(nodes[j][0] - x, nodes[j][1] - z);
      if (d < 1.6 && !adj[i].some(([q]) => q === j)) { adj[i].push([j, d * 1.2]); adj[j].push([i, d * 1.2]); }
    }
  });
  return { nodes, adj };
}
/** Cheapest way from A to B over the graph, entering and leaving it within `reach` km (off-graph km cost `off` each). */
function viaGraph(g, A, B, reach = 40, off = 1.6) {
  const n = g.nodes.length, dist = new Float64Array(n).fill(Infinity), prev = new Int32Array(n).fill(-1);
  const heap = [];
  const push = (d, i) => { heap.push([d, i]); let k = heap.length - 1; while (k > 0) { const p = (k - 1) >> 1; if (heap[p][0] <= heap[k][0]) break; [heap[p], heap[k]] = [heap[k], heap[p]]; k = p; } };
  const pop = () => { const top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; let k = 0; for (;;) { const l = 2 * k + 1, r = l + 1; let m = k; if (l < heap.length && heap[l][0] < heap[m][0]) m = l; if (r < heap.length && heap[r][0] < heap[m][0]) m = r; if (m === k) break; [heap[m], heap[k]] = [heap[k], heap[m]]; k = m; } } return top; };
  g.nodes.forEach(([x, z], i) => { const d = Math.hypot(x - A[0], z - A[1]); if (d < reach) { dist[i] = d * off; push(dist[i], i); } });
  const exitCost = new Map();
  g.nodes.forEach(([x, z], i) => { const d = Math.hypot(x - B[0], z - B[1]); if (d < reach) exitCost.set(i, d * off); });
  if (!heap.length || !exitCost.size) return null;
  let best = Infinity, bestI = -1;
  while (heap.length) {
    const [d, i] = pop();
    if (d > dist[i]) continue;
    if (d >= best) break;
    const e = exitCost.get(i);
    if (e !== undefined && d + e < best) { best = d + e; bestI = i; }
    for (const [j, w] of g.adj[i]) if (d + w < dist[j]) { dist[j] = d + w; prev[j] = i; push(dist[j], j); }
  }
  if (bestI < 0) return null;
  const path = [];
  for (let i = bestI; i >= 0; i = prev[i]) path.push(g.nodes[i]);
  path.reverse();
  return { cost: best, pts: [A, ...path, B] };
}
function densify(pts, step = 0.5) {
  const out = [pts[0]];
  for (let i = 1; i < pts.length; i++) {
    const [ax, az] = pts[i - 1], [bx, bz] = pts[i], n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / step));
    for (let k = 1; k <= n; k++) out.push([ax + (bx - ax) * k / n, az + (bz - az) * k / n]);
  }
  return out;
}
function smooth(pts, passes = 4) {
  let p = pts;
  for (let s = 0; s < passes; s++) p = p.map((q, i) => (i === 0 || i === p.length - 1 ? q
    : [(p[i - 1][0] + 2 * q[0] + p[i + 1][0]) / 4, (p[i - 1][1] + 2 * q[1] + p[i + 1][1]) / 4]));
  return p;
}

/** The way between two stops: along roads where they serve, along a river by boat or barrel, through the air. */
export function makeRouter(meta) {
  const roads = graph((meta.roads || []).map((r) => r.points));
  const rivers = graph((meta.rivers || []).map((r) => r.points));
  const leg = (A, B, by) => {
    const straight = Math.hypot(B[0] - A[0], B[1] - A[1]);
    let pts = null;
    if (by === "eagles" || by === "wild" || afloat(by)) pts = [A, B];   // (wild: on foot across country, off the roads)
    else if (by === "boat" || by === "barrels") {
      const r = viaGraph(rivers, A, B, 30, 2.5);
      pts = r && r.cost < straight * 2.6 + 30 ? r.pts : null;
    } else {
      const r = viaGraph(roads, A, B, 45, 1.7);
      pts = r && r.cost < straight * 1.7 + 25 ? r.pts : null;
    }
    return pts || [A, B];
  };
  // (through the places named on the way, if any: each stretch routed on its own)
  return (A, B, by, via = []) => {
    const stops = [A, ...via, B], pts = [];
    for (let k = 1; k < stops.length; k++) pts.push(...leg(stops[k - 1], stops[k], by).slice(k > 1 ? 1 : 0));
    return smooth(densify(pts));
  };
}

// ------------------------------------------------------------------ the travelling band
const SCALE = 0.09;                  // km per figure unit: a man ~90 m, to read among the miniatures from a mile off
const GAP = { walk: 0.14, ride: 0.22, boat: 0.32, sail: 0.36, barrels: 0.09, eagles: 0.65 };
const SEA = 0.02;                    // the height a hull rides at on the open sea (the sea lies at 0)
const afloat = (by) => by === "isle" || by === "sail";

/** What the way lies on: the ground, or a river's surface. */
function surfaces(atlas) {
  const meshAt = meshHeight(atlas);
  /** The ground the company stands on: the terrain mesh as drawn close up, and the gullies it adds on rocky slopes. */
  const groundAt = (x, z) => {
    const e = 0.6, gx = (atlas.heightAt(x + e, z) - atlas.heightAt(x - e, z)) / (2 * e), gz = (atlas.heightAt(x, z + e) - atlas.heightAt(x, z - e)) / (2 * e);
    const sn = Math.hypot(gx, gz) / Math.sqrt(1 + gx * gx + gz * gz), rocky = Math.min(Math.max((sn - 0.12) / 0.33, 0), 1);
    return Math.max(atlas.heightAt(x, z), meshAt(x, z)) + 0.015 + 0.15 * rocky * rocky;
  };
  /** A river's surface, as rivers.js lays it: on the valley floor, lifted between high banks (hx, hz: its heading). */
  const waterAt = (x, z, hx, hz) => {
    const w = 0.6, ox = -hz * w / 2, oz = hx * w / 2;
    const floor = Math.min(atlas.heightAt(x, z), atlas.heightAt(x + ox, z + oz), atlas.heightAt(x - ox, z - oz));
    const bank = Math.min(atlas.heightAt(x + ox * 3, z + oz * 3), atlas.heightAt(x - ox * 3, z - oz * 3));
    return Math.max(floor + 0.12 + Math.min(0.6, 0.45 * Math.max(0, bank - floor)), Math.max(atlas.heightAt(x, z), meshAt(x, z)) + 0.06);
  };
  return { groundAt, waterAt };
}

/** The height of the way at (x, z), for the view that follows it alone: on the ground or a road's surface, on a
 * river's, or with the Eagles high in the air (as the company goes). `hx, hz`: the heading; `u`: how far along the
 * leg (0..1); `mid`: the land's heights a quarter, half and three quarters along it. */
export function wayHeight(atlas) {
  const { groundAt, waterAt } = surfaces(atlas);
  return (x, z, hx, hz, by, u, mid) => {
    if (by === "boat" || by === "barrels") return waterAt(x, z, hx, hz);
    if (afloat(by)) return SEA;
    const y = groundAt(x, z);
    if (by === "eagles") return Math.max(y, ...mid) * 0.6 + y * 0.4 + 2.6 * Math.sin(Math.PI * u) + 0.4;
    return Math.max(y, atlas.heightAt(x, z) + roadUniforms.lift.value);
  };
}

export function buildCompany(atlas) {
  const group = new THREE.Group();
  const { groundAt, waterAt } = surfaces(atlas);
  const mat =new THREE.MeshPhysicalNodeMaterial({ vertexColors: true, flatShading: true, roughness: 0.8, specularIntensity: 0.3 });
  const geoCache = new Map();
  const geo = (key, make) => { if (!geoCache.has(key)) geoCache.set(key, make()); return geoCache.get(key); };
  let members = [], who = "", by = "";
  function build(company, mode) {
    if (company === who && mode === by && members.length) return;
    for (const m of members) group.remove(m.obj);
    members = [];
    who = ""; by = mode;                                      // (who is set once the band is built: a failed build is retried)
    const list = COMPANIES[company] || COMPANIES.hobbits;
    // eagles: a few great birds, each bearing some of the company
    const count = mode === "eagles" ? Math.min(6, Math.max(3, Math.ceil(list.length / 3))) : mode === "boat" || mode === "sail" ? Math.ceil(list.length / 3)
      : mode === "isle" ? 1 : list.length;
    for (let k = 0; k < count; k++) {
      const obj = new THREE.Group();
      let wings = null;
      if (mode === "eagles") {
        const e = geo("eagle", eagleParts);
        const L = new THREE.Mesh(e.left, mat), R = new THREE.Mesh(e.right, mat);
        obj.add(new THREE.Mesh(e.body, mat), L, R);
        obj.scale.setScalar(2.6);
        wings = [L, R];
        const rider = list[k * 3];
        if (rider) {                                           // a rider on its back, small against the great bird
          const r = new THREE.Mesh(geo(`w:${rider.kind}:${rider.cloak}:${rider.hood}:${rider.tall || 1}`, () => walkerGeometry(rider)), mat);
          r.position.set(0, 0.12, 0.15);
          r.scale.setScalar(0.45);
          obj.add(r);
        }
      } else if (mode === "isle") {                            // the whole host on the one island, standing about its green
        obj.add(obj.userData.isle = new THREE.Mesh(geo("isle", isleGeometry), mat));
        list.forEach((m, j) => {
          const f = new THREE.Mesh(geo(`w:${m.kind}:${m.cloak}:${m.hood}:${m.tall || 1}`, () => walkerGeometry(m)), mat);
          const a = j * 2.4, r = 0.5 + 0.48 * Math.sqrt(j);
          f.position.set(Math.cos(a) * r - 0.3, ISLE_TOP, Math.sin(a) * r + 0.9);
          obj.add(f);
        });
      } else if (mode === "boat" || mode === "sail") {
        obj.add(new THREE.Mesh(mode === "sail" ? geo("swan-ship", swanShipGeometry) : geo("boat", boatGeometry), mat));
        list.slice(k * 3, k * 3 + 3).forEach((m, j) => {
          const f = new THREE.Mesh(geo(`w:${m.kind}:${m.cloak}:${m.hood}:${m.tall || 1}`, () => walkerGeometry(m)), mat);
          f.scale.setScalar(0.7); f.position.set(0, mode === "sail" ? 0.3 : 0.05, 0.6 - j * 0.6);
          obj.add(f);
        });
      } else if (mode === "barrels") {
        obj.add(new THREE.Mesh(geo("barrel", barrelGeometry), mat));
      } else {
        const m = list[k];
        const fig = new THREE.Mesh(geo(`w:${m.kind}:${m.cloak}:${m.hood}:${m.tall || 1}`, () => walkerGeometry(m)), mat);
        if (m.mount && mode === "walk") {                      // one rider before a host on foot: Oromë on Nahar
          const hs = 1 + ((m.tall || 1) - 1) * 0.7;
          const horse = new THREE.Mesh(geo(`horse:${m.mount}`, () => horseGeometry(m.mount)), mat);
          horse.scale.setScalar(hs);
          obj.add(horse);
          fig.position.set(0, 0.82 * hs, -0.05);
          fig.scale.setScalar(0.85);
        } else if (mode === "ride" && m.kind !== "ent" && m.kind !== "gollum") {
          const small = m.kind === "hobbit" || m.kind === "dwarf";
          // (Shadowfax silver-grey; the Rohirrim's horses bay and brown; ponies for the small folk)
          const hc = small ? 0x7a5a3a : m.kind === "wizard" ? 0xe8e8e8 : [0x5a3e28, 0x6e4a2c, 0x4a3426][k % 3];
          obj.add(new THREE.Mesh(geo(`horse:${small}:${hc}`, () => horseGeometry(hc, small)), mat));
          fig.position.set(0, small ? 0.62 : 0.82, -0.05);
          fig.scale.setScalar(0.85);
        }
        obj.add(fig);
      }
      obj.scale.multiplyScalar(SCALE);
      obj.traverse((o) => { if (o.isMesh) o.castShadow = true; });   // (their shadows set them on the ground)
      group.add(obj);
      members.push({ obj, wings, k });
    }
    who = company;
  }
  /** Place the band along a path: `at(s)` gives [x, z] at s km; the leader at s. */
  // `grow`: zoomed out, the band grows into a token that can still be seen (as the miniatures do), spaced to match
  function place(at, s, L, t, moving, grow = 1) {
    const gap = (GAP[by] || 0.11) * grow;
    const air = by === "eagles";
    for (const m of members) {
      const one = by === "boat" || by === "isle" || by === "sail";      // (in single file)
      const row = Math.floor(m.k / 2), side = by === "eagles" ? ((m.k % 3) - 1) * 1.1 : by === "sail" ? (m.k % 2 ? 0.16 : -0.16) : one ? 0 : (m.k % 2 ? 0.06 : -0.06);
      const sk = s - (row + 0.5) * gap * (one || by === "eagles" ? 2 : 1);
      let x, z, hx, hz;
      if (sk >= 0) {
        [x, z] = at(Math.min(sk, L));
        const [x2, z2] = at(Math.min(sk + 0.3, L)), [x1, z1] = at(Math.max(sk - 0.3, 0));
        hx = x2 - x1; hz = z2 - z1;
      } else {                                                 // still gathered at the start: a small knot of travellers
        const [x0, z0] = at(0), a = m.k * 2.4, r = 0.05 + 0.035 * Math.sqrt(m.k);
        x = x0 + Math.cos(a) * r; z = z0 + Math.sin(a) * r;
        const [x2, z2] = at(Math.min(0.5, L)); hx = x2 - x0; hz = z2 - z0;
      }
      const hd = Math.hypot(hx, hz) || 1, ox = -hz / hd * side * grow, oz = hx / hd * side * grow;
      x += ox; z += oz;
      let y = groundAt(x, z);
      if (by === "boat" || by === "barrels") y = waterAt(x, z, hx / hd, hz / hd) + 0.01 + Math.sin(t * 1.7 + m.k) * 0.006;   // (afloat)
      else if (by === "isle" && !moving && s < 0.05 && y > SEA) {   // (gathered on the shore: the island is not come yet)
        m.obj.userData.isle.visible = false;
        y = Math.max(y, SEA) - ISLE_TOP * SCALE * grow;
      } else if (afloat(by)) {
        if (m.obj.userData.isle) m.obj.userData.isle.visible = true;
        y = SEA + (by === "sail" ? Math.sin(t * 1.5 + m.k) * 0.006 : 0);
      }
      else if (air) {
        const u = Math.min(1, Math.max(0, sk / Math.max(L, 1e-6)));
        y = Math.max(y, ...[0.25, 0.5, 0.75].map((f) => atlas.heightAt(...at(L * f)))) * 0.6 + y * 0.4 + 2.6 * Math.sin(Math.PI * u) + 0.4;
      } else {
        y = Math.max(y, atlas.heightAt(x, z) + roadUniforms.lift.value);   // (on a road's surface, lifted over the relief)
        if (moving) y += Math.abs(Math.sin(t * (by === "ride" ? 9 : 7) + m.k * 1.3)) * 0.006;
      }
      m.obj.position.set(x, y, z);
      m.obj.scale.setScalar(SCALE * (by === "eagles" ? 2.6 : 1) * grow);
      m.obj.rotation.set(0, Math.atan2(hx, hz), 0);
      if (m.wings) { const f = Math.sin(t * 3.2 + m.k) * 0.45; m.wings[0].rotation.z = f; m.wings[1].rotation.z = -f; }
    }
  }
  return { group, build, place, clear() { for (const m of members) group.remove(m.obj); members = []; who = ""; by = ""; } };
}

/** How a leg is travelled and by whom (see LEGS), the company carried over from the legs before. */
export function legPlan(journey) {
  const J = LEGS[journey.id] || { who: "hobbits", legs: {} };
  const legs = J.legs || {};
  let who = J.who;
  return journey.stops.map((s, i) => {
    if (i === 0) return { by: "walk", who };
    const l = { ...(legs[s.place] || {}), ...(s.by ? { by: s.by } : {}), ...(s.who ? { who: s.who } : {}) };   // (or as the stop itself says)
    if (l.who) who = l.who;
    return { by: l.by || J.by || "walk", who, via: l.via || [], dark: l.dark || null };
  });
}
