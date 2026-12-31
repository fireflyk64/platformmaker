#!/usr/bin/env node
// Tests of tools/level.js.   node tools/t_level.js [LEVEL_DIR]      (needs build/tiles.json: run make first)
//   - every PC level in LEVEL_DIR converts; packed alone into ROM banks and unpacked it is the same;
//     many of them packed together (sections crossing banks) come back the same;
//   - toJSON -> fromJSON gives back, cell for cell, a level that uses every brush of the on-console editor,
//     with a pipe link and doors linked both ways;
//   - battery RAM: packSave / putSave / readSave, and what they refuse.
// Prints ok/FAIL lines and a summary; the exit status is 1 when anything failed.
const fs = require("fs"), path = require("path"), os = require("os");
const L = require("./level.js");
const here = __dirname;
const rd = (p) => JSON.parse(fs.readFileSync(p, "utf8"));
const tables = { tiles: rd(path.join(here, "..", "build", "tiles.json")), tilemap: rd(path.join(here, "..", "build", "tilemap.json")),
  objmap: rd(path.join(here, "..", "build", "objmap.json")), collision: rd(path.join(here, "tile_collision.json")) };
const levelDir = process.argv[2] || path.join(os.homedir(), "dev", "mario_editor", "Level");
const FIRST_BANK = 3, NBANKS = L.LEVEL_BANKS, font = tables.tiles.font;

const C = {}; for (const c of tables.tiles.cells) C[c.name] = c.code;      // cell name -> code
let failures = 0, checks = 0;
const check = (what, ok, detail) => { checks++; if (!ok) failures++; if (!ok || process.env.VERBOSE) console.log(`${ok ? "ok  " : "FAIL"} ${what}${detail === undefined ? "" : ": " + detail}`); };
const throws = (f) => { try { f(); return null; } catch (e) { return e.message; } };

// what is different between two sections ("" when nothing): header, warps (in order), cells
function diffSection(a, b) {
  for (const k of ["w", "h", "theme", "music", "flags", "sx", "sy"]) if (a[k] !== b[k]) return `${k} ${a[k]} != ${b[k]}`;
  if (a.warps.length !== b.warps.length) return `warps ${a.warps.length} != ${b.warps.length}`;
  for (let i = 0; i < a.warps.length; i++) for (const k of ["x", "y", "kind", "sec", "dx", "dy", "exit"])
    if (a.warps[i][k] !== b.warps[i][k]) return `warp ${i} ${k} ${a.warps[i][k]} != ${b.warps[i][k]}`;
  for (let i = 0; i < a.cells.length; i++) if (a.cells[i] !== b.cells[i]) return `cell ${Math.floor(i / a.h)},${i % a.h}: ${a.cells[i]} != ${b.cells[i]}`;
  return "";
}
function diffFile(a, b) {
  if (a.sections.length !== b.sections.length) return `sections ${a.sections.length} != ${b.sections.length}`;
  for (let i = 0; i < a.sections.length; i++) { const d = diffSection(a.sections[i], b.sections[i]); if (d) return `section ${i}: ${d}`; }
  return "";
}
// a name as the cartridge's directory keeps it: 16 letters of its font, anything else a space
const romName = (n) => [...n.toUpperCase().slice(0, 16)].map((c) => (font.includes(c) ? c : " ")).join("").replace(/ +$/, "");

