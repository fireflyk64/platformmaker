#!/usr/bin/env node
// The browser page (web/) in headless Chrome.   node tools/t_web.mjs      (after: make && web/prepare.sh)
//
// Serves the page the way it is published: /platformmaker/ = web/, and beside it /fsub/ from the site
// checkout that has the emulator (fsub/nes/mesen.js, mesen.wasm).  Then checks that
//   - the page loads, the console runs and draws, keys and a touch button reach the controllers;
//   - a PC level put on the cartridge is in the ROM, the title lists it (read off the picture) and plays it,
//     it is still there after a reload, and "Back to the original cartridge" takes it off;
//   - "Open in the editor" puts a one-section level into battery memory and the editor opens it;
//   - a change made in the editor is kept across a reload;
//   - "Take my level out" gives JSON that L.fromJSON reads back to the same cells;
//   - the .nes and .sav downloads are the cartridge and its battery memory.
// Environment: SITE (the site checkout, default ~/dev/fireflyk64.github.io), PLAYWRIGHT_DIR (a folder whose
// node_modules has playwright), CHROME, LEVEL (the PC level to bring), SHOT_DIR (screenshots), PORT.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import http from "node:http";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const web = path.join(here, "..", "web");
const site = process.env.SITE || path.join(os.homedir(), "dev", "fireflyk64.github.io");
const levelPath = process.env.LEVEL || path.join(os.homedir(), "dev", "mario_editor", "Level", "END.json");
const shots = process.env.SHOT_DIR || fs.mkdtempSync(path.join(os.tmpdir(), "platformmaker-"));
const require = createRequire(import.meta.url);
const L = require("./level.js");
const rd = (p) => JSON.parse(fs.readFileSync(p, "utf8"));
const tables = { tiles: rd(path.join(here, "..", "build", "tiles.json")), tilemap: rd(path.join(here, "..", "build", "tilemap.json")),
  objmap: rd(path.join(here, "..", "build", "objmap.json")), collision: rd(path.join(here, "tile_collision.json")) };

for (const f of ["game.nes", "tables.json", "level.js"]) if (!fs.existsSync(path.join(web, f))) { console.error(`web/${f} is missing: run web/prepare.sh`); process.exit(2); }
// (the checks read the game's memory by build/game.lbl: the page must have that very build)
if (Buffer.compare(fs.readFileSync(path.join(web, "game.nes")), fs.readFileSync(path.join(here, "..", "build", "game.nes")))) { console.error("web/game.nes is not build/game.nes: run web/prepare.sh"); process.exit(2); }
if (!fs.existsSync(path.join(site, "fsub", "nes", "mesen.wasm"))) { console.error(`no emulator at ${site}/fsub/nes: set SITE`); process.exit(2); }

// where the game keeps what the checks read (ld65's labels; all in the console's 2 KB of RAM)
const labels = {};
for (const line of fs.readFileSync(path.join(here, "..", "build", "game.lbl"), "utf8").split("\n")) { const m = /^al ([0-9A-F]+) \.(\w+)$/.exec(line.trim()); if (m) labels[m[2]] = parseInt(m[1], 16); }
for (const n of ["gstate", "nfiles", "menu_sel", "cur_file", "lvl_w"]) if (!(labels[n] < 0x800)) { console.error("no label " + n + " in build/game.lbl"); process.exit(2); }
const GS_TITLE = 0, GS_PLAY = 1, GS_EDIT = 2;

// ---------------------------------------------------------------- the site
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".wasm": "application/wasm" };
const server = http.createServer((req, res) => {
  const url = decodeURIComponent(req.url.split("?")[0]);
  let file = null;
  if (url.startsWith("/platformmaker/")) file = path.join(web, url.slice(15) || "index.html");
  else if (url.startsWith("/fsub/")) file = path.join(site, "fsub", url.slice(6));
  if (!file || file.includes("..") || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end("not found"); return; }
  res.writeHead(200, { "Content-Type": TYPES[path.extname(file)] || "application/octet-stream", "Cache-Control": "no-store" });
  fs.createReadStream(file).pipe(res);
});
await new Promise((ok) => server.listen(Number(process.env.PORT) || 0, "127.0.0.1", ok));
const pageUrl = `http://localhost:${server.address().port}/platformmaker/`;

