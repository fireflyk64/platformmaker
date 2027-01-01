#!/usr/bin/env node
// More creatures on the ground, for a skin whose game should be harder: the levels of a cartridge, unpacked, with patrols
// added, packed again.  Nothing else in them changes.      node skins/critters.js ROM OUT
// A patrol stands on a stretch of open, level ground (it turns round at the edges), never near where the players start,
// a pipe, a door or the goal, and not where there are plenty of creatures already.
const fs = require("fs"), path = require("path"), nes = path.join(__dirname, "..");
const L = require(path.join(nes, "tools", "level.js")), tiles = JSON.parse(fs.readFileSync(path.join(nes, "build", "tiles.json"), "utf8"));
const [inRom, outRom] = process.argv.slice(2), rom = new Uint8Array(fs.readFileSync(inRom));
const FIRST = 3, A = 16 + FIRST * 8192, Z = A + L.LEVEL_BANKS * 8192;
const code = {}, cls = {}, name = {}; for (const c of tiles.cells) { code[c.name] = c.code; cls[c.code] = c.cls; name[c.code] = c.name; }
const FLOOR = new Set(["SOLID", "BLOCK", "BRICK", "ICE", "TOP"]), LONG = 7, APART = 11, CLEAR = 2;
const files = L.unpackRom(rom.subarray(A, Z), FIRST, tiles.font); let added = 0, where = [];
const ASIS = new Set(["THE TOWER", "THE GREAT HALL"]);              // made with their creatures where they should be
for (const f of files) f.sections.forEach((s, si) => {
  if (ASIS.has(f.name)) return;
  if (s.flags & 1) return;                                            // under water nobody walks
  const at = (x, y) => (x < 0 || y < 0 || x >= s.w || y >= s.h ? -1 : s.cells[x * s.h + y]);
  const ins = f.sections.flatMap((o) => o.warps.filter((w) => w.sec === si));          // where players come out in this section
  const far = (x, y) => Math.abs(x - s.sx) > 13 && s.warps.every((w) => Math.abs(w.x - x) > 5) && ins.every((w) => Math.abs(w.dx - x) > 9);
  const keep = []; const busy = []; for (let x = 0; x < s.w; x++) for (let y = 0; y < s.h; y++) { const n = name[at(x, y)] || "", k = cls[at(x, y)]; if (/PIPE|DOOR|POLE_TOP|AXE|CHECK|SPRING|NOTE/.test(n)) keep.push([x, y]); else if (k === "SPAWN") busy.push([x, y]); }
  const open = (x, y) => { if (!FLOOR.has(cls[at(x, y + 1)])) return false; for (let k = 0; k < CLEAR; k++) if (k ? cls[at(x, y - k)] !== "AIR" : at(x, y) !== 0 && !/^(GRASS|FLOWER_DECO)$/.test(name[at(x, y)])) return false; return true; };
  const put = []; let turn = si;
  for (let y = CLEAR; y < s.h - 1; y++) for (let x = 0; x < s.w; x++) {
    if (!open(x, y)) continue;
    let e = x; while (e + 1 < s.w && open(e + 1, y)) e++;
    for (let c = e - x + 1 < 2 * APART ? (x + e) >> 1 : x + 6; e - x + 1 >= LONG && c <= e - 2; c += APART) {
      if (at(c, y) !== 0 || !far(c, y) || keep.some(([a, b]) => Math.abs(a - c) < 5 && Math.abs(b - y) < 8) || put.some(([a, b]) => Math.abs(a - c) < APART && Math.abs(b - y) < 14)) continue;
      if (busy.filter(([a, b]) => Math.abs(a - c) < 9 && Math.abs(b - y) < 14).length > 4 || busy.some(([a, b]) => Math.abs(a - c) < 2 && Math.abs(b - y) < 3)) continue;
      put.push([c, y]); s.cells[c * s.h + y] = code[turn++ % 3 === 2 ? "BUZZY" : "KOOPA_RED"];
    }
    x = e;
  }
  added += put.length; if (put.length) where.push(`${f.name}/${si}:${put.length}`);
});
const packed = L.packRom(files, FIRST, tiles.font, L.LEVEL_BANKS), out = rom.slice(); out.set(packed.bytes, A);
const lbl = fs.readFileSync(path.join(nes, "build", "game.lbl"), "utf8"), at = parseInt(/^al ([0-9A-F]{6}) \.walk_back$/m.exec(lbl)[1], 16);
const edge = 16 + rom[4] * 16384 - 0x10000 + at + tiles.cells.find((c) => c.name === "BUZZY").code - tiles.cells.find((c) => c.name === "GOOMBA").code + 1;
if (at < 0xE000 || out[edge] !== 0) throw new Error("walk_back is not where it was"); out[edge] = 1;      // the crabs turn round at edges too
 fs.writeFileSync(outRom, out);
console.log(`critters: ${added} patrols added in ${where.length} sections, ${packed.banks} of ${L.LEVEL_BANKS} level banks; ${where.join(" ")}`);