// ---------------------------------------------------------------- the PC levels
const names = fs.existsSync(levelDir) ? fs.readdirSync(levelDir).filter((f) => f.endsWith(".json")).sort() : [];
check("PC levels found in " + levelDir, names.length > 0, names.length + " files");
const files = [];
let exactBack = 0;
for (const n of names) {
  let f = null;
  const err = throws(() => { f = L.fromJSON(rd(path.join(levelDir, n)), tables, n.replace(/\.json$/, "").trim()); });
  check(`${n}: fromJSON`, !err, err || undefined);
  if (!f) continue;
  files.push(f);
  const e2 = throws(() => {
    const packed = L.packRom([f], FIRST_BANK, font, NBANKS);
    const back = L.unpackRom(packed.bytes, FIRST_BANK, font);
    if (back.length !== 1) throw new Error("files " + back.length);
    if (back[0].name !== romName(f.name)) throw new Error(`name "${back[0].name}" != "${romName(f.name)}"`);
    const d = diffFile(f, back[0]); if (d) throw new Error(d);
  });
  check(`${n}: packRom -> unpackRom`, !e2, e2 || undefined);
  // (not a failure: PC levels hold things that have no single cell here; how many come back whole is worth knowing)
  // (the start mark the editor wants is not part of a PC level: set aside)
  const e3 = throws(() => {
    const back = L.fromJSON(L.toJSON(f, tables), tables, f.name, { asMade: true });
    back.sections.forEach((b, i) => { const a = f.sections[i]; if (a && a.w === b.w && a.h === b.h && b.cells[b.sx * b.h + b.sy] === C.START) b.cells[b.sx * b.h + b.sy] = a.cells[b.sx * b.h + b.sy]; });
    const d = diffFile(f, back); if (d) throw new Error(d);
  });
  if (!e3) exactBack++; else if (process.env.VERBOSE) console.log("     (through toJSON: " + e3 + ")");
  // what toJSON writes is always text the converter reads again
  const e4 = throws(() => L.fromJSON(JSON.parse(L.stringify(L.toJSON(f, tables))), tables, f.name));
  check(`${n}: toJSON output is read again`, !e4, e4 || undefined);
}
{ // as many together as the cartridge holds: sections cross banks, the directory has many entries
  const many = []; let packed = null;
  for (const f of files) { if (many.length === L.MAX_FILES) break; try { packed = L.packRom([...many, f], FIRST_BANK, font, NBANKS); many.push(f); } catch (e) { /* does not fit: leave it out */ } }
  const err = throws(() => {
    const back = L.unpackRom(packed.bytes, FIRST_BANK, font);
    if (back.length !== many.length) throw new Error("files " + back.length + " != " + many.length);
    many.forEach((f, i) => { const d = diffFile(f, back[i]); if (d) throw new Error(f.name + ": " + d); });
  });
  check(`${many.length} levels packed together (${packed ? packed.banks : 0} banks) -> unpackRom`, !err && packed && packed.banks > 1, err || undefined);
  check("packRom refuses more levels than the menu holds", /holds 63/.test(throws(() => L.packRom(new Array(64).fill(files[0]), FIRST_BANK, font, NBANKS)) || ""));
  check("packRom says when levels do not fit", /banks/.test(throws(() => L.packRom(files.slice(0, 20), FIRST_BANK, font, 1)) || ""));
}