// ---------------------------------------------------------------- the browser
const pwDir = process.env.PLAYWRIGHT_DIR || path.join(os.homedir(), "dev", "dosbox3d", "build-web", "playwright");
let chromium;
try { ({ chromium } = createRequire(path.join(pwDir, "package.json"))("playwright")); }
catch (err) { console.error(`no playwright in ${pwDir}: set PLAYWRIGHT_DIR (${err.message})`); process.exit(2); }
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox", "--autoplay-policy=no-user-gesture-required"] });

let failures = 0;
const check = (what, ok, detail) => { if (!ok) failures++; console.log(`${ok ? "ok  " : "FAIL"} ${what}${detail === undefined ? "" : ": " + (typeof detail === "string" ? detail : JSON.stringify(detail))}`); };
const sleep = (s) => new Promise((r) => setTimeout(r, s * 1000));
const context = await browser.newContext({ viewport: { width: 1300, height: 900 }, acceptDownloads: true });
const page = await context.newPage();
const errs = []; page.on("pageerror", (e) => errs.push(e.message)); page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
page.on("dialog", (d) => d.accept());                       // "this replaces the level in the editor": yes
const started = () => page.waitForFunction(() => window.platformMaker && window.platformMaker.running, null, { timeout: 30000 });
const ram = (name) => page.evaluate((a) => { const m = window.platformMaker.mesen; return m.HEAPU8[m._nes_ram() + a]; }, labels[name]);
const ram16 = (name) => page.evaluate((a) => { const m = window.platformMaker.mesen; return m.HEAPU8[m._nes_ram() + a] | m.HEAPU8[m._nes_ram() + a + 1] << 8; }, labels[name]);
const frames = () => page.evaluate(() => window.platformMaker.mesen._nes_frames());
const tap = async (key, hold = 0.08) => { await page.keyboard.down(key); await sleep(hold); await page.keyboard.up(key); await sleep(0.15); };
const untilState = async (gs) => { for (let i = 0; i < 40 && (await ram("gstate")) !== gs; i++) await sleep(0.1); return (await ram("gstate")) === gs; };
// the 8 x 8 picture of a tile position on the screen, as a string of lit / unlit pixels
// (the name table's first row is drawn from line 24, under the status bar: src/defs.inc)
const TOP = 24;
const glyph = (col, row) => page.evaluate(([col, row, TOP]) => {
  const m = window.platformMaker.mesen, w = m._nes_fb_w(), px = new Uint32Array(m.HEAPU8.buffer, m._nes_fb(), w * m._nes_fb_h());
  const back = px[0]; let s = "";
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) s += px[(TOP + row * 8 + y) * w + col * 8 + x] === back ? "." : "#";
  return s;
}, [col, row, TOP]);
const sramLevel = () => page.evaluate(() => { const s = window.platformMaker.L.readSave(window.platformMaker.sram()); return s && { ...s, cells: [...s.cells] }; });
const same = (a, b) => a && b && a.w === b.w && a.h === b.h && a.sx === b.sx && a.sy === b.sy && a.theme === b.theme && JSON.stringify(a.warps) === JSON.stringify(b.warps)
  && a.cells.length === b.cells.length && a.cells.every((c, i) => c === b.cells[i]);

