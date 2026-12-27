// Campaign-map settlements: a hand-crafted hero piece where one exists for the
// place, otherwise the town kit of the place's culture, scaled up as miniatures.
import * as THREE from "three/webgpu";
import { compactGeometry, sharedLoader } from "./gltf-shared.js";
import { fetchBuffer, forgetBuffer } from "../packed.js";
import { SCALE, heroScale } from "./heroes.js";
import { placePriority, noModel } from "./heroes.js";
import { positionGeometry, positionWorld, normalGeometry, texture, attribute, materialColor, materialRoughness, color,
  uniform, reference, vec2, vec3, vec4, abs, pow, smoothstep, step, mix, float, select, materialNormal, transformNormalToView, normalize,
  mx_noise_float, time, textureLoad, ivec2, normalWorld, cameraPosition, positionView, hash, floor, sin } from "three/tsl";
import { shine, shineOn, starLift, glowUniforms } from "./tree-shine.js";
import { quality, tier } from "./quality.js";
import { flowWaves, waterColour, grazing } from "./water-look.js";
import { lampUniforms } from "./night-lights.js";
import { nightUniforms, treesLight } from "./sky-cycle.js";
import { snowAtWorld } from "./weather.js";

// Landforms are scaled like the terrain (about 1.6x across, 7.5x up) rather than as miniatures.
// Mount Doom at the text's height: some 4,500 ft above the plain (RotK VI-3), at the land's 9x relief (modelled so); its base broad.
const SCALE_OVERRIDE = { "place/mount-doom": [0.0019, 0.0019, 0.0019],
  // Thangorodrim, the highest towers of the world (Silm ch. 13), at the map's 5,000 m and 9x relief; drawn 4.5x as
  // broad as life so the three towers and Angband's gates at their foot read from afar.
  "place/thangorodrim": [0.0045, 0.009, 0.0045],
  // the Meneltarma, 3,000 ft above the plain (NoME XIII), at the map's 9x relief: modelled a ninth as broad as life
  "place/meneltarma": [0.009, 0.009, 0.009] };
// Heroes set into a slope: lowered (scene units) so the back sinks into the mountain and
// the front terrace meets the falling ground instead of overhanging it.
// Pieces that are mostly landform (a hill, a cliff, a cave mouth): from afar they grow less
// and are never stretched upward, or they turn into mushrooms. Towers and cities grow freely.
const LANDFORM = new Set(["relief/barrow-downs", "relief/amon-din", "relief/eilenach", "relief/nardol", "relief/erelas", "relief/min-rimmon",
  "relief/calenhad", "relief/halifirien", "place/bree", "place/weathertop", "place/hobbiton", "place/carrock", "place/ravenhill",
  "place/erech", "place/stone-trolls", "place/front-porch", "place/front-gate", "place/elvenking-halls",
  "place/dunharrow", "place/rauros", "place/fornost", "place/helms-deep", "place/amon-hen", "place/caras-galadhon",
  // woodland pieces (Treebeard's hill, Mirkwood's spiders, Old Man Willow): grown twelvefold from afar their trees
  // stood as giant crowns among the forest's own tokens
  "place/fangorn", "place/mirkwood", "place/old-forest", "place/hirilorn",
  "place/menegroth", "place/nargothrond",
  // (hills and mountain faces: Himring, Amon Rûdh, the Tower of the Well's cliff, the Dwarves' mountainsides)
  "place/himring", "place/bar-en-danwedh", "place/barad-eithel", "place/belegost", "place/nogrod",
  "place/eithel-ivrin", "place/falls-of-sirion", "place/gates-of-sirion", "place/haudh-en-arwen", "place/amon-ethir",
  "place/meneltarma"]);
// Raised (scene units) where the piece's floor would otherwise sit just under the levelled ground
// (Isengard's paved ring showed the map's forest through it).
// Fornost's down is raised in the terrain (landforms.js): the piece's own 70 m hill is dropped, and the ruins
// are lowered by it, onto the terrain's crown.
// (Bree: the terrain's hill, heroes.js OVER_PAD, stands 0.13 km at the piece's centre; the piece sits on the pad below it)
const Y_OFFSET = { "place/romenna": -0.04, "place/bree": -0.11, "place/fornost": -1.24, "place/isengard": 0.05, "place/west-gate": 0.06, "place/old-ford": 0.12, "place/argonath": 0.14, "place/front-porch": 0.08, "place/front-gate": 0.13, "place/iron-hills": 0.05 };   // rocks and piers stand out of the map's river ribbon
// Pieces whose low parts (below LAKE_CUT_Y model metres) give way to the map's own lake, and whose
// gorge below the falls (past LAKE_CUT_BELOW_Z) gives way to the map's river.
const LAKE_CUT = new Set(["place/rauros"]);
const LAKE_CUT_Y = 52.0;
const LAKE_CUT_BELOW_Z = 70.0;
// Lawn height (model metres) below which a piece's flat grass gives way to the map (default 12).
const LAWN_Y = { "place/cuivienen": 3, "place/weathertop": 1.0, "place/pelargir": 2.5, "place/three-farthing-stone": 1.2, "place/fornost": 80, "place/bree": 80, "place/brandy-hall": 4, "place/crickhollow": 4, "place/bywater": 4, "place/fords-of-isen": 3.2, "place/ford-of-bruinen": 3.6, "place/caras-galadhon": 54, "place/rauros": 95, "place/gondolin": 3, "place/menegroth": 8, "place/nargothrond": 8, "place/carrock": 20, "place/front-gate": 3, "place/dunharrow": 16, "place/elvenking-halls": 8 };
// Grass and heath tinted toward the land around a piece (Fornost stands on the green North Downs).
const TINT = { "place/fornost": [0.92, 0.98, 0.62], "place/weathertop": [0.74, 0.84, 0.62], "place/east-gate": [0.66, 0.74, 0.6],
  "place/umbar": [2.4, 0.95, 2.2],   // (its ground the sand of the desert about the firth)
  // the Shire's pieces toward the green of its farmland (their lawns read lime against the fields)
  ...Object.fromEntries(["hobbiton", "bywater", "great-smials", "tuckborough", "brandy-hall",
    "crickhollow", "bucklebury-ferry", "three-farthing-stone", "greenfields"].map((k) => [`place/${k}`, [0.9, 0.94, 0.72]])) };   // (the Dimrill Dale's turf as dark as the map's mountain grass)
// Pieces whose flat low ground of every material gives way (a shelf or plinth the map's land should
// carry instead): Minas Morgul's dark rock disc.
const GROUND_ALL = new Set(["place/isenmouthe", "place/fornost", "place/bree", "place/pelargir"]);   // (Fornost, Bree: their grass down, the terrain carries the hill)
const PAINT_STAYS = new Set(["place/bree", "place/pelargir"]);
// Pieces whose own water always gives way: the map's river runs through them instead.
const HIDE_WATER = new Set(["place/umbar", "place/carrock", "place/elvenking-halls",
  "place/eglarest", "place/brithombar", "place/barad-nimras", "place/vinyamar",   // (the Falas: the map's own sea)
  "place/eithel-ivrin", "place/sarn-athrad", "place/brithiach",   // (Ivrin's pool: the map's lake; the fords: its rivers)
  "place/romenna", "place/andunie", "place/eldalonde", "place/calmindon", "place/nindamos", "place/vinyalonde",   // (Númenor's havens: the map's sea)
  "place/alqualonde", "place/doom-of-mandos", "place/halls-of-nienna",   // (Aman's shores: the map's sea)
  "place/hobbiton", "place/last-bridge", "place/brandywine-bridge", "place/ford-of-bruinen", "place/bucklebury-ferry", "place/iant-iaur", "place/tharbad"]);   // bridges and fords: the map's river
// Pieces whose pale blue-white sheets are falling water (and near-white flats below them churning foam):
// Rauros's broad cascade (FR II-9), the curtain before Henneth Annun (TT IV-5), Rivendell's falls (FR II-1).
const FALLS = new Set(["place/rauros", "place/henneth-annun", "place/rivendell", "place/cuivienen",
  "place/eithel-ivrin", "place/falls-of-sirion", "place/gates-of-sirion"]);   // (Cuiviénen: water falling over stone, Silm ch. 3)
