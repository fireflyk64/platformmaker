#!/usr/bin/env node
// build/levels.bin: the levels in levels/*.json packed into the cartridge's level banks.
//   node tools/mklevels.js OUT.bin LEVELS_DIR
const fs = require("fs"), path = require("path");
const L = require("./level.js");
const here = __dirname;
const rd = (p) => (fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, "utf8")) : null);
const tables = { tiles: rd(path.join(here, "..", "build", "tiles.json")), tilemap: rd(path.join(here, "..", "build", "tilemap.json")),
  objmap: rd(path.join(here, "..", "build", "objmap.json")), collision: rd(path.join(here, "tile_collision.json")) };
const [out, dir] = process.argv.slice(2);
const order = fs.existsSync(path.join(dir, "order.txt")) ? fs.readFileSync(path.join(dir, "order.txt"), "utf8").split("\n").map((s) => s.trim()).filter(Boolean) : [];
let names = fs.readdirSync(dir).filter((f) => f.endsWith(".json")).sort();
names = [...order.filter((n) => names.includes(n)), ...names.filter((n) => !order.includes(n))];
const files = [];
for (const n of names) {
  const f = L.fromJSON(JSON.parse(fs.readFileSync(path.join(dir, n), "utf8")), tables, n.replace(/\.json$/, "").replace(/\bMARIO\b ?/g, "").trim());
  files.push(f);
  let cells = 0; for (const s of f.sections) cells += s.w * s.h;
  console.log(`${n}: ${f.sections.length} sections, ${cells} cells` + (f.unknown.length ? `, not understood: ${f.unknown.slice(0, 8).join("; ")}${f.unknown.length > 8 ? " ..." : ""}` : "") + (f.notes.length ? " | " + f.notes.slice(0, 3).join("; ") : ""));
}
const NBANKS = L.LEVEL_BANKS;
const r = L.packRom(files, 3, tables.tiles.font, NBANKS);
fs.writeFileSync(out, r.bytes);
console.log(`levels: ${files.length} files in ${r.banks} of ${NBANKS} banks`);