try {
  // ---- the page, the console
  await page.goto(pageUrl);
  await started();
  await sleep(2);
  const f0 = await frames(); await sleep(2); const f1 = await frames();
  const fps = (f1 - f0) / 2;
  check("the page loads and the console runs", fps > 50 && fps < 70, { framesPerSecond: fps });
  const pic = await page.evaluate(() => { const m = window.platformMaker.mesen, w = m._nes_fb_w(), h = m._nes_fb_h(); return { w, h, colours: new Set(new Uint32Array(m.HEAPU8.buffer, m._nes_fb(), w * h)).size,
    canvas: (() => { const c = document.getElementById("screen"), d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data; let lit = 0; for (let i = 0; i < d.length; i += 4) if (d[i] | d[i + 1] | d[i + 2]) lit++; return lit; })(),
    crisp: getComputedStyle(document.getElementById("screen")).imageRendering, shown: document.getElementById("screen").getBoundingClientRect().width }; });
  check("the picture: 256 x 240, not blank, drawn on the canvas with crisp pixels", pic.w === 256 && pic.h === 240 && pic.colours > 1 && pic.canvas > 500 && pic.crisp === "pixelated" && pic.shown >= 512, pic);
  check("the title menu is up", (await ram("gstate")) === GS_TITLE);
  const baseCount = await page.evaluate(() => window.platformMaker.baseFiles.length);
  check("the menu counts the cartridge's levels", (await ram("nfiles")) === baseCount && baseCount > 0, { nfiles: await ram("nfiles"), baseCount });
  await page.screenshot({ path: path.join(shots, "1-title.png") });
  // keys: player 1's arrow moves the menu; player 2's keys reach controller 2
  await tap("ArrowDown");
  check("player 1's keys: the down arrow moves the menu", (await ram("menu_sel")) === 1, await ram("menu_sel"));
  await tap("ArrowUp");
  await page.keyboard.down("KeyG"); await page.keyboard.down("KeyD"); await sleep(0.15);
  const two = await page.evaluate(() => window.platformMaker.seats.map((s) => s.cur));
  await page.keyboard.up("KeyG"); await page.keyboard.up("KeyD"); await sleep(0.15);
  check("player 2's keys (G = A, D = right) reach controller 2 only", two[0] === 0 && two[1] === (1 << 8 | 1 << 7), two);

  check("sound runs once a key was pressed (the AudioWorklet takes the console's samples)", await page.evaluate(() => window.platformMaker.sound));

  // ---- put a PC level on the cartridge
  const levelName = path.basename(levelPath).replace(/\.json$/, "");
  const want = L.fromJSON(rd(levelPath), tables, levelName);
  await page.setInputFiles("#pick", levelPath);
  await page.waitForFunction(() => window.platformMaker.dropped.length === 1);
  check("a level file is converted and listed", await page.evaluate(() => !!window.platformMaker.dropped[0].file && !document.getElementById("toCart").disabled), await page.locator("#dropped").innerText());
  await page.click("#toCart");
  await page.waitForFunction(() => window.platformMaker.added.length === 1);
  await sleep(1.5);
  const inRom = await page.evaluate(() => { const p = window.platformMaker, r = p.rom, n = r[4] * 2 - 5; const f = p.L.unpackRom(r.subarray(16 + 3 * 0x2000, 16 + (3 + n) * 0x2000), 3, p.tables.tiles.font);
    return { count: f.length, first: f[0].name, sections: f[0].sections.map((s) => ({ ...s, cells: [...s.cells] })), second: f[1].name, baseFirst: p.baseFiles[0].name } });
  check("the ROM's level banks: the new level first, then the ones it came with", inRom.count === baseCount + 1 && inRom.first === levelName.toUpperCase() && inRom.second === inRom.baseFirst
    && inRom.sections.length === want.sections.length && inRom.sections.every((s, i) => same(s, { ...want.sections[i], cells: [...want.sections[i].cells] })), { count: inRom.count, first: inRom.first, second: inRom.second });
  check("the console restarted on it: the menu counts one more level", (await ram("gstate")) === GS_TITLE && (await ram("nfiles")) === baseCount + 1, await ram("nfiles"));
  // The title writes the picked level's name at tile row 18 from column 8.  Its letters are compared with the
  // same letters elsewhere on the title: "LEFT AND RIGHT PICK THE LEVEL" (row 21 from column 2) and "PLATFORM MAKER" (row 3 from column 9).
  const known = {}; const lines = [["LEFT AND RIGHT PICK THE LEVEL", 2, 21], ["PLATFORM MAKER", 9, 3], ["1 PLAYER GAME", 8, 8]];
  for (const [text, col, row] of lines) for (let i = 0; i < text.length; i++) if (!(text[i] in known)) known[text[i]] = await glyph(col + i, row);
  const shown = levelName.toUpperCase().slice(0, 16).padEnd(16, " ");
  let read = "", readable = true;
  for (let i = 0; i < 16; i++) { const g = await glyph(8 + i, 18); const ch = Object.keys(known).find((k) => known[k] === g); read += ch || "?"; if (!(shown[i] in known)) readable = false; }
  check("the title lists the new level by name", readable ? read === shown : read.trim().length === shown.trim().length, { onScreen: read.trim(), expected: shown.trim(), allLettersKnown: readable });
  await page.screenshot({ path: path.join(shots, "2-title-with-level.png") });
  await tap("Enter");
  check("START plays it: the game opens level 0 with its size", (await untilState(GS_PLAY)) && (await ram("cur_file")) === 0 && (await ram16("lvl_w")) === want.sections[0].w, { gstate: await ram("gstate"), cur_file: await ram("cur_file"), lvl_w: await ram16("lvl_w") });
  await sleep(1.5);
  await page.screenshot({ path: path.join(shots, "3-playing-the-level.png") });
  // it is kept: after a reload the cartridge still has it
  await page.reload(); await started(); await sleep(1.5);
  check("after a reload the added level is still on the cartridge", (await ram("nfiles")) === baseCount + 1 && await page.evaluate(() => window.platformMaker.added.length === 1 && !document.getElementById("original").hidden), await ram("nfiles"));
  const romDl = page.waitForEvent("download"); await page.click("#dlRom");
  const romFile = await (await romDl).path();
  check("the .nes download is the cartridge with the level", Buffer.compare(fs.readFileSync(romFile), Buffer.from(await page.evaluate(() => [...window.platformMaker.rom]))) === 0 && fs.statSync(romFile).size === fs.statSync(path.join(web, "game.nes")).size);
  await page.click("#original");
  await page.waitForFunction(() => window.platformMaker.added.length === 0);
  await sleep(1.5);
  check("back to the original cartridge", (await ram("nfiles")) === baseCount && await page.evaluate(() => { const p = window.platformMaker; return p.rom.length === p.original.length && p.rom.every((b, i) => b === p.original[i]); }));
  // levels that do not fit are refused in words, and nothing changes
  const refused = await page.evaluate(async () => {
    const p = window.platformMaker, big = (i) => new File([JSON.stringify({ MAIN: { MUSIC: "LAND", OBJECTS: Object.fromEntries(Array.from({ length: 60000 }, (_, k) => [(k % 3000) + "," + ((k / 3000 | 0) * 2 + (k % 2)), "COIN"])), TILES: {}, TILES_BG: {}, MARKERS: {}, MODIFIERS: {}, WIDTH: 3000, HEIGHT: 41, BACKGROUND: "CLASSIC" } })], "BIG" + i + ".json");
    await p.bring(Array.from({ length: 12 }, (_, i) => big(i)));
    document.getElementById("toCart").click(); await new Promise((r) => setTimeout(r, 1500));
    const out = { note: document.getElementById("bringNote").textContent, added: p.added.length, same: p.rom === p.original };
    document.getElementById("clearDropped").click();
    return out;
  });
  check("levels that do not fit: said clearly, nothing changed", /do not fit/.test(refused.note) && refused.added === 0 && refused.same, refused.note);

  // ---- open a level in the editor
  let edPath = levelPath, edFile = want;
  if (want.sections.length !== 1 || (() => { try { L.packSave(want); return false; } catch (e) { return true; } })()) {
    // (the level brought has several sections or is too big for the editor: any PC level that fits)
    const dir = path.dirname(levelPath);
    for (const n of fs.readdirSync(dir).filter((f) => f.endsWith(".json")).sort()) { try { const f = L.fromJSON(rd(path.join(dir, n)), tables, n.replace(/\.json$/, "")); L.packSave(f); edPath = path.join(dir, n); edFile = f; break; } catch (e) { /* next */ } }
  }
  await page.setInputFiles("#pick", edPath);
  await page.waitForFunction(() => window.platformMaker.dropped.length === 1);
  const openBtn = page.locator("#dropped li button", { hasText: "Open in the editor" });
  check("\"Open in the editor\" is offered for a one-section level that fits (" + path.basename(edPath) + ")", await openBtn.isEnabled());
  await openBtn.click(); await sleep(1.5);
  const START = tables.tiles.cells.find((c) => c.name === "START").code;
  const s0 = edFile.sections[0], marked = { ...s0, cells: [...s0.cells] };
  if (marked.cells[s0.sx * s0.h + s0.sy] === 0) marked.cells[s0.sx * s0.h + s0.sy] = START;
  check("the level is in battery memory (with the editor's start mark)", same(await sramLevel(), marked));
  check("the console restarted", (await ram("gstate")) === GS_TITLE);
  await tap("ArrowDown"); await tap("ArrowDown"); await tap("Enter");
  check("MAKE A LEVEL opens it in the editor", (await untilState(GS_EDIT)) && (await ram16("lvl_w")) === s0.w, { gstate: await ram("gstate"), lvl_w: await ram16("lvl_w") });
  await sleep(1);
  await page.screenshot({ path: path.join(shots, "4-editor.png") });
  check("the editor left the level as it was put in", same(await sramLevel(), marked));
  // a multi-section level is not offered to the editor
  const multi = fs.readdirSync(path.dirname(levelPath)).filter((f) => f.endsWith(".json")).map((n) => path.join(path.dirname(levelPath), n)).find((p) => Object.keys(rd(p)).length > 1);
  if (multi) {
    await page.setInputFiles("#pick", multi);
    await page.waitForFunction(() => window.platformMaker.dropped.length === 2);
    check("a level of several sections cannot be opened in the editor, and the page says why", await page.evaluate(() => { const d = window.platformMaker.dropped[1]; return !!d.editorError && [...document.querySelectorAll("#dropped li")][1].querySelector("button").disabled; }),
      await page.evaluate(() => window.platformMaker.dropped[1].editorError));
    await page.click("#clearDropped");
  }

  // ---- change it in the editor, keep it, take it out
  await tap("ArrowUp"); await tap("ArrowUp"); await tap("ArrowUp"); await tap("ArrowRight"); await tap("ArrowRight");
  await tap("KeyX", 0.15);                                   // A: put the brush
  await sleep(0.3);
  const edited = await sramLevel();
  check("A in the editor changes the level in battery memory", edited && !same(edited, marked) && edited.w === marked.w);
  await sleep(3.5);                                          // (kept a few seconds after it changed)
  const stored = await page.evaluate(() => { const t = localStorage.getItem("platformmaker:sram"); const b = Uint8Array.from(atob(t), (c) => c.charCodeAt(0)); const s = window.platformMaker.L.readSave(b); return s && { ...s, cells: [...s.cells] }; });
  check("the changed level is kept in the browser a few seconds later", same(stored, edited));
  const dl = page.waitForEvent("download");
  await page.fill("#outName", "TAKEN OUT");
  await page.click("#takeOut");
  const got = await dl;
  const text = fs.readFileSync(await got.path(), "utf8");
  const json = JSON.parse(text);
  const back = L.fromJSON(json, tables, "TAKEN OUT", { asMade: true });
  check("\"Take my level out\": a .json named from the box", got.suggestedFilename() === "TAKEN OUT.json" && Object.keys(json).join() === "MAIN" && /"WIDTH": \d+\.000000/.test(text), got.suggestedFilename());
  check("  L.fromJSON reads it back to the same cells", back.sections.length === 1 && same({ ...back.sections[0], cells: [...back.sections[0].cells] }, edited), await page.locator("#takeNote").innerText());
  check("  and as a plain PC level it reads without complaint", (() => { const f = L.fromJSON(json, tables, "X"); return f.unknown.length === 0 && f.sections[0].w === edited.w; })());
  // brought back to the page, the file is known as its own and comes back the same
  await page.setInputFiles("#pick", { name: "TAKEN OUT.json", mimeType: "application/json", buffer: Buffer.from(text) });
  await page.waitForFunction(() => window.platformMaker.dropped.length === 1);
  check("  brought back to the page it is the same level", same(await page.evaluate(() => { const s = window.platformMaker.dropped[0].file.sections[0]; return { ...s, cells: [...s.cells] }; }), edited));
  const savDl = page.waitForEvent("download"); await page.click("#dlSav");
  const sav = fs.readFileSync(await (await savDl).path());
  check("the .sav download: 8192 bytes holding the level", sav.length === 8192 && same((() => { const s = L.readSave(new Uint8Array(sav)); return s && { ...s, cells: [...s.cells] }; })(), edited));
  await page.reload(); await started(); await sleep(1);
  check("after a reload the editor's level is back in the console", same(await sramLevel(), edited));
  await tap("ArrowUp"); await tap("Enter");                  // PLAY MY LEVEL is the last line: up from the first
  check("PLAY MY LEVEL plays it", (await untilState(GS_PLAY)) && (await ram("cur_file")) === 0xFF && (await ram16("lvl_w")) === edited.w, { gstate: await ram("gstate"), cur_file: await ram("cur_file") });
  await sleep(1.5);
  await page.screenshot({ path: path.join(shots, "5-play-my-level.png") });
  // a .sav loaded back replaces it
  await page.setInputFiles("#pickSav", { name: "other.sav", mimeType: "application/octet-stream", buffer: Buffer.from(L.packSave(s0)) });
  await sleep(1.5);
  check("a .sav loaded back is the editor's level", same(await sramLevel(), { ...s0, cells: [...s0.cells] }) && (await ram("gstate")) === GS_TITLE);
  check("no page errors", errs.length === 0, errs.slice(0, 3));
  await context.close();

  // ---- a phone: the touch buttons are player 1's
  const phone = await browser.newContext({ viewport: { width: 390, height: 800 }, hasTouch: true, isMobile: true });
  const pp = await phone.newPage();
  await pp.goto(pageUrl);
  await pp.waitForFunction(() => window.platformMaker && window.platformMaker.running, null, { timeout: 30000 });
  await sleep(1);
  const lay = await pp.evaluate(() => ({ pads: getComputedStyle(document.getElementById("pads")).display, screen: document.getElementById("screen").getBoundingClientRect().width, page: document.documentElement.scrollWidth }));
  check("phone: the touch buttons are shown and the screen fits", lay.pads === "flex" && lay.screen >= 256 && lay.screen <= 390 && lay.page <= 390, lay);
  const press = async (sel, at) => { const b = await pp.locator(sel).boundingBox(); const x = b.x + b.width * (at ? at[0] : 0.5), y = b.y + b.height * (at ? at[1] : 0.5);
    await pp.evaluate(([sel, x, y]) => document.querySelector(sel).dispatchEvent(new PointerEvent("pointerdown", { pointerId: 7, clientX: x, clientY: y, bubbles: true, cancelable: true })), [sel, x, y]);
    await sleep(0.15); const cur = await pp.evaluate(() => window.platformMaker.seats[0].cur);
    await pp.evaluate(([sel, x, y]) => document.querySelector(sel).dispatchEvent(new PointerEvent("pointerup", { pointerId: 7, clientX: x, clientY: y, bubbles: true })), [sel, x, y]);
    await sleep(0.1); return cur; };
  const bits = [await press("#ab button[data-k=A]"), await press("#mid button[data-k=start]"), await press("#dpad", [0.85, 0.5]), await press("#dpad", [0.5, 0.15])];
  check("phone: A, START and the d-pad (right, up) reach controller 1", bits[0] === 1 << 8 && bits[1] === 1 << 3 && bits[2] === 1 << 7 && bits[3] === 1 << 4 && (await pp.evaluate(() => window.platformMaker.seats[0].cur)) === 0, bits);
  await pp.screenshot({ path: path.join(shots, "6-phone.png") });
  await phone.close();
} catch (err) {
  failures++; console.log("FAIL the test itself stopped: " + (err.stack || err));
  if (errs.length) console.log("     page errors: " + errs.slice(0, 5).join(" | "));
  try { await page.screenshot({ path: path.join(shots, "failure.png") }); } catch (e) { /* the page is gone */ }
}
await browser.close(); server.close();
console.log(`screenshots: ${shots}`);
console.log(failures ? `${failures} FAILED` : "all passed");
process.exit(failures ? 1 : 0);