// Pieces kept only within this radius (model metres) of their centre: the rest (a pool and its banks
// drawn as a square) is the map's to draw. The Carrock stands alone in the map's Anduin.
const CORE_ONLY = { "place/carrock": 215, "place/ravenhill": 104 };
// Which way a hero's front (+Z) faces, as a compass bearing (180 = south).
const FACING = { "place/rivendell": 239,   // its valley along the Bruinen, flowing west-south-west (FR II-1)
  "place/thangorodrim": 180,   // Angband's gates look south over Ard-galen toward the leaguer of the Noldor (Silm ch. 13)
  "place/cirith-ungol": 90,   // the tower looks east into Mordor, its back to the cleft (TT IV-10)
  "place/durthang": 225,   // the gate looks down into Udun, the crag's back in the mountainside (RotK VI-2)
  "place/fangorn": 180,   // Treebeard on his hill-shelf, facing the way the hobbits came
  "relief/eagles-eyrie": 90,   // the shelf looks east, far over the lands below (Hobbit ch. 7)
  "place/tuckborough": 180,   // the Great Smials' face looks south over its lawn
  "place/michel-delving": 180,   // the downs behind the town to the north, the East Road through it, the fair below
  "place/hobbiton": 197,   // Bag End looks south-south-west over the Water, its mill and bridge on the map's river (FR I-1)
  "place/mount-doom": 158,   // the Sammath Naur's door (the model's +X) in the eastern side, toward Barad-dur (RotK VI-3)
  "place/barad-dur": 248, "place/barad-dur-ruins": 248,   // its gates and causeway toward Mount Doom, where Sauron's Road leaves (RotK VI-3)
  "place/minas-tirith": 90, "place/helms-deep": 0, "place/edoras": 15,   // (the gate and the barrow-lined way toward the plain, the mountains behind: TT III-6)
  "place/isengard": 175.5,   // (its arch on the road that comes up the vale)
  "place/linhir": 270, "place/grey-havens": 270, "place/dol-amroth": 200, "place/lake-town": 180, "place/moria": 270, "place/west-gate": 270, "place/argonath": 350, "place/front-gate": 180,
  "place/dale": 162, "place/dale-ruins": 162, "place/ravenhill": 180,
  "place/osgiliath-ruins": 174, "place/osgiliath": 174,   // the river along the model's Z: the Anduin flows south-by-east here
  "place/dunharrow": 90, "place/erech": 180,   // (Dunharrow looks east over Harrowdale from the mountains' lap)
  "place/cair-andros": 113, "place/rauros": 156, "place/minas-morgul": 287, "place/morannon": 343,   // out of its pass over the Dagorlad (TT IV-3)
  "place/bree": 270,   // Bree on the western side of its hill (FR I-9)
  "place/front-porch": 180,
  "place/tharbad": 159,   // the bridge (the model's Z) along the Greenway where it crosses the Greyflood
  "place/annuminas": 10, "place/umbar": 28, "place/iron-hills": 180,
  // the new pieces: the Cross-roads' roads along the map's axes; Henneth Annun's window and the towers look west;
  // bridges and fords span their rivers (the river along the model's Z, flowing as the map's does there)
  "place/cross-roads": 180, "place/henneth-annun": 270, "place/white-towers": 270, "place/east-gate": 90,
  "place/fords-of-isen": 193, "place/last-bridge": 182, "place/brandywine-bridge": 182,
  "place/ford-of-bruinen": 230, "place/shelobs-lair": 270, "place/field-of-cormallen": 200, "place/rhosgobel": 270,
  "place/bucklebury-ferry": 184, "place/old-ford": 183, "place/forsaken-inn": 180, "place/three-farthing-stone": 181,
  "place/back-door": 212, "place/beorns-hall": 180, "place/greenfields": 180, "place/isenmouthe": 0,
  "place/harlond": 190,   // the quays on the Anduin's bend, the water to the south
  // the Rammas Echor's gates: their wall along the map's own (walls.js), the front outward from the city (RotK V-1)
  "place/forannest": 333, "place/causeway-forts": 75,
  "place/pelargir": 92,   // the quays along the Anduin, below the Sirith's mouth (RotK V-9)
  "place/fornost": 180,   // its gate toward the road from the south
  "place/brandy-hall": 270, "place/crickhollow": 200, "place/bywater": 24,   // Bywater's Pool on the Water, to its north   // Brandy Hall looks west over the Brandywine (FR I-5)
  "place/elvenking-halls": 0,   // the gates look north across the Forest River (Hobbit ch. 9)
  "place/tol-sirion": 180,   // the isle along Sirion, flowing south through the Pass; its tower at the north end (Silm ch. 14)
  "place/iant-iaur": 194,   // the bridge across the Esgalduin, flowing south-south-west out of Dorthonion
  "place/hirilorn": 180,
  "place/gondolin": 225,
  "place/menegroth": 330,   // the gates and the bridge north-north-west across the Esgalduin, toward Neldoreth
  // the First Age's realms: the havens, the cape tower and Vinyamar to the sea; the fortresses' and the Dwarves' gates
  // toward the low ground; the Edain's gates toward their roads
  "place/eglarest": 175, "place/brithombar": 275, "place/barad-nimras": 205, "place/vinyamar": 290, "place/himring": 180,
  "place/barad-eithel": 105, "place/belegost": 120, "place/nogrod": 90, "place/bar-en-danwedh": 120,
  "place/house-of-hador": 270, "place/haladin": 210, "place/ladros": 60,
  // (rivers along the pieces' +Z, downstream: set to the map's river's course there)
  "place/sarn-athrad": 189, "place/brithiach": 167, "place/falls-of-sirion": 157, "place/gates-of-sirion": 176,
  "place/eithel-ivrin": 180, "place/amon-ethir": 270, "place/haudh-en-arwen": 180,
  "area/leaguer-angband": 4, "area/leaguer-fingolfin": 48, "area/leaguer-dorthonion": 320,   // (toward Thangorodrim)
  "place/nargothrond": 77.5,   // the doors look east over the Narog (Silm ch. 13)
  // the Second Age: the Meneltarma's road climbs from the south; Armenelos's gates east and west on its high street;
  // the havens open to their water (Rómenna's firth east, Andúnië's bay and Eldalondë's bight west, Nindamos's shore
  // south); Vinyalondë's quays along the Gwathló, flowing south-west to the sea (UT)
  "place/meneltarma": 180, "place/armenelos": 180, "place/romenna": 9, "place/andunie": 300, "place/eldalonde": 270,
  "place/calmindon": 90, "place/nindamos": 150, "place/ondosto": 216, "place/oromet": 270, "place/tower-of-meneldur": 180,
  "place/emerie": 180, "place/hyarastorni": 180, "place/vinyalonde": 209,
  "place/ost-in-edhil": 90,
  // the elven havens' quays toward their water (measured on the coast where TO_SHORE sets them)
  "place/forlond": 138, "place/harlond-lindon": 27, "place/havens-of-sirion": 180, "place/avallone": 122,
  // the Years of the Trees. Valmar's golden gate looks west to Ezellohar (Silm: Of the Beginning of Days), Telperion
  // then stands west on the mound and Laurelin east; Ilmarin looks east over the world from Taniquetil; the Halls of
  // Mandos open inland and Nienna's windows look out west over the Outer Sea (Valaquenta); Tirion's stair and
  // Alqualondë's harbour toward the Bay of Eldamar; Formenos looks south to Valinor; the house of Ingwë west to the
  // Trees; Ungoliant's cleft opens east from the Pelóri's feet; the rock of the Doom above Araman's shore.
  "place/valmar": 270, "place/two-trees": 180, "place/mahanaxar": 90, "place/ilmarin": 90, "place/mansions-of-aule": 180,
  "place/lorellin": 180, "place/halls-of-mandos": 90, "place/halls-of-nienna": 270, "place/tirion": 90,
  "place/alqualonde": 120, "place/formenos": 180, "place/house-of-ingwe": 270, "place/white-tree-of-eressea": 180,
  "place/ungoliants-ravine": 90, "place/doom-of-mandos": 100,
  // the Elder Days of Middle-earth: Cuiviénen's bay opens west on the Sea of Helcar, the cliff and its fall in the east
  // (NoME); Utumno's broken gate looks south, the Iron Mountains at its back (Silm ch. 3)
  "place/cuivienen": 270, "place/utumno": 180, "place/angband": 180 };   // its gate and the highroad east toward the West-gate of Moria (Silm, Of the Rings of Power)   // the doors look east over the Narog (Silm ch. 13)   // the stair and gate toward the south-west, where the Orfalch Echor comes in (UT Tuor)

// Every number that differs between pieces or materials is read at draw time from the mesh being drawn (its
// userData.ac, set by pieceValues), never baked into the node graph: one graph then serves every piece of a kind.
// three.js builds a material's shader from its nodes, and nodes made apart never match even when alike (each counts
// its own id in the cache key), so 251 piece materials made with their own nodes were 251 shader builds, several
// seconds of the map's opening; shared graphs and shared materials (edgeFaded) make it a handful.
const refUserData = (() => {
  const made = new Map();
  return (key, type = "float") => {
    if (!made.has(key)) made.set(key, reference(`userData.ac.${key}`, type));
    return made.get(key);
  };
})();

