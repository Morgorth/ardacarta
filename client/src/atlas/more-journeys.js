// Journeys and stops the client adds to the maps' data (meta.journeys): used by the map (main.js) and by the website's
// pages (scripts/build-pages.mjs), so both list the same ones. No imports: it runs in Node too.

// Journeys the text gives that the data lacks (captions in our own words; dates from RotK Appendix B). `when`: the
// maps they are told on (a map's date begins so).
const JOURNEYS = [
  // Silm ch. 19 (Of Beren and Lúthien) and ch. 22: told on the map of FA 450, a few years before the tale (FA 460-470)
  { id: "journey/beren-and-luthien", title: "Beren and Lúthien", subtitle: "A mortal man, an elf-maiden and a Silmaril",
    colour: "#3a5aa8", when: "FA", stops: [
      { place: "place/dorthonion", sources: ["Silm ch. 19"],
        caption: "Beren, last of Barahir's outlaws, lives alone in the woods of Dorthonion, hunted by Morgoth's servants." },
      { place: "place/ered-gorgoroth", sources: ["Silm ch. 19"],
        caption: "Hunted, Beren flees south over the Mountains of Terror, a road no mortal had dared." },
      { place: "place/nan-dungortheb", sources: ["Silm ch. 19"],
        caption: "Down in Nan Dungortheb he passes the webs of Ungoliant's monstrous brood, and comes at last to the edge of Doriath." },
      { place: "place/menegroth", sources: ["Silm ch. 19"],
        caption: "In the woods of Neldoreth Beren sees Lúthien dancing. King Thingol asks, as her bride-price, a Silmaril from Morgoth's crown." },
      { place: "place/nargothrond", sources: ["Silm ch. 19"],
        caption: "At Nargothrond King Finrod keeps his oath to Beren's father, and sets out with him and ten faithful elves." },
      { place: "place/tol-sirion", sources: ["Silm ch. 19"],
        caption: "Sauron takes them in his tower on the isle. Lúthien comes with Huan the great hound; Sauron is beaten and the tower thrown down." },
      { place: "place/angband", sources: ["Silm ch. 19"],
        caption: "In the shapes of a wolf and a bat they pass the gates of Angband. Lúthien sings Morgoth to sleep, and Beren cuts a Silmaril from his iron crown." },
      { place: "place/doriath", sources: ["Silm ch. 19"],
        caption: "The wolf Carcharoth bites off Beren's hand with the jewel in it. Thorondor's eagles carry them home over the mountains to Doriath." },
      { place: "place/tol-galen", sources: ["Silm ch. 19", "Silm ch. 22"],
        caption: "After the Hunting of the Wolf, Beren and Lúthien come back from death and live on together in Tol Galen, the green isle." },
    ] },
  // the Akallabêth: the Faithful's flight before the Downfall (SA 3319), told on the map of SA 3300
  { id: "journey/elendils-flight", title: "The Flight of Elendil", subtitle: "The Faithful escape the Downfall of Númenor",
    colour: "#2f5f8a", when: "SA", stops: [
      { place: "place/armenelos", sources: ["Akallabêth"],
        caption: "Before Sauron has the White Tree burned, Isildur steals into the King's court and takes a fruit of Nimloth." },
      { place: "place/romenna", sources: ["Akallabêth"],
        caption: "Elendil, his sons Isildur and Anárion and the Faithful board nine ships off the east coast, with the seedling of the Tree and the seeing-stones." },
      { place: "place/grey-havens", sources: ["Akallabêth", "RotK Appendix A"],
        caption: "Númenor is drowned behind them. A great wind drives the ships east, and Elendil is cast ashore in Lindon, where Gil-galad welcomes him." },
    ] },
  { id: "journey/merry-and-pippin", title: "Merry and Pippin", subtitle: "Two hobbits, the Ents and the fall of Isengard",
    colour: "#5a7a2e", when: "TA 3018", stops: [
      { place: "place/rauros", date: "TA 3019, 26 February", sources: ["TT III-1", "RotK Appendix B"],
        caption: "Above the falls of Rauros the Fellowship breaks. Orcs carry off Merry and Pippin, and Boromir falls defending them." },
      { place: "place/fangorn", date: "TA 3019, 29 February", sources: ["TT III-3", "TT III-4", "RotK Appendix B"],
        caption: "The hobbits escape into Fangorn Forest and meet Treebeard, the oldest of the Ents, who carries them to his home." },
      { place: "place/isengard", sources: ["TT III-4", "TT III-8", "TT III-9"],
        caption: "Roused at last, the Ents march on Isengard. They break its walls and let the River Isen in to flood the ring around Orthanc." },
      { place: "place/minas-tirith", date: "TA 3019, 9 March", sources: ["RotK V-1", "RotK Appendix B"],
        caption: "Pippin rides with Gandalf on Shadowfax to Minas Tirith, the city of seven walls, and swears to serve its Steward." },
    ] },
  { id: "journey/paths-of-the-dead", title: "The Paths of the Dead", subtitle: "Aragorn and the Grey Company to Pelargir",
    colour: "#3f6f5a", when: "TA 3018", stops: [
      { place: "place/helms-deep", date: "TA 3019, 6 March", sources: ["RotK V-2", "RotK Appendix B"],
        caption: "The Grey Company finds Aragorn at Helm's Deep. Aragorn chooses the darkest road: the Paths of the Dead." },
      { place: "place/dunharrow", date: "TA 3019, 7 March", sources: ["RotK V-2", "RotK V-3"],
        caption: "At Dunharrow, past the stone figures of the Púkel-men, they come to the Dark Door under the Dwimorberg." },
      { place: "place/erech", date: "TA 3019, 8 March", sources: ["RotK V-2", "RotK Appendix B"],
        caption: "Through the mountain and out at the Stone of Erech at midnight, where the Dead of the oath gather to follow him." },
      { place: "place/pelargir", date: "TA 3019, 13 March", sources: ["RotK V-9", "RotK Appendix B"],
        caption: "The Shadow Host drives the Corsairs from their ships at Pelargir; Aragorn takes the black fleet." },
      { place: "place/minas-tirith", date: "TA 3019, 15 March", sources: ["RotK V-6", "RotK Appendix B"],
        caption: "The black ships come up the Anduin to the Harlond with Aragorn's banner, and the battle of the Pelennor turns." },
    ] },
];
// The Hobbit's journey in the data passes by the pieces the story is told with: stops added at the Eagles' Eyrie, the
// spiders' glade in Mirkwood and the Back Door, captions re-told around them (sources per stop).
const JOURNEY_EDITS = { "journey/there-and-back-again": [
  { after: "place/front-porch", stop: { place: "relief/eagles-eyrie", sources: ["Hobbit: ch. 6"],
    caption: "Trapped in the trees by wolves and goblins, they are snatched up by the Great Eagles and carried to the eagles' eyrie high on the mountainside." } },
  { place: "place/carrock", sources: ["Hobbit: ch. 7"],
    caption: "In the morning the eagles fly them east and set them down on the Carrock, a great rock in the Great River." },
  { after: "place/beorns-hall", stop: { place: "place/mirkwood", sources: ["Hobbit: ch. 8"],
    caption: "Deep in Mirkwood, giant spiders wrap the dwarves in their webs. Bilbo fights them with his little sword, and names it Sting." } },
  { before: "place/front-gate", stop: { place: "place/back-door", sources: ["Hobbit: ch. 11", "Hobbit: ch. 12"],
    caption: "On Durin's Day the last light of the setting sun shows the keyhole of the hidden door. Bilbo creeps down the tunnel and finds Smaug asleep on his gold." } },
  { place: "place/front-gate", sources: ["Hobbit: ch. 12", "Hobbit: ch. 14"],
    caption: "Smaug bursts out of the Mountain in fury and flies off to burn Lake-town, where Bard's black arrow brings him down." },
  { place: "place/ravenhill", sources: ["Hobbit: ch. 17"],
    caption: "Dwarves, elves and men nearly fight over the treasure, until goblins and wolves come: the Battle of Five Armies. Bilbo watches from Ravenhill." },
] };
function editJourneys(meta) {
  const has = new Set([...meta.places, ...(meta.areas || [])].map((p) => p.id));
  for (const j of meta.journeys || []) {
    for (const e of JOURNEY_EDITS[j.id] || []) {
      if (e.stop) {
        if (!has.has(e.stop.place) || j.stops.some((st) => st.place === e.stop.place)) continue;
        const k = j.stops.findIndex((st) => st.place === (e.after || e.before));
        if (k >= 0) j.stops.splice(e.after ? k + 1 : k, 0, { ...e.stop });
      } else {
        const st = j.stops.find((q) => q.place === e.place);
        if (st) Object.assign(st, { caption: e.caption, sources: e.sources });
      }
    }
  }
}
export function extraJourneys(meta) {
  editJourneys(meta);
  const has = new Set(meta.places.map((p) => p.id));
  for (const j of JOURNEYS) {
    if (!String(meta.when || "").startsWith(j.when) && meta.when !== "ALL") continue;
    if ((meta.journeys || []).some((q) => q.id === j.id) || !j.stops.every((st) => has.has(st.place))) continue;
    const { when, ...rest } = j;
    (meta.journeys ||= []).push(rest);
  }
}
