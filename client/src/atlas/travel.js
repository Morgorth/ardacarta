// Travelling with the company: a journey's way along the map's own roads and rivers (or through the air with the
// Eagles), a little band of miniature figures going along it, and a camera that follows them low across the land.
import * as THREE from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { uniform, attribute, positionGeometry, sin, cos, vec3 } from "three/tsl";
import { roadUniforms } from "./roads.js";
import { meshHeight } from "./rivers.js";
import { t } from "../i18n.js";
import { shipGeometry } from "./effects.js";

// ------------------------------------------------------------------ how each leg is travelled, and by whom
// Keyed by journey, then by the stop a leg arrives at. `by`: walk (default), ride, boat, barrels, eagles, and over the
// sea `isle` (the island Ulmo drew across it) and `sail` (the Teleri's swan-ships). A journey whose stops are points on
// the road and not named places (the Great Journey) gives `by` and `who` on the stops themselves. `via`: places
// the leg passes through on the way, where the text names them.
// `by: "wild"`: on foot across country, keeping off the roads (Frodo and Sam through Ithilien's woods, TT IV-7).
// `who`: the company for that leg and those after it (until another `who`). Each from the text cited.
// `parts`: a leg gone in several ways, in order; each part ends at `to` (a place, or [dx, dz] km from the leg's start;
// the last ends at the stop) and has its own `by` (and `who`, if the company changes on the way). `under`: that part goes under the earth, straight from its start to
// its end. The company files into the gate one by one, is gone from sight, and files out at the far side; the view
// darkens, with `words` to say where they are.
const LEGS = {
  "journey/there-and-back-again": { who: "thorin", legs: {
    // Hobbit ch. 4 to 6: taken by the goblins from the cave in the Pass down into their tunnels, out by the back gate
    // on the mountains' eastern side, down the slopes to the glade where the wolves trap them in the trees, and borne up
    // by the Eagles to their eyrie (where the back gate and the glade lie is ours, from "down on the edge of the land
    // beyond" and the slopes below)
    "relief/eagles-eyrie": { parts: [{ under: true, to: [38, -2], words: t("Under the mountains, in the goblins' tunnels") },
      { by: "walk", to: [51, -10] }, { by: "eagles" }] },
    "place/carrock": { by: "eagles" },                          // ch. 7: set down on the Carrock
    "place/beorns-hall": { by: "walk" },                        // ch. 7: on foot to Beorn's house
    "place/mirkwood": { by: "ride" },                           // ch. 7, 8: on Beorn's ponies to the forest gate
    "place/lake-town": { by: "barrels" },                       // ch. 9, 10: in barrels down the Forest River
    "place/back-door": { by: "boat" },                          // ch. 11: rowed up the Long Lake, then on foot to the Mountain
    // ch. 12, 13: down the secret tunnel from the Back Door into Smaug's hall, through the Mountain's halls, and out
    // by the Front Gate (where in the Mountain the way runs is ours)
    "place/front-gate": { parts: [{ under: true, to: [4.6, 2.0], words: t("Down the secret tunnel, through the dragon's halls") }, { by: "walk" }] },
    // ch. 18, 19: riding home with Gandalf, by Beorn's house (where they stay till spring) and Rivendell, then the road
    // west (not straight across Mirkwood and the mountains)
    "place/hobbiton": { by: "ride", via: ["place/beorns-hall", "place/rivendell"] },
  } },
  "journey/the-ring-goes-south": { who: "hobbits", legs: {
    "place/rivendell": { who: "hobbits-strider" },              // FR I-10: Strider guides them from Bree
    "place/west-gate": { who: "fellowship" },                   // FR II-3: the nine walkers
    // FR II-4, II-5: through the Mines of Moria from the West-gate to the East-gate, in the dark under the mountains
    // (Gandalf falls on the Bridge), then down the Dimrill Dale to Lórien
    "place/caras-galadhon": { who: "fellowship", parts: [{ under: true, to: "place/east-gate", words: t("Under the mountains, in the dark of Moria") },
      { by: "walk", who: "fellowship-eight" }] },
    "place/argonath": { who: "fellowship-lorien", by: "boat" },  // FR II-8, II-9: in elven cloaks and three elven boats down the Great River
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
    // TT IV-9, IV-10: through the dark of Shelob's tunnel, the two of them; at its far end Frodo is stung and carried
    // off by the orcs, and Sam follows alone to the tower (where the tunnel comes out is ours)
    "place/cirith-ungol": { parts: [{ under: true, who: "frodo-sam-two", to: [5.5, 0.4], words: t("In the dark of Shelob's Lair") },
      { by: "walk", who: "sam" }] },
    "place/isenmouthe": { who: "frodo-sam-two" },               // RotK VI-2
    "place/field-of-cormallen": { by: "eagles" },               // RotK VI-4: Gwaihir and his kin
  } },
  "journey/merry-and-pippin": { who: "merry-pippin", legs: {
    "place/isengard": { who: "ents" },                          // TT III-4: the march of the Ents
    "place/minas-tirith": { who: "gandalf-pippin", by: "ride" }, // RotK V-1: on Shadowfax
  } },
  // Silm ch. 19: Beren alone over the mountains, through Nan Dungortheb (off any road); with Finrod and his ten from
  // Nargothrond; with Lúthien and Huan from Sauron's isle; the two of them to Angband; borne by Thorondor's eagles to
  // Doriath; the three of them (Huan stays with them till the Hunting of the Wolf) to Tol Galen
  "journey/beren-and-luthien": { who: "beren", legs: {
    "place/ered-gorgoroth": { by: "wild" }, "place/nan-dungortheb": { by: "wild" }, "place/menegroth": { by: "wild" },
    "place/tol-sirion": { who: "beren-finrod" },
    "place/angband": { who: "beren-luthien-two", by: "wild" },
    "place/doriath": { by: "eagles" },
    "place/tol-galen": { who: "beren-luthien" },
  } },
  // the Akallabêth: from Armenelos to the haven; nine ships before the storm to Lindon, up the Gulf of Lhûn between
  // Forlond and Harlond
  "journey/elendils-flight": { who: "faithful", legs: {
    "place/grey-havens": { by: "ship", via: ["place/harlond-lindon"] },
  } },
  "journey/paths-of-the-dead": { who: "grey-company", legs: {
    "place/dunharrow": { by: "ride" }, "place/pelargir": { by: "ride" },   // RotK V-2
    // RotK V-2: in at the Dark Door under the Dwimorberg, leading their horses through the dark, out into the head of
    // the Morthond vale (where, ours: where the mountains fall to the vale), and riding down to the Stone at midnight
    "place/erech": { parts: [{ under: true, by: "ride", to: [54, 37], words: t("Under the mountain, on the Paths of the Dead") }, { by: "ride" }] },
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
// Hood and cloak colours where the text gives them: the dwarves' hoods (The Hobbit ch. 1, 2: Thorin's sky blue with a
// silver tassel, Dwalin's dark green, Balin's scarlet, Fíli's and Kíli's blue; purple, grey, brown and white hoods for
// Dori, Nori, Ori, Óin and Glóin, yellow for Bifur and Bofur, pale green for Bombur, which of them wore which is ours),
// Gandalf's grey and later white, the elven cloaks of Lórien (FR II-8), Boromir's shield and horn (FR II-3), Sam's pack
// and pans (FR II-3), Legolas's bow, Gimli's axe. `name`: shown over a figure when it is tapped (see `pick`).
export const M = (kind, cloak, hood, extra = {}) => ({ kind, cloak, hood, ...extra });
const DWARVES = [
  ["Thorin", 0x7ab3e0, 0x3a5a86, { beard: 0x3a2e28, p: ["axe"], tassel: 0xe8eef4 }], ["Dwalin", 0x2f5d36, null, { beard: 0x3a62a8, p: ["axe"] }],
  ["Balin", 0xb32418, null, { beard: 0xeeeeea }], ["Dori", 0x6d4a9a], ["Nori", 0x6d4a9a], ["Ori", 0x8a8a8a], ["Óin", 0x7a5530], ["Glóin", 0xeeeeee, null, { beard: 0x8a3a1a }],
  ["Bifur", 0xd9b62a], ["Bofur", 0xd9b62a], ["Bombur", 0x9fce86, null, { fat: true }], ["Fíli", 0x3866a8, null, { beard: 0xe0c050 }], ["Kíli", 0x3866a8, null, { beard: 0xe0c050 }],
].map(([name, hood, cloak, x = {}]) => M("dwarf", cloak ?? 0x7a5636, hood, { name, ...x }));
const GANDALF = M("wizard", 0x6a6a68, 0x5c5c5a, { name: "Gandalf", coat: 0x787876, p: ["staff"] });
const GANDALF_W = M("wizard", 0xf2f0ea, 0xe8e6e0, { name: "Gandalf", coat: 0xf6f4ee, p: ["staff"], staff: 0xf4f2ea });
const BILBO = M("hobbit", 0x2f5d36, 0x6a4a2c, { name: "Bilbo", coat: 0xa8452e });       // (Dwalin's spare dark-green hood and cloak: Hobbit ch. 2)
const FRODO = M("hobbit", 0x4e6a3a, 0x3a2a1e, { name: "Frodo", coat: 0xd8d2bc, p: ["sting"] });
const SAM = M("hobbit", 0x6b5a3c, 0x9a6a32, { name: "Sam", coat: 0x8a9a5a, p: ["pack"] });
const MERRY = M("hobbit", 0x5a6f7a, 0x8a6a3a, { name: "Merry", coat: 0xc8a050 });
const PIPPIN = M("hobbit", 0x7a4a3a, 0x7a5030, { name: "Pippin", coat: 0x6a8a4a });
const ARAGORN = M("ranger", 0x3b4a32, 0x2e3a28, { name: "Aragorn", coat: 0x5a4a38, p: ["sword"], hair: 0x2a2018 });
const LEGOLAS = M("elf", 0x5e7d4e, 0xe0c878, { name: "Legolas", coat: 0x7a9a5a, p: ["bow"] });
const GIMLI = M("dwarf", 0x6a4a30, 0x9aa0a8, { name: "Gimli", beard: 0x8a3a1a, p: ["axe"], helm: true });
const BOROMIR = M("man", 0x7a2a22, 0x5a3a22, { name: "Boromir", coat: 0x6a5a4a, p: ["sword", "shield", "horn"], hair: 0x5a3a22 });
const LORIEN = 0x6e7d6a;                                                   // (the grey-green cloaks of Lórien: FR II-8)
const cloaked = (m, c = LORIEN) => ({ ...m, cloak: c });
export const COMPANIES = {
  thorin: [GANDALF, BILBO, ...DWARVES],
  hobbits: [FRODO, SAM, PIPPIN, MERRY],
  "hobbits-strider": [ARAGORN, FRODO, SAM, PIPPIN, MERRY],
  fellowship: [GANDALF, ARAGORN, FRODO, SAM, LEGOLAS, GIMLI, BOROMIR, MERRY, PIPPIN],
  // (from Moria to Lórien, Gandalf lost on the Bridge; the cloaks of Lórien given at their parting, for the River)
  "fellowship-eight": [ARAGORN, FRODO, SAM, LEGOLAS, GIMLI, BOROMIR, MERRY, PIPPIN],
  "fellowship-lorien": [ARAGORN, FRODO, SAM, LEGOLAS, GIMLI, BOROMIR, MERRY, PIPPIN].map((m) => (m === BOROMIR ? m : cloaked(m))),
  hunters: [ARAGORN, LEGOLAS, GIMLI].map((m) => cloaked(m)),
  "hunters-gandalf": [GANDALF_W, ...[ARAGORN, LEGOLAS, GIMLI].map((m) => cloaked(m))],
  rohirrim: Array.from({ length: 9 }, (_, k) => M("man", k === 0 ? 0xe8d8a0 : 0x3f6a32, k === 0 ? 0xd8c070 : 0x8a6a3a,
    k === 0 ? { name: "Théoden", coat: 0x3f6a32, p: ["sword"], crown: true } : { p: k % 3 ? ["spear"] : ["sword", "shield"], shield: 0x3f6a32 })),
  "frodo-sam": [cloaked(FRODO), cloaked(SAM), M("gollum", 0x7f8a6a, 0x7f8a6a, { name: "Gollum" })],
  "frodo-sam-two": [cloaked(FRODO), cloaked(SAM)],
  // (the hunt for Gollum, data/journeys/gollum.json: alone, then driven before Aragorn: FR II-2)
  gollum: [M("gollum", 0x7f8a6a, 0x7f8a6a, { name: "Gollum" })],
  "aragorn-gollum": [M("gollum", 0x7f8a6a, 0x7f8a6a, { name: "Gollum" }), ARAGORN],
  sam: [cloaked(SAM)],
  // the Captains of the West (RotK V-10): Gandalf, Aragorn, Legolas, Gimli, Pippin in the Tower's black and silver,
  // Éomer in the Mark's green, Imrahil in the blue and silver of Dol Amroth
  captains: [GANDALF_W, { ...ARAGORN, cloak: 0x2a2a2e, p: ["sword"] }, cloaked(LEGOLAS), cloaked(GIMLI), { ...PIPPIN, cloak: 0x26262a, coat: 0xc8ccd4 },
    M("man", 0x3f6a32, 0xd8c070, { name: "Éomer", coat: 0x5a7a3a, p: ["sword", "shield"], shield: 0x3f6a32, hair: 0xc8a050 }),
    M("man", 0x3a5a8a, 0xc8ccd4, { name: "Imrahil", coat: 0xc8ccd4, p: ["sword", "shield"], shield: 0x3a5a8a, hair: 0x2a2018 })],
  "merry-pippin": [cloaked(MERRY), cloaked(PIPPIN)],
  ents: [M("ent", 0x5a4630, 0x4a7a3a, { name: "Treebeard" }), M("ent", 0x4e3e2a, 0x3f6a32), M("ent", 0x5e4a34, 0x5a8a42), cloaked(MERRY), cloaked(PIPPIN)],
  "gandalf-pippin": [GANDALF_W, cloaked(PIPPIN)],
  eldar: [M("elf", 0xf0ece0, 0xe6c860), M("elf", 0x3a5a9a, 0x2a2420), M("elf", 0xcfd8e4, 0xd8dce4)],     // a Vanya, a Noldo, a Teler
  "noldor-host": Array.from({ length: 12 }, (_, k) => M("elf", k < 4 ? 0x9a2a22 : k % 2 ? 0x3a5a9a : 0xb8c0cc, k === 0 ? 0x1a1614 : k % 5 === 4 ? 0xe6c860 : 0x2a2420,
    k === 0 ? { name: "Fëanor", p: ["sword"] } : k % 3 ? { p: ["spear"] } : {})),
  // The three hosts of the Great Journey. From the text: the Vanyar golden-haired (Silm ch. 5), Elwë the tallest of
  // his people, his hair grey silver (ch. 4, 5), Oromë a mighty hunter on Nahar, white in the sun and shining silver at
  // night (Valaquenta). The cloaks' colours are ours: white and gold, the blues of the Noldor, sea-greys of the Teleri.
  vanyar: Array.from({ length: 8 }, (_, k) => M("elf", k === 0 ? 0xf6f2e6 : k % 2 ? 0xe9e2cc : 0xf0e8d2, k % 4 === 3 ? 0xd9b84a : 0xe6c860, k === 0 ? { tall: 1.12, name: "Ingwë" } : {})),
  noldor: Array.from({ length: 12 }, (_, k) => M("elf", k === 0 ? 0x2e4a8a : k % 3 === 1 ? 0x52689a : k % 3 ? 0x3a5a9a : 0x7a86a4, k % 6 === 5 ? 0x4a3628 : 0x2a2420, k === 0 ? { tall: 1.12, name: "Finwë" } : {})),
  teleri: Array.from({ length: 16 }, (_, k) => M("elf", k < 2 ? 0xb9c4cf : k % 3 === 1 ? 0x8fb3b8 : k % 3 ? 0xcfd8e4 : 0xa9b7c4, k === 0 || k % 5 === 4 ? 0xd8dce4 : 0x3a322c,
    k === 0 ? { tall: 1.2, name: "Elwë" } : k === 1 ? { tall: 1.1, name: "Olwë" } : {})),
  "grey-company": [ARAGORN, ...Array.from({ length: 8 }, (_, k) => (k === 0 ? cloaked(LEGOLAS) : k === 1 ? cloaked(GIMLI)
    : M("ranger", 0x5e6458, 0x4e5448, { p: ["sword"], coat: 0x4a4038 })))],
};
// The First Age: Beren the outlaw, hooded, his father's ring (Silm ch. 19); Lúthien, her raiment blue as the
// unclouded heaven and her hair dark as the shadows of twilight (Silm ch. 19); Finrod Felagund, golden-haired of the
// house of Finarfin, and his ten of Nargothrond; Huan, the great hound of Valinor (the colour of his coat is ours)
const BEREN = M("ranger", 0x4e5a3a, 0x3e4a2e, { name: "Beren", coat: 0x6a5640, p: ["sword"], hair: 0x3a2818 });
const LUTHIEN = M("elf", 0x3e68c4, 0x14121a, { name: "Lúthien", coat: 0x5a86d8 });
const FINROD = M("elf", 0x2e4a8a, 0xe6c860, { name: "Finrod", coat: 0x8a6a2a, p: ["sword"], tall: 1.08 });
const HUAN = M("hound", 0xc8ccd0, 0x9aa0a6, { name: "Huan" });
COMPANIES.beren = [BEREN];
COMPANIES["beren-finrod"] = [FINROD, BEREN, ...Array.from({ length: 4 }, (_, k) => M("elf", [0x2e4a8a, 0x3a5a6a][k % 2], 0x2a2420, k % 2 ? { p: ["spear"] } : { p: ["sword"] }))];
COMPANIES["beren-luthien"] = [BEREN, LUTHIEN, HUAN];
COMPANIES["beren-luthien-two"] = [BEREN, LUTHIEN];
// The Second Age: Elendil, tall, and his sons Isildur and Anárion with the Faithful (Akallabêth); their colours are ours
const ELENDIL = M("man", 0x1e2e4a, 0xc8ccd4, { name: "Elendil", coat: 0xe6e8ec, p: ["sword"], hair: 0x2a2018, tall: 1.15 });
COMPANIES.faithful = [ELENDIL, M("man", 0x2a3a5a, 0xc8ccd4, { name: "Isildur", coat: 0xd8dce4, p: ["sword", "shield"], shield: 0x2a3a5a, hair: 0x2a2018 }),
  M("man", 0x3a2a4a, 0xc8ccd4, { name: "Anárion", coat: 0xd8dce4, p: ["sword"], hair: 0x2a2018 }),
  ...Array.from({ length: 6 }, (_, k) => M("man", [0x2e4a6a, 0x4a5a6a, 0x5a4a3a][k % 3], 0xb8bcc4, { coat: 0xc8c4b8, hair: [0x2a2018, 0x5a3a22][k % 2] }))];
const OROME = M("man", 0x2f5d36, 0xd9b84a, { tall: 1.5, mount: 0xf4f4f0, name: "Oromë", p: ["spear"], coat: 0x2f5d36, hair: 0xd9b84a });
COMPANIES["vanyar-orome"] = [OROME, ...COMPANIES.vanyar];
COMPANIES["noldor-orome"] = [OROME, ...COMPANIES.noldor];

// ------------------------------------------------------------------ figures (faceted, one colour per facet)
// Board-game figures, the head drawn large so who each is reads from afar: the wizard's hat and beard, the dwarves'
// hoods and long beards, the hobbits' curly heads and big bare feet, the elves' long hair, the things each one carries.
const SKIN = 0xe2b48e, EYE = 0x2a2018, BOOT = 0x3a2a1e, STEEL = 0xc0c4cc, WOOD = 0x6a4a2a, BELT = 0x3a2a1e;
// A leg or an arm swings as its figure goes (see the company's material): `SWING` is the part being made's [how far
// and which way it swings (radians, + forward with the step), the height of its hip or shoulder], [0, 0] for the rest.
let SWING = [0, 0];
const limb = (amp, pivot, make) => { SWING = [amp, pivot]; make(); SWING = [0, 0]; };
function part(geo, col) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  g.deleteAttribute("uv");
  const c = new THREE.Color(col), n = g.attributes.position.count, a = new Float32Array(n * 3), w = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) { a[i * 3] = c.r; a[i * 3 + 1] = c.g; a[i * 3 + 2] = c.b; w[i * 2] = SWING[0]; w[i * 2 + 1] = SWING[1]; }
  g.setAttribute("color", new THREE.BufferAttribute(a, 3));
  g.setAttribute("swing", new THREE.BufferAttribute(w, 2));
  return g;
}
/** Scale a figure, its joints' heights with it. */
function scaled(g, sx, sy, sz) {
  g.scale(sx, sy, sz);
  const w = g.attributes.swing;
  if (w) for (let i = 0; i < w.count; i++) w.setY(i, w.getY(i) * sy);
  return g;
}
const cyl = (rt, rb, h, n, y) => new THREE.CylinderGeometry(rt, rb, h, n).translate(0, y + h / 2, 0);
const cone = (r, h, n, y) => new THREE.ConeGeometry(r, h, n).translate(0, y + h / 2, 0);
const ball = (r, y, x = 0, z = 0) => new THREE.IcosahedronGeometry(r, 0).translate(x, y, z);
const box = (w, h, d, x, y, z) => new THREE.BoxGeometry(w, h, d).translate(x, y + h / 2, z);
/** A beard hanging from the chin: `len` long, `r` wide at the top. */
const beard = (len, r, top = 0.73) => new THREE.ConeGeometry(r, len, 6).rotateX(Math.PI).translate(0, top - len / 2, 0.1);

/** A walker about 1 unit tall (a man), facing +Z. */
export function walkerGeometry(m) {
  const P = [];
  const add = (g, c) => P.push(part(g, c));
  const k = m.kind, has = (p) => (m.p || []).includes(p);
  if (k === "ent") {                                           // a tree-like herdsman of the trees (TT III-4): trunk, limbs, a crown
    add(cyl(0.12, 0.2, 1.5, 6, 0), m.cloak);
    add(cyl(0.05, 0.07, 0.7, 5, 0).rotateZ(0.9).translate(0.2, 1.0, 0), m.cloak);
    add(cyl(0.05, 0.07, 0.7, 5, 0).rotateZ(-0.9).translate(-0.2, 1.0, 0), m.cloak);
    add(ball(0.42, 1.75), m.hood); add(ball(0.28, 1.5, 0.3, 0.1), m.hood);
    add(ball(0.07, 1.25, 0.07, 0.17), 0x9a7a3a); add(ball(0.07, 1.25, -0.07, 0.17), 0x9a7a3a);   // the deep brown eyes, a green light in them
    add(beard(0.5, 0.14, 1.15), 0x6a7a4a);                     // a mossy beard (TT III-4)
    for (const s of [-1, 1]) limb(0.35 * s, 0.3, () => add(cyl(0.06, 0.08, 0.35, 5, 0).translate(s * 0.1, -0.05, 0.02), m.cloak));
    return scaled(mergeGeometries(P), 1.3, 1.3, 1.3);
  }
  if (k === "wraith") {                                       // a Ringwraith on foot (FR I-11): tall, black-robed and hooded, no
    add(cyl(0.11, 0.28, 0.8, 8, 0), m.cloak);                  // face to be seen in the hood's dark but two pale gleaming eyes
    add(new THREE.CylinderGeometry(0.17, 0.32, 0.66, 8, 1, true, Math.PI * 0.42, Math.PI * 1.16).translate(0, 0.42, -0.02), m.cloak);
    for (const s of [-1, 1]) {                                 // long sleeves reaching forward, grey haggard hands
      add(cyl(0.045, 0.07, 0.36, 5, 0).rotateX(-0.75).rotateZ(s * 0.25).translate(s * 0.16, 0.42, 0.04), m.cloak);
      add(ball(0.04, 0.47, s * 0.2, 0.3), 0x8a8e92);
    }
    add(box(0.035, 0.5, 0.02, 0, 0, 0).rotateX(-1.1).translate(0.2, 0.47, 0.32), STEEL);   // a sword of steel
    add(ball(0.15, 0.84, 0, -0.02), m.hood);                   // the hood, deep and pointed
    add(cone(0.175, 0.38, 7, 0.8).rotateX(-0.18), m.hood);
    add(ball(0.11, 0.8, 0, 0.06), 0x0a0a0c);
    add(ball(0.024, 0.82, 0.045, 0.15), 0xe8f0f4); add(ball(0.024, 0.82, -0.045, 0.15), 0xe8f0f4);
    return mergeGeometries(P).scale(1.05, 1.22, 1.05);
  }
  if (k === "hound") {                                         // a great hound on four legs (+Z ahead), its tail high
    add(box(0.26, 0.26, 0.78, 0, 0.42, -0.05), m.cloak);
    add(box(0.2, 0.2, 0.26, 0, 0.62, 0.42).rotateX(0), m.cloak);
    add(box(0.11, 0.1, 0.18, 0, 0.6, 0.6), m.hood);           // the muzzle
    add(ball(0.03, 0.62, 0, 0.7), EYE);
    for (const s of [-1, 1]) {
      add(cone(0.05, 0.12, 4, 0.78).translate(s * 0.07, -0.04, 0.4), m.hood);   // the ears
      add(ball(0.022, 0.68, s * 0.06, 0.55), EYE);
    }
    add(cyl(0.03, 0.045, 0.36, 4, 0).rotateX(-0.7).translate(0, 0.58, -0.45), m.cloak);   // the tail
    for (const [x, z] of [[-0.09, 0.27], [0.09, 0.27], [-0.09, -0.33], [0.09, -0.33]]) limb((x < 0) === (z > 0) ? 0.55 : -0.55, 0.44,
      () => add(box(0.08, 0.44, 0.08, x, 0, z), m.hood));
    return scaled(mergeGeometries(P), 1.4, 1.4, 1.4);          // (as tall at the shoulder as a man to his chest)
  }
  if (k === "gollum") {                                        // small, crouched, thin, grey-green, great pale eyes
    add(cyl(0.07, 0.11, 0.26, 6, 0.06).rotateX(0.5).translate(0, 0.02, 0.02), m.cloak);
    add(ball(0.11, 0.38, 0, 0.12), m.cloak);
    add(ball(0.04, 0.4, 0.05, 0.21), 0xe8f0a0); add(ball(0.04, 0.4, -0.05, 0.21), 0xe8f0a0);
    add(ball(0.016, 0.4, 0.055, 0.245), EYE); add(ball(0.016, 0.4, -0.055, 0.245), EYE);
    for (const s of [-1, 1]) {
      add(cyl(0.02, 0.022, 0.26, 4, 0).rotateZ(s * 0.5).rotateX(-0.4).translate(s * 0.12, 0.02, 0.12), m.cloak);   // arms reaching to the ground
      add(cyl(0.022, 0.025, 0.2, 4, 0).rotateX(0.7).translate(s * 0.07, 0, -0.02), m.cloak);
      add(box(0.06, 0.03, 0.12, s * 0.08, 0, 0.06), m.cloak);
    }
    return mergeGeometries(P);
  }
  const small = k === "hobbit", robe = k === "wizard", coat = m.coat ?? m.cloak;
  const legC = k === "dwarf" ? 0x5a4636 : small ? 0x8a7650 : 0x4a4038;
  for (const s of [-1, 1]) limb((robe ? 0.25 : 0.55) * s, 0.34, () => {
    if (small) {                                               // a hobbit's big bare feet, brown curly hair on them
      add(box(0.12, 0.06, 0.22, s * 0.075, 0, 0.05), 0xd8a478);
      add(box(0.1, 0.03, 0.12, s * 0.075, 0.06, 0.02), m.hood);
    } else add(box(0.085, 0.07, 0.16, s * 0.07, 0, 0.03), BOOT);
    if (!robe) add(cyl(0.045, 0.05, 0.28, 5, 0.06).translate(s * 0.07, 0, 0), legC);
  });
  if (robe) add(cyl(0.13, 0.22, 0.56, 7, 0.05), coat);         // the wizard's long robe
  else add(cyl(0.12, 0.165, 0.32, 7, 0.3), coat);              // tunic or coat
  add(cyl(0.168, 0.17, 0.045, 7, robe ? 0.36 : 0.33), BELT);
  // the cloak, hanging behind from the shoulders (open to the front)
  add(new THREE.CylinderGeometry(0.155, robe ? 0.25 : 0.23, 0.54, 8, 1, true, Math.PI * 0.42, Math.PI * 1.16).translate(0, 0.39, -0.01), m.cloak);
  for (const s of [-1, 1]) limb(-0.45 * s, 0.6, () => {       // arms and hands
    add(cyl(0.04, 0.045, 0.27, 5, 0).rotateZ(s * 0.18).translate(s * 0.165, 0.33, 0.02), coat);
    add(ball(0.045, 0.33, s * 0.2, 0.03), SKIN);
  });
  // the head, drawn large, and its eyes
  add(ball(0.145, 0.76), SKIN);
  add(ball(0.02, 0.78, 0.055, 0.13), EYE); add(ball(0.02, 0.78, -0.055, 0.13), EYE);
  if (k === "wizard") {
    add(cyl(0.27, 0.27, 0.022, 9, 0.85), m.hood);              // broad brim, tall pointed hat
    add(cone(0.14, 0.5, 7, 0.86).rotateX(-0.12), m.hood);
    add(beard(0.42, 0.13), 0xe8e6e0);
    add(ball(0.13, 0.76, 0, -0.04), 0xd8d6d0);                 // long grey hair behind
  } else if (k === "dwarf") {
    if (m.helm) { add(ball(0.155, 0.8, 0, -0.01).scale(1, 0.85, 1), STEEL); add(cone(0.03, 0.1, 4, 0.9), STEEL); }
    else {
      add(cone(0.165, 0.34, 7, 0.78), m.hood);                   // the hood, its long point and tassel
      add(new THREE.ConeGeometry(0.05, 0.28, 5).translate(0, 0.14, 0).rotateX(-0.9).translate(0, 1.0, -0.03), m.hood);   // (leaning back from the crown)
      add(ball(0.04, 1.17, 0, -0.25), m.tassel ?? 0xf0e6c8);
    }
    add(beard(0.44, 0.14), m.beard ?? 0x7a5a3a);
    add(ball(0.05, 0.75, 0, 0.14), 0xd89a7a);                  // the nose
  } else if (k === "hobbit") {
    add(ball(0.15, 0.82, 0, -0.02), m.hood);                   // curly brown hair, no hat
    add(ball(0.07, 0.78, 0.13, -0.01), m.hood); add(ball(0.07, 0.78, -0.13, -0.01), m.hood);
    add(ball(0.06, 0.88, 0.05, 0.07), m.hood); add(ball(0.06, 0.89, -0.06, 0.05), m.hood);
  } else if (k === "elf") {
    add(ball(0.15, 0.8, 0, -0.03), m.hood);                    // long hair down the back
    add(box(0.2, 0.34, 0.06, 0, 0.5, -0.1), m.hood);
    add(cone(0.03, 0.08, 4, 0).rotateZ(-1.2).translate(0.16, 0.78, -0.02), SKIN); add(cone(0.03, 0.08, 4, 0).rotateZ(1.2).translate(-0.16, 0.78, -0.02), SKIN);
  } else if (k === "ranger") {                                 // hood up over dark hair
    add(ball(0.17, 0.8, 0, -0.04), m.cloak);
    add(cone(0.06, 0.2, 5, 0).rotateX(-2.2).translate(0, 0.88, -0.17), m.cloak);
    add(beard(0.1, 0.1, 0.71), m.hair ?? 0x2a2018);            // a short dark beard
  } else {                                                     // a man: hair, a helm or a crown
    add(ball(0.15, 0.81, 0, -0.03), m.hair ?? m.hood);
    if (m.crown) add(cyl(0.15, 0.15, 0.05, 8, 0.86), 0xd9b84a);
  }
  // what each carries
  if (has("staff")) { add(cyl(0.017, 0.022, 1.2, 5, 0).translate(0.24, 0, 0.06), m.staff ?? WOOD); add(ball(0.04, 1.2, 0.24, 0.06), m.staff ?? 0x8a6a3a); }
  if (has("sword")) {
    add(box(0.035, 0.42, 0.02, 0, 0, 0).rotateZ(0.35).translate(-0.19, 0.1, 0.02), STEEL);
    add(box(0.12, 0.025, 0.03, 0, 0, 0).rotateZ(0.35).translate(-0.12, 0.47, 0.02), 0x8a6a3a);
  }
  if (has("sting")) add(box(0.03, 0.22, 0.015, 0, 0, 0).rotateZ(0.4).translate(-0.17, 0.18, 0.04), 0xd8e4f0);
  if (has("shield")) {
    add(new THREE.CylinderGeometry(0.2, 0.2, 0.03, 9).rotateX(Math.PI / 2).translate(0, 0.48, -0.2), m.shield ?? 0x7a2a22);
    add(ball(0.045, 0.48, 0, -0.23), STEEL);
  }
  if (has("horn")) add(cone(0.05, 0.2, 5, 0).rotateZ(-1.9).translate(0.2, 0.44, 0.06), 0xe8e0c8);
  if (has("bow")) {
    for (let i = 0; i < 4; i++) {                              // a long bow on the back, bent in four
      const a0 = -0.7 + i * 0.35, a1 = a0 + 0.35, r = 0.5;
      const x0 = Math.sin(a0) * r, y0 = Math.cos(a0) * r, x1 = Math.sin(a1) * r, y1 = Math.cos(a1) * r;
      const len = Math.hypot(x1 - x0, y1 - y0);
      add(new THREE.CylinderGeometry(0.014, 0.014, len, 4).rotateZ(-Math.atan2(x1 - x0, y1 - y0)).translate((x0 + x1) / 2 * 0.9, 0.05 + (y0 + y1) / 2, -0.19), 0x9a7a4a);
    }
    add(cyl(0.045, 0.04, 0.3, 6, 0).rotateZ(-0.35).translate(0.08, 0.38, -0.2), 0x7a5a3a);   // the quiver, white fletching
    add(ball(0.05, 0.72, 0.17, -0.2), 0xf0ece0);
  }
  if (has("axe")) {
    add(cyl(0.017, 0.017, 0.55, 4, 0).translate(0.21, 0.08, 0.08), WOOD);
    add(box(0.16, 0.12, 0.025, 0.25, 0.52, 0.08), STEEL);
  }
  if (has("spear")) { add(cyl(0.014, 0.014, 1.3, 4, 0).translate(0.22, 0, 0.06), WOOD); add(cone(0.035, 0.14, 4, 1.3).translate(0.22, 0, 0.06), STEEL); }
  if (has("pack")) {                                           // Sam's pack, a blanket rolled on it, a pan hanging
    add(box(0.26, 0.28, 0.15, 0, 0.3, -0.22), 0x8a6a42);
    add(cyl(0.06, 0.06, 0.3, 6, 0).rotateZ(Math.PI / 2).translate(0.15, 0.62, -0.22), 0x9a3a2a);
    add(new THREE.CylinderGeometry(0.08, 0.08, 0.02, 8).rotateX(Math.PI / 2).translate(0.14, 0.38, -0.3), 0x2a2a2a);
  }
  const g = mergeGeometries(P);
  // dwarves short and broad, hobbits small, elves tall (Bombur fat)
  const s = { dwarf: [m.fat ? 1.45 : 1.15, 0.78], hobbit: [0.85, 0.6], elf: [0.92, 1.06], wizard: [1, 1.02] }[k] || [1, 1];
  const t = m.tall || 1;                                                       // (a lord taller than his people, a Vala than any)
  return scaled(g, s[0] * (1 + (t - 1) * 0.6), s[1] * t, s[0] * (1 + (t - 1) * 0.6));
}
/** A horse or pony (+Z ahead), 1 unit = a man's height. */
export function horseGeometry(col = 0x6a4a30, pony = false) {
  const P = [part(new THREE.BoxGeometry(0.34, 0.36, 0.95).translate(0, 0.78, 0), col),
    part(new THREE.BoxGeometry(0.2, 0.42, 0.24).rotateX(-0.6).translate(0, 1.05, 0.52), col),
    part(new THREE.BoxGeometry(0.17, 0.17, 0.36).translate(0, 1.22, 0.72), col),
    part(new THREE.BoxGeometry(0.08, 0.3, 0.1).rotateX(0.5).translate(0, 0.72, -0.55), 0x2a2018)];
  // (the legs at a trot: each forefoot with the hind foot across from it)
  for (const [x, z] of [[-0.12, 0.36], [0.12, 0.36], [-0.12, -0.36], [0.12, -0.36]]) limb((x < 0) === (z > 0) ? 0.5 : -0.5, 0.62,
    () => P.push(part(new THREE.BoxGeometry(0.09, 0.62, 0.09).translate(x, 0.31, z), col)));
  const g = mergeGeometries(P);
  return pony ? scaled(g, 0.75, 0.7, 0.75) : g;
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
export const SCALE = 0.09;           // km per figure unit: a man ~90 m, to read among the miniatures from a mile off
const GAP = { walk: 0.14, ride: 0.22, boat: 0.32, sail: 0.36, ship: 0.42, barrels: 0.09, eagles: 0.65 };
const SEA = 0.02;                    // the height a hull rides at on the open sea (the sea lies at 0)
const afloat = (by) => by === "isle" || by === "sail" || by === "ship";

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
  const mat = new THREE.MeshPhysicalNodeMaterial({ vertexColors: true, flatShading: true, roughness: 0.8, specularIntensity: 0.3, side: THREE.DoubleSide });
  // Walking: each leg and arm turned about its hip or shoulder (the parts' `swing`), by its own figure's step (set on
  // the mesh as it is placed: userData.step, the phase, and userData.walk, 0 standing .. 1 going). Horses trot so.
  {
    const step = uniform(0).onObjectUpdate(({ object }) => object.userData.step ?? 0);
    const going = uniform(0).onObjectUpdate(({ object }) => object.userData.walk ?? 0);
    const sw = attribute("swing", "vec2"), g = positionGeometry;
    const a = sin(step).mul(sw.x).mul(going), ca = cos(a), sa = sin(a), dy = g.y.sub(sw.y);
    mat.positionNode = vec3(g.x, sw.y.add(dy.mul(ca)).sub(g.z.mul(sa)), dy.mul(sa).add(g.z.mul(ca)));
  }
  const geoCache = new Map();
  const still = (g) => {                                       // (a thing that does not walk: no swing)
    if (g?.isBufferGeometry && !g.attributes.swing) g.setAttribute("swing", new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
    else if (g && !g.isBufferGeometry) Object.values(g).forEach(still);
    return g;
  };
  const geo = (key, make) => { if (!geoCache.has(key)) geoCache.set(key, still(make())); return geoCache.get(key); };
  let members = [], who = "", by = "";
  function build(company, mode) {
    if (company === who && mode === by && members.length) return;
    for (const m of members) group.remove(m.obj);
    members = [];
    who = ""; by = mode;                                      // (who is set once the band is built: a failed build is retried)
    const list = COMPANIES[company] || COMPANIES.hobbits;
    // eagles: a few great birds, each bearing some of the company
    const count = mode === "eagles" ? Math.min(6, Math.max(3, Math.ceil(list.length / 3))) : mode === "boat" || mode === "sail" || mode === "ship" ? Math.ceil(list.length / 3)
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
          const r = new THREE.Mesh(geo(`w:${JSON.stringify(rider)}`, () => walkerGeometry(rider)), mat);
          r.position.set(0, 0.12, 0.15);
          r.scale.setScalar(0.45);
          obj.add(r);
        }
      } else if (mode === "isle") {                            // the whole host on the one island, standing about its green
        obj.add(obj.userData.isle = new THREE.Mesh(geo("isle", isleGeometry), mat));
        list.forEach((m, j) => {
          const f = new THREE.Mesh(geo(`w:${JSON.stringify(m)}`, () => walkerGeometry(m)), mat);
          const a = j * 2.4, r = 0.5 + 0.48 * Math.sqrt(j);
          f.position.set(Math.cos(a) * r - 0.3, ISLE_TOP, Math.sin(a) * r + 0.9);
          obj.add(f);
        });
      } else if (mode === "ship") {                            // a tall ship of Númenor, three aboard it
        const hull = new THREE.Mesh(geo("ship", () => shipGeometry("ship").toNonIndexed()), mat);
        hull.scale.setScalar(3.2);
        obj.add(hull);
        list.slice(k * 3, k * 3 + 3).forEach((m, j) => {
          const f = new THREE.Mesh(geo(`w:${JSON.stringify(m)}`, () => walkerGeometry(m)), mat);
          f.scale.setScalar(0.6); f.position.set(0, 0.26, 0.8 - j * 0.75);
          obj.add(f);
        });
      } else if (mode === "boat" || mode === "sail") {
        obj.add(new THREE.Mesh(mode === "sail" ? geo("swan-ship", swanShipGeometry) : geo("boat", boatGeometry), mat));
        list.slice(k * 3, k * 3 + 3).forEach((m, j) => {
          const f = new THREE.Mesh(geo(`w:${JSON.stringify(m)}`, () => walkerGeometry(m)), mat);
          f.scale.setScalar(0.7); f.position.set(0, mode === "sail" ? 0.3 : 0.05, 0.6 - j * 0.6);
          obj.add(f);
        });
      } else if (mode === "barrels") {
        obj.add(new THREE.Mesh(geo("barrel", barrelGeometry), mat));
      } else {
        const m = list[k];
        const fig = new THREE.Mesh(geo(`w:${JSON.stringify(m)}`, () => walkerGeometry(m)), mat);
        if (m.mount && mode === "walk") {                      // one rider before a host on foot: Oromë on Nahar
          const hs = 1 + ((m.tall || 1) - 1) * 0.7;
          const horse = new THREE.Mesh(geo(`horse:${m.mount}`, () => horseGeometry(m.mount)), mat);
          horse.scale.setScalar(hs);
          obj.add(horse);
          fig.position.set(0, 0.82 * hs, -0.05);
          fig.scale.setScalar(0.85);
        } else if (mode === "ride" && m.kind !== "ent" && m.kind !== "gollum" && m.kind !== "hound") {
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
      members.push({ obj, wings, k, m: mode === "eagles" ? null : mode === "walk" || mode === "ride" || mode === "wild" ? list[k] : null });
    }
    who = company;
  }
  /** Place the band along a path: `at(s)` gives [x, z] at s km; the leader at s. */
  // `grow`: zoomed out, the band grows into a token that can still be seen (as the miniatures do), spaced to match
  // `opt.under`: [from, to] stretches (km, as s) under the earth, where a figure is out of sight; `opt.span`: the
  // stretch the present way of going covers (the Eagles' flight rises and falls over it)
  function place(at, s, L, t, moving, grow = 1, opt = {}) {
    const gap = (GAP[by] || 0.11) * grow;
    const air = by === "eagles";
    const [a0, a1] = opt.span || [0, L];
    for (const m of members) {
      const one = by === "boat" || by === "isle" || by === "sail" || by === "ship";      // (in single file)
      const row = Math.floor(m.k / 2), side = by === "eagles" ? ((m.k % 3) - 1) * 1.1 : by === "sail" || by === "ship" ? (m.k % 2 ? 0.16 : -0.16) : one ? 0 : (m.k % 2 ? 0.06 : -0.06);
      const sk = s - (row + 0.5) * gap * (one || by === "eagles" ? 2 : 1);
      m.obj.visible = !(opt.under || []).some(([u0, u1]) => sk > u0 + 0.05 && sk < u1 - 0.05);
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
        y = SEA + (by === "sail" || by === "ship" ? Math.sin(t * 1.5 + m.k) * 0.006 : 0);
      }
      else if (air) {
        const u = Math.min(1, Math.max(0, (sk - a0) / Math.max(a1 - a0, 1e-6)));
        y = Math.max(y, ...[0.25, 0.5, 0.75].map((f) => atlas.heightAt(...at(a0 + (a1 - a0) * f)))) * 0.6 + y * 0.4 + 2.6 * Math.sin(Math.PI * u) + 0.4;
      } else {
        y = Math.max(y, atlas.heightAt(x, z) + roadUniforms.lift.value);   // (on a road's surface, lifted over the relief)
        if (moving) y += Math.abs(Math.sin(t * (by === "ride" ? 9 : 7) + m.k * 1.3)) * 0.006;
      }
      m.obj.position.set(x, y, z);
      // (the step: legs and arms swinging on foot, the horses' legs at a trot; a rider's legs still)
      const pace = by === "ride" ? 9 : 7, goes = moving && (by === "walk" || by === "wild" || by === "ride") ? 1 : 0;
      for (const c of m.obj.children) {
        const u = c.userData, legs = !(by === "ride" || (m.m?.mount && by === "walk")) || c === m.obj.children[0] && m.obj.children.length > 1;
        u.walk = (u.walk ?? 0) + ((legs ? goes : 0) - (u.walk ?? 0)) * 0.15;
        if (u.walk > 0.001) u.step = t * pace + m.k * 1.3;
      }
      m.obj.scale.setScalar(SCALE * (by === "eagles" ? 2.6 : 1) * grow);
      m.obj.rotation.set(0, Math.atan2(hx, hz), 0);
      if (m.wings) { const f = Math.sin(t * 3.2 + m.k) * 0.45; m.wings[0].rotation.z = f; m.wings[1].rotation.z = -f; }
    }
  }
  // A figure's name, only when it is tapped or clicked (Gandalf, Bilbo, Thorin...): over its head as the band goes,
  // for a few seconds. Never all of them at once.
  const tagBox = document.createElement("div");
  tagBox.className = "company-tags";
  document.body.append(tagBox);
  const v = new THREE.Vector3();
  const SHOW_MS = 4000;
  let picked = null, pickedAt = 0;
  const headAt = (q, out) => {
    const h = { hobbit: 0.72, dwarf: 0.92, ent: 2.8, gollum: 0.55, hound: 1.0 }[q.m.kind] ?? 1.25;
    return out.copy(q.obj.position).setY(q.obj.position.y + h * q.obj.scale.y * (q.obj.children.length > 1 ? 1.4 : 1));
  };
  /** A tap at (x, y) px: the named figure nearest it, within a finger's width of its body, shows its name. */
  function pick(camera, x, y) {
    let best = null, bd = 34;
    for (const q of members) {
      if (!q.m?.name || !q.obj.visible) continue;
      for (const f of [0.35, 0.8]) {                          // (its middle or its head)
        headAt(q, v);
        v.y = q.obj.position.y + (v.y - q.obj.position.y) * f;
        v.project(camera);
        if (v.z > 1) continue;
        const d = Math.hypot((v.x + 1) / 2 * innerWidth - x, (1 - v.y) / 2 * innerHeight - y);
        if (d < bd) { bd = d; best = q; }
      }
    }
    picked = best; pickedAt = performance.now();
    return !!best;
  }
  function tags(camera, on) {
    if (picked && (!members.includes(picked) || performance.now() - pickedAt > SHOW_MS)) picked = null;
    const list = on && picked?.obj.visible ? [picked] : [];
    while (tagBox.children.length < list.length) tagBox.append(document.createElement("span"));
    [...tagBox.children].forEach((el, i) => {
      const q = list[i];
      if (!q) { el.hidden = true; return; }
      headAt(q, v).project(camera);
      if (v.z > 1 || Math.abs(v.x) > 1.1 || Math.abs(v.y) > 1.1) { el.hidden = true; return; }
      el.hidden = false;
      const name = t(q.m.name);
      if (el.textContent !== name) el.textContent = name;
      el.style.transform = `translate(${((v.x + 1) / 2 * innerWidth).toFixed(1)}px, ${((1 - v.y) / 2 * innerHeight).toFixed(1)}px) translate(-50%, -100%)`;
    });
  }
  /** One of the band by name (Frodo, Aragorn...), or null. */
  const member = (name) => members.find((q) => q.m?.name === name)?.obj || null;
  /** A figure of its own, outside the band (the scenes' Ringwraiths, Ents): `m` as the companies' (see M). */
  const figure = (m) => {
    const f = new THREE.Mesh(geo(`w:${JSON.stringify(m)}`, () => walkerGeometry(m)), mat);
    f.castShadow = true;
    return f;
  };
  return { group, build, place, tags, pick, member, figure, ground: groundAt, get members() { return members; }, get by() { return by; },
    clear() { for (const m of members) group.remove(m.obj); members = []; who = ""; by = ""; tags(null, false); } };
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
    const after = l.parts?.findLast((p) => p.who)?.who;    // (the company as it comes out of a leg in parts, for the legs after)
    const plan = { by: l.parts ? l.parts[0].by || "walk" : l.by || J.by || "walk", who, via: l.via || [], parts: l.parts || null };
    if (after) who = after;
    return plan;
  });
}