/** The numbers a piece's mesh carries for its material's graph (model metres; flags 0 or 1). */
function pieceValues(src, box, id) {
  const name = src.name || "";
  const isPaint = /paint/.test(name) ? 1 : 0, isWater = /water/.test(name) ? 1 : 0;
  const brg = THREE.MathUtils.degToRad(FACING[id] ?? 180);
  // (Bree and Pelargir have no ground in paint: theirs is windows, doors and timbering, which stay)
  const hard = /stone|white|slate|timber|thatch|roof|sail/.test(name) || (PAINT_STAYS.has(id) && isPaint);
  const tint = new THREE.Vector3(1, 1, 1);
  // Pale rock reads as ice under the haze: a darker, warmer stone (the map's own rock is darker still).
  if (/rock_pale/.test(name)) tint.set(0.62, 0.565, 0.49);
  // White stone and the ruins' grey: well under white and a little warm, so their faces still read in full sun (at
  // full white the lit faces clipped to one flat white, and Minas Tirith, Pelargir or Osgiliath read as white blobs).
  // (warm: a wall in shade is lit by the blue sky alone, and a neutral white turned teal there)
  if (/white_stone|ruin_stone/.test(name)) tint.set(0.7, 0.625, 0.52);
  // Tirion's marble is drawn for the Trees' soft light; under the Sun (the map of all the Ages) a little under white, as above.
  if (/marble/.test(name) && !treesLight.on) tint.set(0.74, 0.715, 0.675);
  // Túna's slopes are painted in Valinor's meadow as the Years of the Trees draw it; the map of all the Ages draws its
  // ground lighter and yellower, and the hill takes that green there, so its foot shows no seam.
  if (/meadow/.test(name)) treesLight.on ? tint.set(1.2, 1.18, 1.0) : tint.set(1.5, 1.5, 1.15);
  // Slate takes the sky's blue twice, in its light and in its sheen: warmed, or every roof of Gondor reads as navy
  if (/slate/.test(name)) tint.set(1.3, 1.0, 0.74);
  // Thatch a straw gold, not a pale beige that whitened in the sun (Edoras, Bree, the Shire, Beorn's hall)
  if (/thatch/.test(name)) tint.set(0.8, 0.68, 0.5);
  if (/grass|heath|turf/.test(name) && TINT[id]) tint.multiply(new THREE.Vector3(...TINT[id]));
  return {
    hxP: box.max.x, hxN: -box.min.x, hzP: box.max.z, hzN: -box.min.z,
    noSnow: /water|glow|smoke|lava|eye/.test(name) ? 1 : 0,
    grassRim: /grass|turf/.test(name) ? 1 : 0,
    water: isWater, paint: isPaint, falls: FALLS.has(id) ? isPaint : 0,
    D: new THREE.Vector2(Math.sin(brg), -Math.cos(brg)), P: new THREE.Vector2(-Math.cos(brg), -Math.sin(brg)),
    tint,
    hideWater: HIDE_WATER.has(id) ? 1 : 0,
    groundMat: /grass|turf|ash/.test(name) || ((HIDE_WATER.has(id) || GROUND_ALL.has(id)) && !hard) ? 1 : 0,
    groundAll: GROUND_ALL.has(id) ? 1 : 0,
    lawnY: LAWN_Y[id] ?? (id ? 12.0 : 5.0),
    lowCut: id ? Math.min((LAWN_Y[id] ?? 12.0) * 0.4, 3.5) : 5.0,
    coreR: CORE_ONLY[id] ?? 1e6,
    lakeCut: LAKE_CUT.has(id) ? 1 : 0,
  };
}

