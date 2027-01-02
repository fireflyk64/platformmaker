// An example re-skin: a clockwork robot, new colours, a new brick, a new cave wall, two tunes and a jump sound.
//   node examples/reskin.ts [build/game.nes [build/skin.json [out.nes]]]      (Node 23.6 or later; or npx tsx)
// It makes the same ROM, byte for byte, as examples/reskin.py.
import { readFileSync, writeFileSync } from "node:fs";
import { Skin, type Kit, type Manifest, type Song, type Voice } from "../tools/skin.ts";

const [romPath = "build/game.nes", mapPath = "build/skin.json", outPath = "build/reskin_ts.nes"] = process.argv.slice(2);
const s = new Skin(readFileSync(romPath), JSON.parse(readFileSync(mapPath, "utf8")) as Manifest);

// ---- colours: console colour numbers ($00-$3F)
s.setSpritePalette(0, [0x17, 0x27, 0x30]); // player 1: brown, orange, white
s.setSpritePalette(1, [0x1c, 0x2c, 0x30]); // player 2: teal
s.setHeroColours(0, [0x16, 0x26], true); // with the fire power: red
s.setHeroColours(1, [0x14, 0x24], true);
s.m.backdrops.forEach((_, theme) => s.setThemePalette(theme, 1, [0x08, 0x18, 0x38])); // the grey blocks become brass

// ---- the hero: drawn with rectangles, one picture per frame
const canvas = (w: number, h: number): number[][] => Array.from({ length: h }, () => new Array<number>(w).fill(0));
function rect(p: number[][], x: number, y: number, w: number, h: number, c: number) {
  for (let yy = y; yy < y + h; yy++) for (let xx = x; xx < x + w; xx++) p[yy][xx] = c;
}
function robot(legs: [number, number], armsUp = false, low = 0): number[][] {
  const p = canvas(16, 32), t = 4 + low; // t: the top of the head
  rect(p, 7, t - 3, 2, 3, 1); rect(p, 6, t - 4, 4, 1, 2); // aerial
  rect(p, 3, t, 10, 9, 1); rect(p, 4, t + 1, 8, 7, 2); // head
  rect(p, 5, t + 3, 2, 2, 3); rect(p, 9, t + 3, 2, 2, 3); // eyes
  rect(p, 6, t + 6, 4, 1, 1); // mouth
  rect(p, 4, t + 10, 8, 10 - low, 1); rect(p, 6, t + 12, 4, 3, 3); // body and its window
  const ay = armsUp ? t + 5 : t + 11;
  rect(p, 1, ay, 2, 6, 2); rect(p, 13, ay, 2, 6, 2); // arms
  for (const [x, dy] of [[4, legs[0]], [9, legs[1]]]) { // legs and feet
    rect(p, x, 24, 3, 6 - dy, 2); rect(p, x - 1, 30 - dy, 5, 2, 1);
  }
  return p;
}
// the small hero: the head, and every third line below it
const small = (big: number[][]) => [...big.slice(1, 13), ...[20, 24, 28, 31].map((y) => big[y])];
const frames: Record<string, number[][]> = {
  STAND: robot([0, 0]), WALK1: robot([2, 0]), WALK2: robot([0, 2]), JUMP: robot([3, 0], true),
  HURT: robot([3, 3], true), DUCK: robot([0, 0], false, 6),
};
for (const [name, big] of Object.entries(frames)) s.setHero(name, big, small(big));

// ---- a creature (16x16) and a block, as text: . is see-through, 1 2 3 the palette's colours
const WALKER = ["................", "....11111111....", "...1222222221...", "..122222222221..",
                "..123322223321..", "..123322223321..", "..122222222221..", "..122111111221..",
                "..122222222221..", "...1222222221...", "....11111111....", ".....11..11.....",
                ".....11..11.....", "....111..111....", "...1111..1111...", "................"];