// ---------------------------------------------------------------- a level as the on-console editor makes them
function synthetic() {
  const w = 192, h = 27, cells = new Uint8Array(w * h);
  const put = (x, y, n) => { if (!(n in C)) throw new Error("no cell " + n); cells[x * h + y] = C[n]; };
  for (let x = 0; x < w; x++) { put(x, 25, "GROUND_TOP"); put(x, 26, "GROUND"); }
  // every brush, as the editor puts it (src/edit.s ed_place): some are more than one cell
  let x = 4; const used = [];
  for (const n of tables.tiles.editor_palette) {
    if (n === "LINK") continue;                              // a tool, never a cell of a level
    used.push(n);
    if (n === "GROUND") { put(x, 24, "GROUND_TOP"); }
    else if (n === "PIPE_TL") { put(x, 22, "PIPE_TL"); put(x + 1, 22, "PIPE_TR"); for (const y of [23, 24]) { put(x, y, "PIPE_L"); put(x + 1, y, "PIPE_R"); } }
    else if (n === "HPIPE_LT") { put(x, 23, "HPIPE_LT"); put(x, 24, "HPIPE_LB"); put(x + 1, 23, "HPIPE_T"); put(x + 1, 24, "HPIPE_B"); }
    else if (n === "PIPE_BL") { put(x, 10, "PIPE_BL"); put(x + 1, 10, "PIPE_BR"); put(x, 9, "PIPE_L"); put(x + 1, 9, "PIPE_R"); }
    else if (n === "DOOR_TOP") { put(x, 23, "DOOR_TOP"); put(x, 24, "DOOR_BOT"); }
    else if (n === "POLE_TOP") { put(x, 13, "POLE_TOP"); for (let y = 14; y < 25; y++) put(x, y, "POLE"); }
    else if (n === "LAVA_TOP") { put(x, 23, "LAVA_TOP"); put(x, 24, "LAVA"); }
    else put(x, n === "START" ? 24 : 20, n);
    x += 2;
  }
  // things only the console's rules make: grass kept under a block, a lava surface under lava, ground bared by a coin
  put(140, 24, "STONE"); put(142, 23, "LAVA_TOP"); put(142, 24, "LAVA_TOP"); put(144, 24, "GROUND"); put(144, 23, "COIN"); put(146, 25, "GROUND");
  // a second pipe and a second door to link to
  put(150, 23, "PIPE_TL"); put(151, 23, "PIPE_TR"); put(150, 24, "PIPE_L"); put(151, 24, "PIPE_R");
  put(160, 23, "DOOR_TOP"); put(160, 24, "DOOR_BOT");
  const at = (n) => { const i = cells.indexOf(C[n]); return [Math.floor(i / h), i % h]; };
  const [px, py] = at("PIPE_TL"), [dx, dy] = at("DOOR_TOP"), [sx, sy] = at("START"), [hx, hy] = at("HPIPE_LT");
  const warps = [
    { x: px, y: py, kind: 0, sec: 0, dx: 150, dy: 23, exit: L.EXIT.UP },        // down a pipe, up out of another
    { x: dx, y: dy, kind: 4, sec: 0, dx: 160, dy: 23, exit: L.EXIT.DOOR },      // a door to a door
    { x: 160, y: 23, kind: 4, sec: 0, dx: dx, dy: dy, exit: L.EXIT.DOOR },      // and back
    { x: hx, y: hy, kind: 3, sec: 0, dx: 170, dy: 20, exit: L.EXIT.NONE },      // a sideways pipe to a spot
  ];
  return { file: { name: "MY LEVEL", sections: [{ name: "MAIN", w, h, theme: 5, music: 5, flags: 0, sx, sy, warps, cells }] }, used };
}
const syn = synthetic();
{
  const notes = [];
  const json = L.toJSON(syn.file, tables, notes);
  const text = L.stringify(json);
  const back = L.fromJSON(JSON.parse(text), tables, "MY LEVEL", { asMade: true });
  const d = diffFile(syn.file, back);
  check(`toJSON -> fromJSON: every editor brush (${syn.used.length}), a pipe link, doors both ways`, !d, d || undefined);
  check("toJSON has nothing to say about that level", notes.length === 0, notes.join("; "));
  check("fromJSON understood everything in it", back.unknown.length === 0 && back.notes.length === 0, [...back.unknown, ...back.notes].join("; "));
  const m = json.MAIN;
  check("JSON: the keys of a PC level, numbers written as the PC editor writes them",
    Object.keys(json).join() === "MAIN" && /"WIDTH": 192\.000000/.test(text) && /"HEIGHT": 27\.000000/.test(text) && /"SNOW": 0\.000000/.test(text) && /^\{ "MAIN": \{ "MUSIC": /.test(text));
  check("JSON: the start is the MARIO object one row up", m.OBJECTS[syn.file.sections[0].sx + "," + (syn.file.sections[0].sy - 1)] === "MARIO");
  check("JSON: pipes are tiles", Object.values(m.TILES).includes("18,16") && Object.values(m.TILES).includes("19,17"));
  const vals = Object.values(m.MODIFIERS);
  check("JSON: links are WARP MARKER + TEXT and DESTINATION pairs",
    Object.values(m.MARKERS).filter((v) => v === "WARP MARKER").length === 4 && vals.filter((v) => /^TEXT:D\d+,MAIN$/.test(v)).length === 4 && vals.filter((v) => /^DESTINATION:D\d+$/.test(v)).length === 4);
  // read as a plain PC level (not asMade) only the console's own oddities change: the grass and lava rules, the start mark
  const plain = L.fromJSON(JSON.parse(text), tables, "MY LEVEL");
  const s0 = syn.file.sections[0], s1 = plain.sections[0], odd = new Set();
  const N = {}; for (const c of tables.tiles.cells) N[c.code] = c.name;
  for (let i = 0; i < s0.cells.length; i++) if (s0.cells[i] !== s1.cells[i]) odd.add(N[s0.cells[i]] + ">" + N[s1.cells[i]]);
  const allowed = ["START>AIR", "GROUND_TOP>GROUND", "GROUND>GROUND_TOP", "LAVA_TOP>LAVA", "PINE>TREE_TOP", "CASTLE_TOP>CASTLE_BG", "BRICK_MULTI>Q_MULTI"];
  check("read as a PC level: the same but for the grass and lava rules and three look-alikes", [...odd].every((o) => allowed.includes(o)) && !diffSection({ ...s0, cells: s1.cells }, s1), [...odd].join(" "));
}
{ // two sections, a link from one to the other and back
  const a = syn.file.sections[0], b = { ...a, name: "CAVE", theme: 1, music: 1, warps: [{ x: a.warps[0].x, y: a.warps[0].y, kind: 0, sec: 0, dx: 150, dy: 23, exit: L.EXIT.UP }] };
  const two = { name: "TWO", sections: [{ ...a, warps: [{ ...a.warps[0], sec: 1 }] }, b] };
  const notes = [], json = L.toJSON(two, tables, notes);
  const d = diffFile(two, L.fromJSON(JSON.parse(L.stringify(json)), tables, "TWO", { asMade: true }));
  check("toJSON -> fromJSON: two sections linked both ways", !d && notes.length === 0 && Object.keys(json).join() === "MAIN,CAVE", d || notes.join("; "));
}

// ---------------------------------------------------------------- music
{ // every tune of the PC game has its own music number; a MUSIC name comes back from a level as it went in
  const first8 = ["LAND", "CAVE", "CASTLE", "SWIM", "SECRET", "ATHLETIC", "BOSS", "GHOST"];
  check("music numbers 0-7 are what they always were, and no two names share one",
    first8.every((n, i) => L.MUSIC[n] === i) && new Set(Object.values(L.MUSIC)).size === L.MUSIC_NAMES.length && L.MUSIC_NAMES.every((n, i) => L.MUSIC[n] === i) && L.MUSIC_NAMES.length <= 256);
  const base = L.toJSON(syn.file, tables);
  const through = (name) => {
    const json = JSON.parse(L.stringify(base)); json.MAIN.MUSIC = name;
    const f = L.fromJSON(json, tables, "M", { asMade: true });
    const rom = L.unpackRom(L.packRom([f], FIRST_BANK, font, NBANKS).bytes, FIRST_BANK, font)[0];
    return [f.sections[0].music, L.toJSON(rom, tables).MAIN.MUSIC];
  };
  const wrong = L.MUSIC_NAMES.filter((n) => { const [num, back] = through(n); return num !== L.MUSIC[n] || back !== n; });
  check(`all ${L.MUSIC_NAMES.length} MUSIC names: fromJSON -> packRom -> unpackRom -> toJSON gives the name back`, wrong.length === 0, wrong.join(", "));
  check("a MUSIC name nobody knows plays LAND; the PC game's display names are read too",
    through("NO SUCH TUNE")[1] === "LAND" && through("MARSH")[1] === "YOSHI" && through("DREAM CAVE")[1] === "SUBCON CAVE");
  // the levels on the cartridge (levels/) and the PC levels: every section's MUSIC survives
  const dirs = [path.join(here, "..", "levels"), levelDir].filter((d) => fs.existsSync(d));
  const usedNames = new Set(); let sections = 0; const lost = [];
  for (const d of dirs) for (const n of fs.readdirSync(d).filter((f) => f.endsWith(".json")).sort()) {
    const json = rd(path.join(d, n));
    let f = null; try { f = L.fromJSON(json, tables, n.replace(/\.json$/, "").trim()); } catch (e) { continue; }
    const back = L.toJSON(L.unpackRom(L.packRom([f], FIRST_BANK, font, NBANKS).bytes, FIRST_BANK, font)[0], tables);
    // (fromJSON puts MAIN first: compare section by section through f, which keeps each section's name)
    const got = Object.values(back).map((s) => s.MUSIC);
    f.sections.forEach((sec, i) => { const m = json[sec.name] && json[sec.name].MUSIC; if (typeof m !== "string") return;
      usedNames.add(m); sections++; if (got[i] !== m) lost.push(`${n} section ${sec.name}: ${m} -> ${got[i]}`); });
  }
  check(`the MUSIC of every section of the levels in levels/ and the PC levels (${sections} sections, ${usedNames.size} names) survives import -> ROM -> export`,
    sections > 0 && lost.length === 0, lost.slice(0, 5).join("; "));
  const unknown = [...usedNames].filter((m) => !(m in L.MUSIC));
  check("every MUSIC name those levels use has a tune", unknown.length === 0, unknown.join(", "));
}

// ---------------------------------------------------------------- battery RAM
{
  const s = syn.file.sections[0];
  const img = L.packSave(s);
  const end = 0x6000 + L.SAVE_LEVEL + L.sectionBytes(s).length;
  check("packSave: 8192 bytes, 'P' 'E' 1 and the end address at $6800, the level at $6810",
    img.length === 8192 && img[0x800] === 0x50 && img[0x801] === 0x45 && img[0x802] === 1 && (img[0x803] | img[0x804] << 8) === end && img[0x810] === (s.w & 255) && img[0x812] === s.h);
  const back = L.readSave(img);
  check("readSave gives the level back", back && !diffSection(s, back), back ? diffSection(s, back) : "null");
  check("packSave takes a file with one section", !diffSection(s, L.readSave(L.packSave(syn.file))));
  const old = new Uint8Array(8192).fill(0xAA);
  L.putSave(old, s);
  check("putSave leaves the scratch memory below $6800 alone", old[0] === 0xAA && old[0x7FF] === 0xAA && !diffSection(s, L.readSave(old)));
  check("readSave: no level in empty or foreign memory", L.readSave(new Uint8Array(8192)) === null && L.readSave(new Uint8Array(8192).fill(0xFF)) === null && L.readSave(null) === null);
  const cut = img.slice(); cut[0x803] = 0x20; cut[0x804] = 0x68;
  check("readSave: an end address that does not match is no level", L.readSave(cut) === null);
  // the editor's own empty level (src/edit.s new_level): 192 columns of  4, AIR, $C0+23, GROUND_TOP, GROUND, 4
  const fresh = new Uint8Array(8192); fresh.set([0x50, 0x45, 1], 0x800); fresh.set([192, 0, 27, 0, 0, 0, 0, 2, 0, 24, 0, 0], 0x810);
  for (let x = 0; x < 192; x++) fresh.set([4, 0, 0xC0 + 23, C.GROUND_TOP, C.GROUND, 4], 0x81C + x * 6);
  const fe = 0x6000 + 0x81C + 192 * 6; fresh[0x803] = fe & 255; fresh[0x804] = fe >> 8;
  const fs0 = L.readSave(fresh);
  check("readSave: the editor's fresh level", fs0 && fs0.w === 192 && fs0.h === 27 && fs0.cells[25] === C.GROUND_TOP && fs0.cells[24] === 0);
  check("  and it is bytes for bytes what sectionBytes makes", fs0 && Buffer.compare(Buffer.from(L.packSave(fs0)).subarray(0x800), Buffer.from(fresh).subarray(0x800)) === 0);
  const tall = { ...s, h: 225, cells: new Uint8Array(s.w * 225) };
  check("packSave refuses a level taller than 224 rows", /taller/.test(throws(() => L.packSave(tall)) || ""));
  check("packSave refuses a file with two sections", /one section/.test(throws(() => L.packSave({ name: "X", sections: [s, s] })) || ""));
  const big = { ...s, w: 2000, cells: new Uint8Array(2000 * s.h).map((_, i) => 1 + (i % 2)) };
  check("packSave refuses a level that does not fit", /holds/.test(throws(() => L.packSave(big)) || ""));
  check("packSave refuses a link into another section", /another section/.test(throws(() => L.packSave({ ...s, warps: [{ ...s.warps[0], sec: 1 }] })) || ""));
  const fit = files.filter((f) => f.sections.length === 1 && !throws(() => L.packSave(f)));
  const bad = fit.filter((f) => diffSection(f.sections[0], L.readSave(L.packSave(f))));
  check(`PC levels of one section that fit the editor (${fit.length}): packSave -> readSave`, bad.length === 0, bad.map((f) => f.name).join(", "));
}

console.log(`${checks - failures} of ${checks} checks passed; ${files.length} PC levels, ${exactBack} of them come back cell for cell through toJSON`);
process.exit(failures ? 1 : 0);