/** The node graph of one kind of piece material (`kind`: "plain", "vc", "vc-water", "vc-paint" or "vc-glow"), made once. */
const graphs = new Map();
/** `M` (the merged pieces, see mergeHeroes): their numbers are read from its data texture, not the mesh's userData. */
function edgeGraph(kind, atlas, M = null) {
  const gkey = M ? kind + ":merged" : kind;
  if (graphs.has(gkey)) return graphs.get(gkey);
  const ref = M ? M.ref : refUserData;
  const vcol = kind !== "plain", wet = kind === "vc-water" || kind === "vc-paint";
  const G = {};
  const g = M ? M.g : positionGeometry.toVarying();          // instancing rewrites positionLocal: use the raw geometry
  // Each side has its own extent: plates need not be centred on the model's origin.
  const hx = select(g.x.greaterThan(0), ref("hxP"), ref("hxN"));
  const hz = select(g.z.greaterThan(0), ref("hzP"), ref("hzN"));
  const e = pow(pow(abs(g.x).div(hx), 4).add(pow(abs(g.z).div(hz), 4)), 0.25);   // 1 at a square or round rim
  const nearGround = float(1).sub(step(30.0, g.y));   // raised banks and plates too; tall walls stand above
  let op = mix(float(1), smoothstep(1.0, 0.9, e), nearGround);
  let noSnow = ref("noSnow"), water0 = float(0);
  if (vcol) {
    const uv = positionWorld.xz.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
    const coast = texture(atlas.sdfTex, uv).r.mul(255).sub(128).div(4);
    const mapWater = float(1).sub(smoothstep(-0.6, 0.2, coast));                // the map's lake or sea here
    const ny = normalGeometry.toVarying().y;
    const vc = attribute("color", "vec3");
    // Water: a material of its own (the Shadow's pieces), or paint in a blue vertex colour, lying flat.
    const blue = step(0.15, vc.z.sub(vc.x)).mul(step(vc.y.sub(0.02), vc.z)).mul(step(0.9, ny));
    const water = ref("water").max(blue.mul(ref("paint")));
    water0 = water;
    // The water moves as the map's rivers do: the current runs along the piece's +Z (most pieces lay their river
    // so), streaked and rippled, in the rivers' colour.
    const D = ref("D", "vec2"), P = ref("P", "vec2");
    const pw = positionWorld.xz;
    const fw = flowWaves(vec2(pw.dot(P), pw.dot(D)), 0.05, 0.6, { slope: true });
    let wc = waterColour(float(10)).mul(vec3(0.42, 0.48, 0.4));
    wc = mix(wc, wc.mul(1.5).add(0.025), smoothstep(0.2, 0.7, fw.h).mul(0.4));
    // Falling water: pale sheets, upright, in the pieces that have falls; streaks pouring down them.
    const fallsHere = ref("falls");
    const bw = vc.z.sub(vc.x);
    const sheet = step(0.05, bw).mul(step(bw, 0.2)).mul(step(0.74, vc.z)).mul(float(1).sub(step(0.8, abs(ny)))).mul(fallsHere);
    const along = pw.dot(P).add(pw.dot(D).mul(0.5));
    const pour = mx_noise_float(vec2(along.mul(55), positionWorld.y.add(time.mul(0.32)).mul(4.0))).mul(0.6)
      .add(mx_noise_float(vec2(along.mul(140), positionWorld.y.add(time.mul(0.45)).mul(11.0))).mul(0.4));
    const fallCol = mix(color(0x6f97a6), color(0xf2f7f8), smoothstep(-0.25, 0.45, pour));
    // Foam where the falls land: near-white flats and boulders of spray, churning.
    const churn = mx_noise_float(vec3(pw.mul(26), time.mul(0.9))).mul(0.6).add(mx_noise_float(vec3(pw.mul(70), time.mul(1.7))).mul(0.4));
    const foamy = step(0.88, vc.x).mul(step(vc.x.sub(0.005), vc.z)).mul(float(1).sub(sheet)).mul(fallsHere).mul(float(1).sub(step(70.0, g.y)));
    const foamCol = mix(color(0xcfdde2), color(0xffffff), smoothstep(-0.35, 0.3, churn));
    const wcol = wc.div(vc.max(0.05));                                             // vertex colours multiply in later
    const base = materialColor.mul(vec4(ref("tint", "vec3"), 1));
    G.colorNode = mix(mix(mix(base, vec4(wcol, 1), water), vec4(fallCol.div(vc.max(0.05)), 1), sheet), vec4(foamCol.div(vc.max(0.05)), 1), foamy);
    G.roughnessNode = mix(mix(mix(materialRoughness, float(0.16), water), float(0.5), sheet), float(0.95), foamy);
    noSnow = noSnow.add(water).add(sheet).add(foamy).min(1);
    if (wet) {                                              // (materialNormal keeps the paint's own normal map elsewhere)
      const nW = vec3(P.x, 0, P.y).mul(fw.n.x.negate()).add(vec3(D.x, 0, D.y).mul(fw.n.z)).add(vec3(0, fw.n.y, 0));
      const gz = grazing();
      G.normalNode = mix(mix(materialNormal, transformNormalToView(normalize(mix(nW, vec3(0, 1, 0), gz.mul(0.5)))), water),
        transformNormalToView(vec3(0, 1, 0)), foamy.mul(0.75));   // (foam soft, not cut crystal)
      G.specularIntensityNode = mix(float(1), mix(float(0.3), float(0.14), gz), water);
      G.specularColorNode = mix(vec3(1), vec3(0.78, 0.86, 0.94), water);
    }
    // (hidden only low down, where the map's own lake, sea or river lies: a stream or pool high on a piece's cliff stays)
    op = op.mul(float(1).sub(water.mul(mapWater.max(ref("hideWater").mul(float(1).sub(step(12.0, g.y)))))));
    // A river drawn straight across the piece fades out well before the plate's edge, handing over to the map's river.
    op = op.mul(mix(float(1), smoothstep(1.0, 0.6, e), water));
    // Lawns: flat (and the plates' upright edges), below the piece's lawn height.
    // (upright faces only at the piece's outer rim, where a plate's skirt hangs: hedges and green walls inside stay)
    const flatOrSkirt = step(0.93, ny).add(float(1).sub(step(0.35, ny)).mul(smoothstep(0.86, 0.96, e))).min(1);
    // (the flat test goes by whole triangles, and cut a hill's foot in a saw-tooth where flat and sloping faces meet;
    // the lowest band of ground goes whatever its slope, so the foot ends along a smooth contour instead)
    // (kit pieces, shared by many places, cut all their low ground along one smooth contour:
    // the knoll or the houses stand, and no disc of the kit's own grass lies on the map's fields)
    const lowCut = ref("lowCut");
    const lawn = flatOrSkirt.max(ref("groundAll")).mul(float(1).sub(step(ref("lawnY"), g.y)))
      .max(float(1).sub(smoothstep(lowCut, lowCut.add(2.0), g.y)).mul(step(0.12, ny))).mul(ref("groundMat"));   // (ground however steep, not upright walls)
    // Pieces kept only near their centre; Rauros's low shore in the map's lake and its gorge below the falls.
    const outside = step(ref("coreR"), g.xz.length());
    // (and its own lake above the falls, but for a strip along the lip: past the map's shore it stood as loose slabs)
    const lakeCut = mapWater.mul(float(1).sub(step(LAKE_CUT_Y, g.y))).add(step(LAKE_CUT_BELOW_Z, g.z))
      .add(water.mul(step(30.0, g.y)).mul(float(1).sub(sheet)).mul(step(160.0, abs(g.x)).max(step(g.z, -260.0))))
      .add(mapWater.mul(step(0.9, ny)).mul(float(1).sub(step(75.0, g.y)))).min(1)   // (the lawn of Parth Galen afloat on the map's lake)
      .mul(ref("lakeCut"));
    // The plate's edges hanging down into the map's lake or sea (a ruin on a shore).
    const wetSkirt = float(1).sub(step(0.35, ny)).mul(float(1).sub(step(2.0, g.y))).mul(mapWater);
    op = op.mul(float(1).sub(lawn.add(outside).add(lakeCut).add(wetSkirt).min(1)));
    // Grass and turf (a hill cut off square by its plate) fade out over a wider rim than the rest.
    op = op.mul(mix(float(1), smoothstep(1.0, 0.72, e), ref("grassRim").mul(float(1).sub(step(60.0, g.y)))));
  }
  // Snow lying on roofs, ledges and the tops of the rocks (weather.js), never on water.
  {
    const vc = vcol ? attribute("color", "vec3") : null;
    const cover = smoothstep(0.35, 0.75, normalGeometry.toVarying().y).mul(snowAtWorld()).mul(0.9).mul(float(1).sub(noSnow));
    const white = vec3(0.88, 0.91, 0.96);
    G.colorNode = mix(G.colorNode ?? materialColor, vec4(vc ? white.div(vc.max(0.02)) : white, 1), cover);
  }
  // Lit windows by night: the panes the kits paint (the hobbits' warm yellow, the elves' dark glass) glow from within
  // as dusk falls, in the shape of their windows; most go dark in the small hours.
  if (kind === "vc-paint") {
    const vc = attribute("color", "vec3");
    const isCol = (r, gg, b) => step(abs(vc.x.sub(r)).max(abs(vc.y.sub(gg))).max(abs(vc.z.sub(b))), 0.025);
    const upright = float(1).sub(step(0.3, abs(normalGeometry.toVarying().y)));
    const pane = isCol(0.98, 0.86, 0.5).add(isCol(0.13, 0.16, 0.21)).min(1).mul(upright);
    const glow = lampUniforms.lamps.mul(float(1).sub(lampUniforms.late.mul(0.6)));
    G.emissiveNode = vec3(1.0, 0.5, 0.16).mul(pane).mul(glow).mul(1.25);
  }
  // What is made of light (the flowers of the Two Trees, the silver under Telperion's leaves, the light hoarded in the
  // Wells of Varda): the "glow" material shines in its own vertex colour, its cool colours as `cool` says and its warm
  // ones as `warm` (under the Trees: how far Telperion and Laurelin are in flower), glittering a little. Light lying
  // low (the vats, the rills, the flecks on the grass) is hoarded, and shines on while its Tree sleeps.
  if (kind === "vc-glow") {
    const vc = attribute("color", "vec3");
    const lit = mix(glowUniforms.warm, glowUniforms.cool, step(vc.x, vc.z));
    const low = float(1).sub(smoothstep(45.0, 70.0, g.y));
    const k = mix(lit, lit.max(0.6), low);
    const glitter = mx_noise_float(g.mul(0.13).add(vec3(0, time.mul(0.8), time.mul(0.3)))).mul(0.32).add(1.0);
    // (its colour squared: the light keeps its hue as it brightens, where a pale colour times a large number went white)
    // (the hoarded light is deep, not white: its colour cubed, and little of the day's light on it)
    G.emissiveNode = mix(vc.mul(vc), vc.mul(vc).mul(vc), low).mul(k).mul(glitter).mul(mix(float(2.1), float(1.15), low));
    G.colorNode = G.colorNode.mul(vec4(vec3(k.mul(0.6).add(0.4)).mul(mix(float(1), float(0.45), low)), 1));   // (asleep, a flower is pale, not lit)
  }
  // Light thrown back by the sunlit ground onto what the sun does not reach. The sky alone lights a shaded wall in the
  // map's light, and white stone there went teal and slate navy; a real wall in shade takes the warmth of the earth
  // before it, the more the less it looks up.
  if (vcol && kind !== "vc-glow") {
    const own = G.colorNode.rgb.mul(attribute("color", "vec3"));
    const away = float(1).sub(normalWorld.dot(nightUniforms.lightDir).clamp(0, 1));
    const warm = own.mul(vec3(nightUniforms.bounce)).mul(away.mul(away)).mul(float(1.15).sub(normalWorld.y.mul(0.45))).mul(float(1).sub(water0));
    G.emissiveNode = G.emissiveNode ? G.emissiveNode.add(warm) : warm;
  }
  // Tirion's own stone and crystal (tools/blender/tirion_city.py; docs/MINIATURES.md, Tirion). Polished marble: light
  // goes a little way into it, so the edge of its shade glows instead of ending; and "a dust of diamonds" (Silm ch. 24)
  // lies on its streets, glinting where the light strikes back at the eye. Crystal holds light: it shines from within
  // as Telperion flowers, bright along its edges against the sky, its facets flashing.
  if (kind === "vc-marble" || kind === "vc-crystal") {
    const cry = kind === "vc-crystal";
    const own = G.colorNode.rgb.mul(attribute("color", "vec3"));
    const L = nightUniforms.lightDir, light = vec3(nightUniforms.bounce);
    const V = normalize(cameraPosition.sub(positionWorld));
    let add = own.mul(light).mul(float(1).sub(abs(normalWorld.dot(L))).pow(3)).mul(cry ? 0.8 : 1.5);
    // faces turned from the light take the sky's cool: white stone in gold light with blue shade, not one flat cream
    if (!cry) add = add.add(own.mul(vec3(0.4, 0.56, 1.0)).mul(light.dot(vec3(0.46))).mul(smoothstep(0.3, -0.55, normalWorld.dot(L))));
    if (tier !== "low") {
      // glints: here and there a cell of the surface is a facet turned its own way, flashing as the view passes its mirror angle
      const cell = floor(g.mul(cry ? 2.4 : 1.7));
      const rnd = hash(cell.x.add(700).add(hash(cell.z.add(700).add(hash(cell.y.add(60)).mul(4096))).mul(4096)));
      const tilt = vec3(hash(rnd.mul(8191)), hash(rnd.mul(4099).add(7)), hash(rnd.mul(2053).add(13))).sub(0.5);
      const facing = normalize(normalWorld.add(tilt.mul(cry ? 1.3 : 0.9))).dot(normalize(V.add(L))).clamp(0, 1).pow(cry ? 14 : 40);
      const near = float(1).sub(smoothstep(16.0, 42.0, positionView.z.negate()));     // (from afar the facets are finer than a pixel)
      const spark = step(cry ? 0.86 : 0.955, rnd).mul(facing).mul(sin(time.mul(1.9).add(rnd.mul(61))).mul(0.35).add(0.65)).mul(near);
      const where = cry ? float(1.5) : step(0.9, normalWorld.y);              // (the dust lies on streets and courts)
      add = add.add(vec3(0.92, 0.96, 1.0).mul(spark).mul(where).mul(light.dot(vec3(1.2)).min(1)));
    }
    if (cry) {
      const rim = float(1).sub(normalWorld.dot(V).clamp(0, 1)).pow(3);
      const within = glowUniforms.cool.mul(0.5).add(0.1);
      add = add.add(own.mul(vec3(0.7, 0.88, 1.0)).mul(within)).add(vec3(0.5, 0.72, 1.0).mul(rim).mul(within).mul(0.9));
      // its lamps (crystal in a colour near white): never dark, soft while Laurelin blazes, bright in Telperion's hours
      const lamp = smoothstep(0.88, 0.93, attribute("color", "vec3").x);
      add = add.add(own.mul(lamp).mul(glowUniforms.cool.mul(1.7).add(0.45)));
    }
    G.emissiveNode = G.emissiveNode ? G.emissiveNode.add(add) : add;
  }
  // The light of the Two Trees on the pieces about them (tree-shine.js): Valmar's gate, the Ring of Doom, the mound.
  if (shine.on) {
    // (a surface's own colour: its texture's times its vertex colour)
    const own = vcol ? materialColor.rgb.mul(attribute("color", "vec3")) : materialColor.rgb;
    const lit = shineOn(own, positionWorld, normalWorld).mul(kind === "vc-glow" ? 0.3 : 1.0).add(starLift(own, normalWorld));
    G.emissiveNode = G.emissiveNode ? G.emissiveNode.add(lit) : lit;
  }
  // Masonry, tile and thatch are dull: at full strength the sky's sheen lay over every shaded wall and roof as a blue
  // film. (Metal is not touched: its sheen is its own colour; paint's water keeps the values set above.)
  if (kind === "vc") G.specularIntensityNode = float(0.3);
  if (kind === "vc-marble") G.specularIntensityNode = float(0.55);   // (polished: more of a sheen than common masonry, less than water)
  if (kind === "vc-paint") G.specularIntensityNode = mix(float(0.35), G.specularIntensityNode, water0);
  G.opacityNode = op;
  if (M) G.positionNode = M.position;
  graphs.set(gkey, G);
  return G;
}