s.setSprite("GOOMBA1", WALKER, 3);
s.setSprite("GOOMBA2", [...WALKER.slice(0, 11), WALKER[11], WALKER[13], WALKER[14], WALKER[15], WALKER[15]], 3);
const BRICK = ["3333333333333331", "3222222232222221", "3222222232222221", "3222222232222221",
               "3222222232222221", "3222222232222221", "3222222232222221", "1111111111111111",
               "3222322222223222", "3222322222223222", "3222322222223222", "3222322222223222",
               "3222322222223222", "3222322222223222", "3222322222223222", "1111111111111111"];
s.setCell("BRICK", BRICK, 1); // every kind of brick shows this picture now

// ---- a backdrop: the cave's is a 4 x 4 cell pattern that repeats
const cave = s.m.backdrops[1];
const wall = canvas(16 * cave.w, 16 * cave.h);
for (let y = 0; y < wall.length; y++)
  for (let x = 0; x < wall[0].length; x++) {
    if ((x + y) % 16 === 0 || (x - y + 256) % 16 === 0) wall[y][x] = 1; // a lattice
    if ((x % 16 === 7 || x % 16 === 8) && (y % 16 === 7 || y % 16 === 8)) wall[y][x] = 2; // with a rivet in each diamond
  }
s.setBackdrop("CAVE", wall);
s.setThemePalette("CAVE", 0, [0x0f, 0x08, 0x18, 0x28]);

// ---- two tunes.  A note is [name, ticks]; here a beat is 4 ticks.
const voice = (text: string, more: Omit<Voice, "notes"> = {}): Voice => ({ // "C4:4 r:2 E4:2" -> notes
  notes: text.trim().split(/\s+/).map((w) => [w.split(":")[0], Number(w.split(":")[1])]), ...more,
});
const lead = voice("E4:2 G4:2 A4:4 G4:2 E4:2 D4:4  E4:2 G4:2 A4:2 C5:2 B4:4 r:4 " +
                   "A4:2 G4:2 E4:4 D4:2 E4:2 G4:4  E4:2 D4:2 C4:4 D4:4 r:4",
                   { duty: 1, envelope: [[13, 2], [10, 4], [7, 8], [5, 1]], release: 8 });
const chords = voice("C4:8 G3:8 A3:8 E3:8 F3:8 C4:8 G3:8 G3:8", { duty: 2, envelope: [[6, 1]], volume: 9, gate: 20 });
const bass = voice("C3:4 C3:4 G2:4 G2:4 A2:4 A2:4 E2:4 E2:4 F2:4 F2:4 C3:4 C3:4 G2:4 G2:4 G2:4 B2:4", { gate: 10 });
const kit: Kit = {
  drums: { k: [0x0d, [[13, 1], [8, 1], [4, 1], [0, 1]]], h: [0x01, [[5, 1], [2, 1], [0, 1]]] },
  notes: [..."khhhkhhh".repeat(8)].map((d): [string, number] => [d, 2]),
};
const march: Song = { bpm: 132, ticks_per_beat: 4, loop: true, pulse1: lead, pulse2: chords, triangle: bass, noise: kit };
s.setSong("TITLE", march);
s.setSong("LAND", { ...march, bpm: 150 });
s.setSong("FLAG", { // played once, at the goal
  bpm: 150, loop: false,
  pulse1: voice("C4:2 E4:2 G4:2 C5:6", { duty: 1, envelope: [[13, 3], [9, 6], [6, 1]] }),
  triangle: voice("C3:6 C3:6"),
});

// ---- a sound effect: one entry per frame (1/60 s)
const count = (n: number) => Array.from({ length: n }, (_, i) => i);
s.setSfx("JUMP", { pulse: count(10).map((i) => [300 + 45 * i, 12 - i, 1]) }); // [Hz, volume, duty]
s.setSfx("COIN", {
  pulse: [...count(4).map((): [number, number, number] => [988, 12, 2]), ...count(12).map((i): [number, number, number] => [1319, 12 - i, 2])],
  noise: [[2, 6], [2, 3]], // [period, volume]
});

// ---- last of all: coins get the backdrop's commonest colour behind them, where there is a palette entry to spare
s.seeThrough();

writeFileSync(outPath, s.rom);
console.log("wrote", outPath);
