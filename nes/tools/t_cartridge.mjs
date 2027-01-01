// After web/prepare.sh, pass one or more local donor files to this test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { reskin } from "../web/cartridge.js";
import { Skin } from "../web/skin.js";

const read = name => readFileSync(new URL("../web/" + name, import.meta.url));
const manifest = JSON.parse(read("skin.json"));
const stock = new Uint8Array(read("game.nes"));
const files = process.argv.slice(2);
assert(files.length, "Pass a supported .nes or .fds file");
for (const path of files) {
  const data = readFileSync(path);
  const rom = await reskin(new Blob([data]), stock, manifest);
  const skin = new Skin(rom,manifest);
  const cell = name => ["tl","tr","bl","br","pal","bd"].map(q =>
    rom[skin.table("cells",q,manifest.cells.names[name])]);
  assert.deepEqual(cell("BRICK"), cell("BRICK_VINE"));
  assert.deepEqual(cell("Q_COIN"), cell("Q_STAR"));
  assert.deepEqual(cell("AIR"), cell("HID_MUSH"));
  assert.notDeepEqual(cell("PIPE_TL"), cell("PIPE_TR"));
  assert.notDeepEqual(cell("POLE_TOP"), cell("POLE"));
  assert.notDeepEqual(cell("STONE"), cell("USED"));
  for (const name in manifest.cells.names) {
    const ids = cell(name);
    assert(ids[4] < 4 && ids.slice(0,4).every(t=>t < manifest.cells.tiles),name);
  }
  for (const {offset,w,h,name} of manifest.backdrops)
    assert.notDeepEqual(rom.slice(offset,offset+1024+w*h),stock.slice(offset,offset+1024+w*h),name);
  for (const name in manifest.sprites.frames) {
    const ids = skin.blocks(name).flatMap(([, , b]) =>
      ["tl","tr","bl","br"].map(q=>rom[skin.table("sprites",q,b)]));
    assert(ids.some(t=>rom.slice(skin.spr(t),skin.spr(t)+16).some(Boolean)),name);
  }
  assert.deepEqual(stock, new Uint8Array(read("game.nes")));
  const corrupt = data.slice();
  corrupt[data.length === 786448 ? 524304 : data.length >= 65500 ? 400 : data.length-8192] ^= 1;
  await assert.rejects(reskin(new Blob([corrupt]),stock,manifest),/Unsupported/);
  console.log("Passed",path);
}