/**
 * The model's material, with its ground plate dissolving into the land at the rim (dithered,
 * so no sorting): the square or round plate of every miniature otherwise reads as a tile.
 * Only near ground level (walls and towers at the edge stay whole). `box`: the plate's bounds (model metres).
 *
 * The miniature also gives way to the map where both draw the same thing, so a piece stands in the land instead
 * of sitting on a tile (pieces with vertex colours: all of the kits' and heroes'):
 * - its water takes the map's river colour, and vanishes over the map's own lakes and sea;
 * - its flat, low lawns vanish, showing the map's ground (levelled under padded pieces);
 * - Rauros (the south end of Nen Hithoel): its low shore inside the map's lake and its gorge
 *   below the falls give way to the map's lake, land and river.
 *
 * Returns { material, values }: the material is shared by every piece drawing the same source material (the same
 * textures and colours), and `values` go on the piece's mesh as userData.ac.
 */
const sharedMats = new Map();
const plainOf = new WeakMap();             // piece material -> the file's own, drawn if the piece's will not build
function edgeFaded(src, box, { atlas, id }) {
  const name = src.name || "";
  const kind = !src.vertexColors ? "plain" : /paint/.test(name) ? "vc-paint" : /water/.test(name) ? "vc-water"
    : /glow/.test(name) ? "vc-glow" : /marble/.test(name) ? "vc-marble" : /crystal/.test(name) ? "vc-crystal" : "vc";
  const key = [kind, name, src.map?.uuid, src.normalMap?.uuid, src.roughnessMap?.uuid, src.metalnessMap?.uuid, src.emissiveMap?.uuid,
    src.aoMap?.uuid, src.color?.getHex(), src.emissive?.getHex(), src.roughness, src.metalness, src.emissiveIntensity,
    src.normalScale?.x, src.normalScale?.y, src.side, src.alphaTest, src.envMapIntensity].join("|");
  let m = sharedMats.get(key);
  if (!m) {
    // (paint and water, which carry the pieces' water, are physical so their water's reflections can be tempered as the
    // map's are; with the defaults they shade exactly as the standard material)
    m = kind === "vc-paint" || kind === "vc-water" ? new THREE.MeshPhysicalNodeMaterial() : new THREE.MeshStandardNodeMaterial();
    for (const k of ["name", "map", "vertexColors", "roughness", "metalness", "roughnessMap", "metalnessMap", "normalMap",
      "normalScale", "emissiveMap", "emissiveIntensity", "aoMap", "side", "alphaTest", "envMapIntensity"]) {
      if (src[k] !== undefined && src[k] !== null) m[k] = src[k];
    }
    m.color.copy(src.color);
    if (src.emissive) m.emissive.copy(src.emissive);
    Object.assign(m, edgeGraph(kind, atlas));
    m.userData.edgeKind = kind;
    edgeAtlas = atlas;                     // (for mergeHeroes; not in userData, which material.clone() copies as JSON)
    m.alphaHash = true;
    m.userData.plainShadow = true;        // (opaque: its shadow needs none of the graph; see main.js)
    sharedMats.set(key, m);
    plainOf.set(m, src);
  }
  return { material: m, values: pieceValues(src, box, id) };
}

// The Shire's villages come in three kits (tools/blender/shire_villages.py): the hill village (the default), the lane
// village on a road, and the mill-pond village by the waters. Which one, from where the text sets each place.
const KIT_OF = {
  // on the East Road or a road through the Farthings: Frogmorton (the Floating Log, RotK VI-8), Waymeet, Whitfurrows,
  // Stock (the Golden Perch, FR I-4), Oatbarton on the road north
  "place/frogmorton": "village-hobbit-lane", "place/waymeet": "village-hobbit-lane", "place/whitfurrows": "village-hobbit-lane",
  "place/stock": "village-hobbit-lane", "place/oatbarton": "village-hobbit-lane",
  // by the Shire's waters: Budgeford on the Water, Willowbottom on the Thistle Brook, Rushey in the Marish, Deephallow
  // by the Shirebourn's mouth, Standelf and Haysend on the Brandywine
  "place/budgeford": "village-hobbit-water", "place/willowbottom": "village-hobbit-water", "place/rushey": "village-hobbit-water",
  "place/deephallow": "village-hobbit-water", "place/standelf": "village-hobbit-water", "place/haysend": "village-hobbit-water",
};
// Kits whose holes are dug in a bank facing their front: turned to the sun (south, give or take) where no road lays them.
const SUNNY = new Set(["village-hobbit", "village-hobbit-lane", "village-hobbit-water"]);
// Kits laid out along a lane or road on their local X: turned to lie along the map's nearest road, where there is one.
const ALONG_ROAD = new Set(["village-hobbit", "village-hobbit-lane", "village-hobbit-water", "village-northmen"]);

/** The bearing that lays a kit's local X along the nearest road within `R` km, or null. */
function roadBearing(pl, roads, R = 4) {
  let best = null, bd = R * R;
  for (const r of roads || []) {
    for (let i = 0; i < r.points.length - 1; i++) {
      const [ax, az] = r.points[i], [bx, bz] = r.points[i + 1];
      const dx = bx - ax, dz = bz - az, L2 = dx * dx + dz * dz || 1;
      const t = Math.max(0, Math.min(1, ((pl.x - ax) * dx + (pl.z - az) * dz) / L2));
      const ex = ax + dx * t - pl.x, ez = az + dz * t - pl.z, d2 = ex * ex + ez * ez;
      if (d2 < bd) { bd = d2; best = [dx, dz]; }
    }
  }
  if (!best) return null;
  // (model +X goes to (-cos b, -sin b) on the map; either way along the road will do, so the front faces south-ish)
  let b = THREE.MathUtils.radToDeg(Math.atan2(-best[1], -best[0]));
  b = ((b % 360) + 360) % 360;
  return b > 90 && b < 270 ? b : (b + 180) % 360;
}

function kitFor(pl, byId) {
  if (KIT_OF[pl.id] && byId[KIT_OF[pl.id]]) return KIT_OF[pl.id];
  const c = pl.culture, t = pl.type;
  const tries = {
    gondor: { city: "town-gondor", town: "town-gondor", village: "village-gondor", fortress: "fort-gondor", haven: "haven-gondor", ruin: "ruin-town" },
    rohan: { town: "town-rohan", village: "village-rohan", fortress: "town-rohan", dwelling: "village-rohan" },
    northmen: { town: "town-northmen", village: "village-northmen", dwelling: "village-northmen", ruin: "ruin-town" },
    hobbit: { village: "village-hobbit", town: "village-hobbit", dwelling: "village-hobbit", delving: "village-hobbit" },   // (Brockenbores: holes in the hills)
    elf: { city: "town-elven", town: "town-elven", haven: "haven-elven", dwelling: "town-elven", fortress: "fort-elven", tower: "tower-elven" },
    // the Edain of the First Age, forefathers of the Northmen's kin: timber halls and villages (Silm ch. 17)
    edain: { village: "village-northmen", town: "town-northmen", dwelling: "village-northmen" },
    dwarf: { delving: "delving-dwarf", landmark: "delving-dwarf" },
    dark: { fortress: "fortress-dark", tower: "tower-dark", city: "fortress-dark" },
    numenorean: { city: "ruin-town", town: "ruin-town", ruin: "ruin-town", fortress: "fortress-numenorean", landmark: "ruin-tower" },
    // Númenor in the Second Age, alive (the Third Age's numenorean places are its ruins in Middle-earth)
    numenor: { city: "town-numenor", town: "town-numenor", haven: "town-numenor", village: "village-numenor",
      dwelling: "village-numenor" },
    corsair: { haven: "haven-gondor" },
  }[c] || {};
  const id = tries[t] || (t === "ruin" ? "ruin-tower" : null);
  return id && byId[id] ? id : null;
}

// Sheltered water inside a piece's harbour, [x, z, radius] in model metres: the sea there runs without breakers or
// surf (the Havens' basin, held between its moles, foamed white like an open shore).
const CALM = { "place/grey-havens": [10, 105, 128] };

/** Circles (km) of calm water inside pieces' harbours, for the ocean. */
export function calmWaters(places) {
  const out = [];
  for (const pl of places) {
    const c = CALM[pl.id];
    if (!c) continue;
    const b = THREE.MathUtils.degToRad(FACING[pl.id] ?? 180);       // model +X -> (-cos b, -sin b), +Z -> (sin b, -cos b)
    const k = heroScale(pl.id);                                      // (the piece's own scale: some are drawn smaller)
    out.push({ x: pl.x + (-c[0] * Math.cos(b) + c[1] * Math.sin(b)) * k,
      z: pl.z + (-c[0] * Math.sin(b) - c[1] * Math.cos(b)) * k, r: c[2] * k });
  }
  return out;
}

/** The way a piece faces (compass bearing of its front), where it has one. */
export const facingOf = (id) => FACING[id] ?? null;

/** Where a catalogue model is served (Vite rewrites this to the built asset's hashed name). */
const modelUrl = (e) => new URL(`../assets/models/map/${e.dir}/${e.file}`, import.meta.url).href;
/** The catalogue models a map places: { model id: [places] }. */
function wantedModels(meta, catalog) {
  const { byId, heroFor } = catalog;
  const want = {};
  for (const pl of meta.places) {
    if (noModel(pl.id, heroFor)) continue;
    if (["realm", "range", "forest", "water", "peak", "pass", "crossing"].includes(pl.type) && !heroFor[pl.id]) continue;
    const id = heroFor[pl.id] || kitFor(pl, byId);
    if (id) (want[id] ||= []).push(pl);
  }
  // Pieces on named lands with no place of their own: the beacons on the beacon-hills (RotK V-1).
  for (const a of meta.areas || []) {
    const id = heroFor[a.id];
    if (id) (want[id] ||= []).push({ id: a.id, label: a.label, type: "landmark", x: a.x, z: a.z });
  }
  return want;
}

const LOW = { priority: "low" };
/** Start fetching the models this map places, alongside the terrain and textures (they are reused when placed).
 * (Only those: every catalogue model was fetched before, the other age's pieces too, ~20 MB never used and kept.)
 * At low priority: on the widest sheet they are some 10 MB in 50 files, and fetched at the browser's default they
 * shared the line evenly with the terrain and the painted map, which the land waits for first; the pieces are placed
 * only after the land is built, and can come down meanwhile. */
export function prefetchModels(meta, catalog) {
  for (const id of Object.keys(wantedModels(meta, catalog))) {
    const e = catalog.byId[id];
    if (e?.file) fetchBuffer(modelUrl(e), null, LOW).catch(() => {});
  }
}


// ---- The merged pieces (the Light tier: phones). Each hero piece was a mesh of its own per material, ~160 draw calls
// from afar at ~25 µs of the page's thread each (several times that on a phone). Here every hero mesh sharing a
// material is laid into one mesh, rotated and scaled in place round its own pivot (pivot + offset x its growth), and
// the numbers that differed per mesh (pieceValues, the growth) are read from a data texture by the row in `pid`.
// The original meshes stay, off the scene and never uploaded, for clicks and the night lights.
const COLS = 9;
let edgeAtlas = null;
const SLOT = {              // key -> [texel, component] in a row (see writeRow)
  hxP: [2, 3], hxN: [3, 0], hzP: [3, 1], hzN: [3, 2], noSnow: [3, 3], grassRim: [4, 0], water: [4, 1], paint: [4, 2],
  falls: [4, 3], D: [5, "xy"], P: [5, "zw"], tint: [6, "xyz"], hideWater: [6, 3], groundMat: [7, 0], groundAll: [7, 1],
  lawnY: [7, 2], lowCut: [7, 3], coreR: [8, 0], lakeCut: [8, 1],
};
// The merged copy is drawn from beyond 800 km only, where a piece is a few dozen pixels across: each piece is simplified
// for it by clustering its corners on a grid of LOD_CELLS cells across its largest extent. A triangle with two corners
// in one cell goes; the rest close up on their cells' mean corners (the classic vertex clustering), so a finely cut
// surface keeps no holes. The originals, drawn close in, keep every triangle. `?lod=0` merges them whole.
const LOD_CELLS = new URLSearchParams(location.search).get("lod") === "0" ? 0 : 48;
const lodStats = { before: 0, after: 0 };
function clustered(gg, s3, q) {
  const P = gg.attributes.position, nV = P.count, I = gg.index, nI = I ? I.count : nV;
  const pos = new Float32Array(nV * 3), v = new THREE.Vector3();
  const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < nV; i++) {
    v.fromBufferAttribute(P, i).multiply(s3).applyQuaternion(q);
    pos[i * 3] = v.x; pos[i * 3 + 1] = v.y; pos[i * 3 + 2] = v.z;
    for (let k = 0; k < 3; k++) { const c = pos[i * 3 + k]; if (c < mn[k]) mn[k] = c; if (c > mx[k]) mx[k] = c; }
  }
  const corner = (t) => (I ? I.getX(t) : t);
  const cell = Math.max(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]) / LOD_CELLS;
  let cellOf = null, mean = null;
  const kept = new Uint32Array(nI);
  let nk = 0;
  if (!(cell > 0)) {                                       // (whole: ?lod=0, or a piece with no size)
    for (let t = 0; t < nI; t++) kept[nk++] = corner(t);
  } else {
    const D = LOD_CELLS + 2;
    cellOf = new Int32Array(nV);
    const sums = new Map();
    for (let i = 0; i < nV; i++) {
      const key = ((Math.floor((pos[i * 3] - mn[0]) / cell) * D) + Math.floor((pos[i * 3 + 1] - mn[1]) / cell)) * D
        + Math.floor((pos[i * 3 + 2] - mn[2]) / cell);
      cellOf[i] = key;
      const s = sums.get(key);
      if (s) { s[0] += pos[i * 3]; s[1] += pos[i * 3 + 1]; s[2] += pos[i * 3 + 2]; s[3]++; }
      else sums.set(key, [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2], 1]);
    }
    mean = sums;
    for (let t = 0; t + 2 < nI; t += 3) {
      const a = corner(t), b = corner(t + 1), c = corner(t + 2), ka = cellOf[a], kb = cellOf[b], kc = cellOf[c];
      if (ka === kb || kb === kc || ka === kc) continue;
      kept[nk++] = a; kept[nk++] = b; kept[nk++] = c;
    }
  }
  const remap = new Int32Array(nV).fill(-1), verts = [];
  for (let t = 0; t < nk; t++) { const i = kept[t]; if (remap[i] < 0) { remap[i] = verts.length; verts.push(i); } }
  const at = (i) => {
    if (!mean) return [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]];
    const s = mean.get(cellOf[i]);
    return [s[0] / s[3], s[1] / s[3], s[2] / s[3]];
  };
  return { kept: kept.subarray(0, nk), remap, verts, at };
}
function mergeHeroes(scalable, group) {
  const members = [];                                   // { im, it, values }
  for (const sc of scalable) {
    if (sc.items.length !== 1 || !sc.im.userData.ac || !sc.items[0].piece.hero) continue;
    members.push({ sc, im: sc.im, it: sc.items[0], values: sc.im.userData.ac });
  }
  if (members.length < 2) return null;
  const N = members.length;
  const data = new Float32Array(COLS * 4 * N);
  const tex = new THREE.DataTexture(data, COLS, N, THREE.RGBAFormat, THREE.FloatType);
  tex.minFilter = tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  const comp = { x: 0, y: 1, z: 2, w: 3 };
  members.forEach((m, row) => {
    m.row = row;
    const o = row * COLS * 4, v = m.values, q = m.it.q, th = 2 * Math.atan2(q.y, q.w);
    data.set([m.it.p.x, m.it.p.y, m.it.p.z, m.it.piece.f, Math.cos(th), Math.sin(th), 1, 0, m.it.s.x, m.it.s.y, m.it.s.z], o);
    for (const [k, [t, c]] of Object.entries(SLOT)) {
      const val = v[k];
      if (typeof c === "number") data[o + t * 4 + c] = val;
      else [...c].forEach((ch, i) => { data[o + t * 4 + comp[ch]] = val.getComponent(i); });
    }
  });
  // the graph's reads: in the vertex stage for the placement, in the fragment stage (by the row) for the rest
  const pid = attribute("pid", "float");
  const rowV = pid.add(0.5).toInt();
  const at = (t, row = rowV) => textureLoad(tex, ivec2(t, row));
  const t0 = at(0), t1 = at(1), t2 = at(2), t3 = at(3);
  const r = positionGeometry;
  const f = t0.w, yS = t1.z;
  const position = t0.xyz.add(vec3(r.x.mul(f), r.y.mul(f).mul(yS), r.z.mul(f)));
  const sx = t2.x, sy = t2.y, sz = t2.z, c = t1.x, sn = t1.y;
  const g = vec3(r.x.mul(c).sub(r.z.mul(sn)).div(sx), r.y.div(sy), r.x.mul(sn).add(r.z.mul(c)).div(sz)).toVarying();
  const rowF = pid.toVarying().add(0.5).toInt();
  const made = new Map();
  const ref = (key, type = "float") => {
    const k = key + type;
    if (!made.has(k)) {
      const [t, c2] = SLOT[key];
      const texel = at(t, rowF);
      made.set(k, typeof c2 === "number" ? texel["xyzw"[c2]] : c2 === "xy" ? texel.xy : c2 === "zw" ? texel.zw : texel.xyz);
    }
    return made.get(k);
  };
  const M = { ref, g, position };
  // one mesh per material
  const byMat = new Map();
  for (const m of members) {
    const key = m.im.material;
    if (!byMat.has(key)) byMat.set(key, []);
    byMat.get(key).push(m);
  }
  const meshes = [];
  const v3 = new THREE.Vector3();
  for (const [mat, list] of byMat) {
    if (list.length < 2) continue;                       // (one alone gains nothing)
    const names = Object.keys(list[0].im.geometry.attributes).filter((n) => n !== "position" && n !== "normal");
    const ok = list.filter((m) => {
      const a = m.im.geometry.attributes;
      return a.position && a.normal && names.every((n) => a[n] && a[n].itemSize === list[0].im.geometry.attributes[n].itemSize)
        && Object.keys(a).length === names.length + 2;
    });
    if (ok.length < 2) continue;
    const lods = ok.map((m) => clustered(m.im.geometry, m.it.s, m.it.q));
    let nv = 0, ni = 0;
    for (const L of lods) { nv += L.verts.length; ni += L.kept.length; }
    const pos = new Float32Array(nv * 3), nrm = new Float32Array(nv * 3), pidA = new Float32Array(nv), idx = new Uint32Array(ni);
    const extra = Object.fromEntries(names.map((n) => {
      const a = list[0].im.geometry.attributes[n];
      return [n, { size: a.itemSize, arr: new Float32Array(nv * a.itemSize), norm: a.normalized }];
    }));
    let vo = 0, io = 0;
    ok.forEach((m, mi) => {
      const gg = m.im.geometry, Nn = gg.attributes.normal, q = m.it.q, L = lods[mi];
      L.verts.forEach((i, j) => {
        pos.set(L.at(i), (vo + j) * 3);
        v3.fromBufferAttribute(Nn, i).applyQuaternion(q);
        nrm.set([v3.x, v3.y, v3.z], (vo + j) * 3);
        pidA[vo + j] = m.row;
        for (const n of names) {
          const a = gg.attributes[n], e = extra[n];
          for (let k = 0; k < e.size; k++) e.arr[(vo + j) * e.size + k] = a.getComponent(i, k);
        }
      });
      for (let t = 0; t < L.kept.length; t++) idx[io + t] = L.remap[L.kept[t]] + vo;
      vo += L.verts.length;
      io += L.kept.length;
    });
    lodStats.before += ok.reduce((s, m) => s + (m.im.geometry.index ? m.im.geometry.index.count : m.im.geometry.attributes.position.count), 0) / 3;
    lodStats.after += ni / 3;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geo.setAttribute("normal", new THREE.BufferAttribute(nrm, 3));
    geo.setAttribute("pid", new THREE.BufferAttribute(pidA, 1));
    for (const n of names) geo.setAttribute(n, new THREE.BufferAttribute(extra[n].arr, extra[n].size));
    geo.setIndex(new THREE.BufferAttribute(idx, 1));
    compactGeometry(geo);
    const mm = mat.clone();
    Object.assign(mm, edgeGraph(mat.userData.edgeKind, edgeAtlas, M));
    mm.userData.plainShadow = true;
    const mesh = new THREE.Mesh(geo, mm);
    mesh.frustumCulled = false;                        // (its pieces are all over the map; positions come from the texture)
    mesh.receiveShadow = true;
    for (const m of ok) { m.merged = true; m.im.userData.merged = true; }
    meshes.push(mesh);
    group.add(mesh);
  }
  const live = members.filter((m) => m.merged);
  console.info(`[Ardacarta] merged ${live.length} hero meshes into ${meshes.length} draws, ${Math.round(lodStats.after / 1000)}k of their ${Math.round(lodStats.before / 1000)}k triangles`);
  let active = null;
  return {
    meshes,
    /** From afar (all the map's pieces in view) the merged meshes are drawn; close in, the originals, which the
     * frustum culls: merged, every hero's triangles are drawn wherever it is (~550,000 against ~30,000 close in). */
    use(dist, scalable) {
      const on = dist > 800 && !this.off;              // (off: their shader would not build, see fallBack)
      if (on === active) return;
      active = on;
      for (const mesh of meshes) mesh.visible = on;
      for (const { im } of scalable) if (im.userData.merged) im.visible = !on && im.userData.shown !== false;
    },
    get active() { return active; },
    /** The growth of each merged piece, after update() moved them. */
    write(tall) {
      for (const m of live) {
        const pc = m.it.piece, o = m.row * COLS * 4;
        data[o + 1] = m.it.p.y + pc.lift;                // (raised onto the ground as drawn from afar: see update)
        data[o + 3] = pc.f;
        data[o + 6] = pc.f > 1.01 && !pc.land ? 1 + (tall - 1) * Math.min(1, (pc.f - 1) / 0.5) : 1;
      }
      tex.needsUpdate = true;
    },
    /** Once uploaded, let go of the merged geometry's CPU copies (as releaseCpu does for the rest). */
    release() {
      for (const mesh of meshes) {
        const g = mesh.geometry;
        for (const a of Object.values(g.attributes)) a.array = new a.array.constructor(0);
      }
    },
  };
}

export async function buildSettlements(atlas, catalog) {
  const group = new THREE.Group();
  const { all, byId } = catalog;
  const want = wantedModels(atlas.meta, catalog);
  const loader = sharedLoader();
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  let placed = 0;
  const scalable = [];          // { im, items: [{ p, q, s, piece }] } re-scaled with the view distance
  const pieces = [];            // one per placed model: { id, x, z, R0, hero, pri, f }
  // One catalogue model placed at each of `list`'s places. `opt.hero`: drawn at the landmarks' scale (a model with no
  // place of its own, as the period pieces); `opt.gone`: placed hidden (period.js shows it); `opt.made` collects the
  // pieces made.
  async function placeModel(id, list, opt = {}) {
    const e = byId[id];
    if (!e) return;
    let gltf;
    try { gltf = await loader.parseAsync(await fetchBuffer(modelUrl(e), null, LOW), ""); forgetBuffer(modelUrl(e)); }
    catch (err) { console.warn("[Ardacarta] could not load", id, err); return; }
    gltf.scene.traverse((o) => { if (o.isMesh) compactGeometry(o.geometry); });      // (normals and colours packed)
    const hero = opt.hero ?? (!!e.hero_for || catalog.heroFor[list[0].id] === id);   // (or its place's piece at this date: heroes.js, DATED)
    // The plate's real extent (plates need not be centred on the origin): the union of the meshes' bounds.
    const bb = new THREE.Box3();
    gltf.scene.traverse((o) => { if (o.isMesh) { o.geometry.computeBoundingBox(); bb.union(o.geometry.boundingBox); } });
    if (bb.isEmpty()) bb.set(new THREE.Vector3(-200, 0, -200), new THREE.Vector3(200, 0, 200));
    bb.expandByScalar(-0.5);
    const fade = !SCALE_OVERRIDE[list[0].id];          // landforms (Mount Doom) keep their skirts
    const over = SCALE_OVERRIDE[list[0].id];
    const R0 = Math.max(...(e.size_m || [400, 400])) / 2 * (over ? over[0] : hero ? heroScale(list[0].id) : SCALE);
    const own = list.map((pl) => {
      const pc = { id: pl.id, x: pl.x, z: pl.z, h0: atlas.heightAt(pl.x, pl.z), lift: 0,
        R0: Math.max(R0, 0.1), hero, pri: placePriority(pl) - (hero ? 0.5 : 0), f: opt.gone ? 0 : 1, fT: opt.gone ? 0 : 1,
        land: LANDFORM.has(pl.id) || !!over, noClash: !!over, type: pl.type, culture: pl.culture, model: id,
        gone: !!opt.gone, period: !!opt.made };
      pieces.push(pc);                                 // (Mount Doom grows a little from afar, as a land piece)
      opt.made?.push(pc);
      return pc;
    });
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      // The Shadow's pieces stand on black cinder: their rock and stone, pale enough on the old ash, read as a plaster
      // cast in the afternoon sun (Mount Doom most). Darker and a little warmer.
      if (e.culture === "dark") {
        // (and the blue sky's sheen, which on rock this dark is most of what shows on the shaded side, cut to a third)
        const k = /rock/.test(o.material.name) ? [0.36, 0.27, 0.22] : /basalt|iron/.test(o.material.name) ? [0.55, 0.47, 0.42] : null;   // (linear)
        if (k) { o.material = o.material.clone(); o.material.color.multiply(new THREE.Color(...k)); o.material.envMapIntensity = 0.35; }
      }
      const ef = fade ? edgeFaded(o.material, bb, { atlas, id: hero ? list[0].id : "" }) : null;
      const im = new THREE.InstancedMesh(o.geometry, ef ? ef.material : o.material, list.length);
      if (ef && e.culture === "dark") ef.values.noSnow = 1;              // (no snow on the Shadow's pieces: Mordor's heat)
      if (ef) im.userData.ac = ef.values;
      const items = [];
      list.forEach((pl, k) => {
        const bearing = FACING[pl.id] ?? (!hero && ALONG_ROAD.has(id) ? roadBearing(pl, atlas.meta.roads) : null)
          ?? (SUNNY.has(id) ? 180 + ((pl.x * 7.3 + pl.z * 3.1) % 60) - 30 : (pl.x * 7.3 + pl.z * 3.1) % 360);
        p.set(pl.x, atlas.heightAt(pl.x, pl.z) - 0.02 + (Y_OFFSET[pl.id] || 0), pl.z);
        q.setFromAxisAngle(up, Math.PI - THREE.MathUtils.degToRad(bearing));
        const o = SCALE_OVERRIDE[pl.id];
        if (o) s.set(o[0], o[1], o[2]); else s.setScalar(hero ? heroScale(pl.id) : SCALE);
        m4.compose(p, q, s);
        im.setMatrixAt(k, m4);
        items.push({ p: p.clone(), q: q.clone(), s: s.clone(), piece: own[k] });
      });
      scalable.push({ im, items });
      im.castShadow = true;
      im.receiveShadow = true;
      im.computeBoundingSphere();
      group.add(im);
    });
    placed += list.length;
  }
  await Promise.all(Object.entries(want).map(([id, list]) => placeModel(id, list)));
  console.info(`[Ardacarta] settlements: ${placed} placed from ${all.length} catalogue models`);
  // (?merge=0 keeps them apart, to compare; ?merge=1 merges on any tier)
  const mq = new URLSearchParams(location.search).get("merge");
  // (every tier since 4 December: from afar the ~150 hero meshes were half of Fine's draws, ~3 ms of the page's thread)
  const merged = (mq ? mq === "1" : true) ? mergeHeroes(scalable, group) : null;
  // Zoomed out, the models grow into landmarks: board-game pieces that keep a readable size on
  // screen (great places largest), so the map from afar shows its towns and fortresses, not
  // only its mountains. Where pieces would pile up (Dale under the Lonely Mountain), the lesser
  // one steps aside until you come closer. Positions stay on the ground; only the scale changes.
  let order = [...pieces].sort((a, b) => a.pri - b.pri);
  // Sizes ease towards their targets over a few frames (and a piece stepping aside shrinks away
  // instead of vanishing), so nothing pops as the view zooms.
  let lastKey = "", tall = 1, version = 0, boost = 1;
  for (const pc of pieces) pc.fT = pc.f;
  // Shadows: a piece casts one only near the view (within ~2.5 view distances of the focus, at least 120 km). The
  // cascades reach 1600 km, and every piece within it was drawn into them each frame (~140 draws close in) for
  // shadows far below a pixel. Pieces many places share (the kits, one mesh for all) keep theirs.
  const casters = scalable.filter((s) => s.items.length === 1).map((s) => ({ im: s.im, p: s.items[0].p }));
  let castKey = "";
  function shadows(dist, focus) {
    if (!focus) return;
    const r = Math.max(120, dist * 2.5), key = `${Math.round(focus.x / 10)}|${Math.round(focus.z / 10)}|${Math.round(r / 10)}`;
    if (key === castKey) return;
    castKey = key;
    for (const c of casters) c.im.castShadow = (c.p.x - focus.x) ** 2 + (c.p.z - focus.z) ** 2 < r * r;
  }
  // (`ground(x, z, cam, h0)`: the height the ground is drawn at there, seen from cam; terrain-cdlod.js surfaceAt. Read
  // again when the camera has moved by a hundredth of its distance)
  let groundKey = "";
  function update(dist, kmPerPx = dist * 0.0011, focus = null, ground = null, cam = null) {
    shadows(dist, focus);
    merged?.use(dist, scalable);
    let lifted = false;
    if (ground && cam) {
      const q = Math.max(dist * 0.01, 0.05), key = `${Math.round(cam.x / q)}|${Math.round(cam.y / q)}|${Math.round(cam.z / q)}`;
      if (key !== groundKey) {
        groundKey = key;
        for (const pc of pieces) {
          const l = Math.max(0, ground(pc.x, pc.z, cam, pc.h0) - pc.h0);
          if (Math.abs(l - pc.lift) > 0.004) { pc.lift = l; lifted = true; }
        }
      }
    }
    const t = THREE.MathUtils.smoothstep(dist, 150, 700);
    const key = `${t.toFixed(3)}|${kmPerPx.toPrecision(3)}|${pieces.filter((pc) => pc.off || pc.gone).length}|${boost}|${pieces.length}`;
    if (key !== lastKey) {
      lastKey = key;
      tall = 1 + 0.7 * t;                                         // pieces stand taller from afar: towers read
      for (const pc of pieces) {
        const want = (pc.hero ? 22 : 11) * kmPerPx * boost;       // on-screen radius, px -> km
        const grow = Math.min((pc.land ? 2.6 : pc.hero ? 12 : 7) * boost, Math.max(1, want / pc.R0));
        pc.fT = pc.off || pc.gone ? 0 : 1 + (grow - 1) * t;       // off: hidden by the dev contact sheet; gone: by period.js
      }
      if (t > 0.3) {
        const shown = [];
        for (const pc of order) {
          if (pc.noClash || pc.fT === 0) continue;                    // (Mount Doom neither hides nor is hidden)
          const r = pc.R0 * pc.fT;
          if (shown.some((o) => Math.hypot(o.x - pc.x, o.z - pc.z) < (o.R0 * o.fT + r) * 0.75)) { pc.fT = 0; continue; }
          shown.push(pc);
        }
      }
    }
    let moved = lifted;
    for (const pc of pieces) {
      const d = pc.fT - pc.f;
      if (Math.abs(d) < 0.002 * Math.max(pc.fT, 1)) { if (pc.f !== pc.fT) { pc.f = pc.fT; moved = true; } continue; }
      pc.f += d * 0.2;
      moved = true;
    }
    if (!moved) return;
    version++;
    merged?.write(tall);
    const sc = new THREE.Vector3(), sc2 = new THREE.Vector3(), at = new THREE.Vector3();
    for (const { im, items } of scalable) {
      items.forEach(({ p: pp, q: qq, s: ss, piece }, k) => {
        m4.compose(at.copy(pp).setY(pp.y + piece.lift), qq, sc.copy(ss).multiplyScalar(Math.max(piece.f, 1e-4)).multiply(sc2.set(1, piece.f > 1.01 && !piece.land ? 1 + (tall - 1) * Math.min(1, (piece.f - 1) / 0.5) : 1, 1)));
        im.setMatrixAt(k, m4);
      });
      im.instanceMatrix.needsUpdate = true;
      im.computeBoundingSphere();
      // (a mesh whose pieces have all stepped aside is not drawn at all: from afar some 65 of 256 were, shrunk to
      // nothing, each a draw call with its own setup on the page's thread)
      im.userData.shown = items.some(({ piece }) => piece.f > 0.01);
      im.visible = im.userData.shown && !(im.userData.merged && merged?.active);
    }
  }
  const byPlace = Object.fromEntries(pieces.map((pc) => [pc.id, pc]));
  /** The place whose miniature is under a view ray (a click on the piece itself), or null. */
  const owner = new Map(scalable.map(({ im, items }) => [im, items]));
  let pickers = null;          // (after releaseCpu: lean copies of the pieces for picking, positions and triangles only)
  function pickAt(raycaster) {
    const list = scalable.filter(({ im }) => im.userData.shown ?? im.visible);
    const meshes = list.map(({ im }) => { const p = pickers?.get(im); if (!p) return im; p.count = im.count; return p; });
    for (const hit of raycaster.intersectObjects(meshes, false)) {
      const it = owner.get(hit.object.userData.im ?? hit.object)?.[hit.instanceId];
      if (it && it.piece.f > 0.05) return it.piece.id;
    }
    return null;
  }
  /** Once every piece is on the GPU (main.js calls this after the shaders are compiled, which uploads them), let go
   * of their CPU copies: the parsed .glb files, ~120 MB, stayed alive through the geometry's views into them. Clicks
   * on a piece then test lean copies holding only its positions and triangles. */
  function releaseCpu() {
    if (pickers) return;
    merged?.release();
    pickers = new Map();
    for (const { im } of scalable) {
      const g = im.geometry;
      const lean = new THREE.BufferGeometry();
      lean.setAttribute("position", new THREE.BufferAttribute(new Float32Array(g.attributes.position.array), 3));
      if (g.index) lean.setIndex(new THREE.BufferAttribute(g.index.array.slice(), 1));
      lean.boundingSphere = g.boundingSphere?.clone() ?? null;
      lean.boundingBox = g.boundingBox?.clone() ?? null;
      const p = new THREE.InstancedMesh(lean, im.material, im.instanceMatrix.count);
      p.instanceMatrix = im.instanceMatrix;                         // (shared: the pieces' scaling shows in the picks)
      p.boundingSphere = null;
      p.userData.im = im;
      p.matrixAutoUpdate = false;
      p.matrixWorld.copy(im.matrixWorld);
      pickers.set(im, p);
      // The GPU keeps its buffers; three.js reads an array's data again only for a new upload, and these never change.
      // (It still reads an array's type, for the vertex and index formats: an empty array of the same type stands in,
      // and the triangles keep a small copy of their own, no longer a view into the whole file.)
      for (const a of Object.values(g.attributes)) a.array = new a.array.constructor(0);
      if (g.index) g.index.array = g.index.array.slice();
    }
  }
  /** A piece material whose shader would not build on this GPU (main.js): its meshes are drawn with the file's own
   * material instead, and the merged copies (their shader as much the map's) give way to the originals at every
   * distance. Returns how many meshes changed. */
  let failed = 0;
  function fallBack(material) {
    if (merged && merged.meshes.some((mesh) => mesh.material === material) && !merged.off) {
      merged.off = true;
      merged.use(0, scalable);                          // (the originals shown, the merged hidden, from now on)
      lastKey = "";
    }
    const src = plainOf.get(material);
    if (!src) return 0;
    let n = 0;
    for (const { im } of scalable) if (im.material === material) { im.material = src; n++; }
    failed += n;
    return n;
  }
  /** Pieces for other dates than the map's (period.js): `list` [{ model, id, x, z, hero }], `id` the place whose facing
   * and size the piece takes (or none). Placed hidden; resolves to the pieces made. Their CPU copies are let go once
   * they have been drawn, as releaseCpu does for the rest (their picking keeps the meshes themselves). */
  async function addPieces(list) {
    const made = [], by = new Map();
    for (const it of list) {
      const k = `${it.model}|${it.hero ? 1 : 0}`;
      if (!by.has(k)) by.set(k, []);
      by.get(k).push(it);
    }
    const before = scalable.length;
    await Promise.all([...by.values()].map((items) => placeModel(items[0].model,
      items.map((it) => ({ id: it.id, x: it.x, z: it.z, type: it.type || "city", culture: it.culture })),
      { hero: items[0].hero, gone: true, made })));
    for (const sc of scalable.slice(before)) {
      if (sc.items.length === 1) casters.push({ im: sc.im, p: sc.items[0].p });
      sc.im.visible = false;
      sc.im.userData.shown = false;
    }
    order = [...pieces].sort((a, b) => a.pri - b.pri);
    lastKey = castKey = "";
    return made;
  }
  /** Show or hide a piece for another date (`gone`, as period.js sets it); the frame's update() eases it in or out. */
  function setGone(pc, gone) { if (pc.gone !== gone) { pc.gone = gone; lastKey = ""; } }
  return { group, count: placed, update, pieceFor: (id) => byPlace[id], pickAt, releaseCpu, fallBack, failed: () => failed,
    addPieces, setGone, pieces: () => pieces,
    /** Pieces drawn larger (the political map, seen from afar: its cities read as pieces on a board). */
    set boost(k) { if (k !== boost) { boost = k; lastKey = ""; } },
    // (for the lights in the windows by night: each model's meshes and where its pieces stand; `version` changes as they grow)
    instances: scalable, get version() { return version; }, get tall() { return tall; } };
}
