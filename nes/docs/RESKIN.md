# Re-skinning the cartridge

How to make a cartridge with different pictures, colours, tunes and sound effects, from a program, in Python or
TypeScript. The game, its levels and its editor stay as they are; only what is seen and heard changes.

There are two ways:

1. **Patch the built ROM** (most of this page). The build writes `build/skin.json` beside `build/game.nes`: a map
   of where every picture, colour, tune and sound effect is in the file. `tools/skin.py` and `tools/skin.ts`
   read it and write new ones in. No assembler is needed, and the TypeScript one runs in a browser, so a web
   page can re-skin the cartridge it is about to start.
2. **Rebuild from your own art and music folders** (the last section), when you want the build's own fitting
   of colours and tiles done for you.

What you put in is yours to choose: use pictures and music you made or have the right to use.

## Quick start

```sh
make                                   # build/game.nes and build/skin.json
python3 examples/reskin.py             # -> build/reskin_py.nes
node examples/reskin.ts                # -> build/reskin_ts.nes   (Node 23.6 or later; or: npx tsx examples/reskin.ts)
```

Both examples make the same ROM, byte for byte. Open it in any NES emulator, or copy it over `web/game.nes` to
play it on the web page.

The shape of a re-skin, in each language:

```python
import json
from skin import Skin                                  # tools/skin.py

s = Skin(open("build/game.nes", "rb").read(), json.load(open("build/skin.json")))
s.set_sprite_palette(0, [0x17, 0x27, 0x30])            # colours
s.set_hero("STAND", big_picture, small_picture)        # pictures
s.set_song("TITLE", my_tune)                           # sound
open("mine.nes", "wb").write(s.rom)
```

```ts
import { readFileSync, writeFileSync } from "node:fs";
import { Skin, type Manifest } from "../tools/skin.ts";

const s = new Skin(readFileSync("build/game.nes"), JSON.parse(readFileSync("build/skin.json", "utf8")) as Manifest);
s.setSpritePalette(0, [0x17, 0x27, 0x30]);             // colours
s.setHero("STAND", bigPicture, smallPicture);          // pictures
s.setSong("TITLE", myTune);                            // sound
writeFileSync("mine.nes", s.rom);
```

Three rules:

- **Start from the ROM the build made, every time.** Room for new tunes and effects is counted from
  `skin.json`; patching an already patched ROM would write over what the first run added.
- **`skin.json` belongs to one build.** After `make` changes the ROM, use the new `skin.json` with it. The
  tools refuse a ROM of the wrong size; `rom.sha1` in the file is there if you want to check exactly.
- A method raises an error (`ValueError` / `Error`) when a picture has the wrong size or something does not
  fit, and the message says what.

## Pictures

A picture is a list of rows, each a list of colour numbers **0 to 3**. A row may be written as a string:
`"..1221.."` is the same as `[0, 0, 1, 2, 2, 1, 0, 0]`. Colour 0 is see-through in a sprite, and the backdrop's
dark tone in a cell. Which real colours 1, 2 and 3 are depends on the palette the picture is drawn with.

| What | Python | TypeScript | Size |
|---|---|---|---|
| The hero | `set_hero(frame, big, small)` | `setHero(frame, big, small)` | big 16 x 32, small 16 x 16 |
| A creature or item | `set_sprite(name, pic, palette)` | `setSprite(name, pic, palette)` | as `sprite_size(name)` / `spriteSize(name)` says |
| A small sprite | `set_small(name, pic, palette)` | `setSmall(name, pic, palette)` | 8 x 8 |
| A level cell | `set_cell(name, pic, palette)` | `setCell(name, pic, palette)` | 16 x 16 |
| A letter | `set_glyph(ch, pic)` | `setGlyph(ch, pic)` | 8 x 8, drawn with colour 3 |
| A backdrop | `set_backdrop(theme, pic)` | `setBackdrop(theme, pic)` | the theme's own (below) |

**The hero** has room for 24 poses. Both players use the same pictures in different colours. The big hero is the
one with a mushroom; give either picture alone to change only that one.

| Poses | Shown | If you leave it out |
|---|---|---|
| `STAND` | Standing. Always give this one | |
| `IDLE` | For a moment every two seconds while he stands: a blink, a breath | `STAND` |
| `WALK1` to `WALK4` | A step every 6 pixels he moves | the steps you give go round |
| `RUN1` to `RUN4` | The same, near full speed | the walk |
| `JUMP`, `FALL` | In the air, going up and coming down | `WALK1`; `JUMP` |
| `SKID` | Turning round while he still slides the old way | `WALK1` |
| `DUCK` | Ducking | `STAND` |
| `THROW` | For a moment after he throws a fire ball | `STAND` |
| `CLIMB1`, `CLIMB2` | On a vine, in turns as he moves | `STAND`; `CLIMB1` |
| `SWIM1` to `SWIM4` | Under water | `JUMP`; the strokes you give go round |
| `GROW` | In turns with his other pose while a mushroom makes him big | `STAND` |
| `HURT` | Losing a life | `STAND` |
| `WIN` | At the goal | `STAND` |

Once you have given `STAND` in a size, the poses you do not give in that size borrow from yours as above, so the
old hero never shows through. Steps count from 1 without gaps: `WALK1 WALK2 WALK3` is a walk of three.

**Creatures and items** (`sprites.frames` in `skin.json`). A walk is two frames. The picture stands on the
bottom line of its box.

| Size | Frames |
|---|---|
| 16 x 16 | `GOOMBA1 GOOMBA2 GOOMBA_FLAT SHELL SPINY1 SPINY2 BUZZY1 BUZZY2 CHEEP1 CHEEP2 BLOOPER1 BLOOPER2 BULLET PODOBOO BOO MUSH FLOWER STAR ONEUP POISON VINEHEAD FLAG` |
| 16 x 32 | `KOOPA1 KOOPA2 KOOPAR1 KOOPAR2 PKOOPA1 PKOOPA2 PIRANHA1 PIRANHA2 BRO1 BRO2 LAKITU` |
| 32 x 16 | `WING1 WING2` |
| 32 x 32 | `THWOMP` |
| 32 x 48 | `BOSS1` |

The names are the PC editor's object names; in the console's editor `GOOMBA` is the brush `WALKER`, `KOOPA` is
`TURTLE`, `KOOPAR` the red one, `BUZZY` is `CRAB`, `WING` the `HOPPER`, `BRO` the `THROWER`, `THWOMP` the
`CRUSHER`, `BOO` the `GHOST`. `GOOMBA_FLAT` is
the walker once stomped (the game squashes `GOOMBA1` for a moment before it). `FLAG` hangs from the goal pole and slides
down it: its right edge is on the pole. A frame keeps the size it has: a 16 x 16 creature cannot become 32 wide this way.
`palette` is the sprite palette the frame is drawn with (0 to 3, see Colours); leave it out to keep it.

**Small sprites**: `BALL` (the fire ball and the fire bars), `SPARK`, `HAMMER`, `PLAT` (a piece of a lift),
`BRICKBIT`, `COINSM` (the coin out of a block), `CURSOR` (a corner of the editor's cursor). `MASK` is not seen: it is
a solid square that hides the part of a player who is already inside a pipe. Keep all its pixels one colour, and give
it a palette where that colour is black.

**Cells** (`cells.names`) are the 16 x 16 blocks levels are made of: `GROUND_TOP`, `GROUND`, `BRICK`, `Q_COIN`,
`PIPE_TL` and so on, and the terrain cells `T<column>_<row>` named after their slot in the PC tileset. Cells
that show the same picture now change together: setting `BRICK` changes every brick, whatever is inside it,
and setting `Q_COIN` every question block. `palette` is the background palette, 1 to 3 (0 is the backdrop's
tones). A cell that only stands for a creature (`GOOMBA`, `START`) has no picture to set.

**Letters** (`font.chars`): the digits, the capitals and `- . ! * : ? / >`. The small lines on the title and in
the editor are ready-made pictures, not letters: `font.labels` lists each line's tiles in the same page.

**Backdrops** are the picture behind a level, one per theme, in three tones and the ground colour. Give the
whole picture, `16 * w` by `16 * h` pixels. It may hold at most 96 different 8 x 8 tiles and 256 different
16 x 16 pieces, so flat areas and repeated patterns are what fit; the error says how many yours has.

| Themes | Cells (w x h) |
|---|---|
| CLASSIC, CASTLE, UNDERWATER, DESERT, GHOST, CLOUDS, PIPES, DUNGEON, FORT | 32 x 27 |
| VOLCANO | 32 x 26 |
| CASTLE GARDEN, MOUNTAIN, HILLS | 32 x 25 |
| STARRY NIGHT, SNOW, SKY HILLS, SNOW HILLS, WATERFALL | 32 x 24 |
| FOREST | 32 x 23 |
| CAVE ENTRANCE | 32 x 20 |
| STORM | 32 x 14 |
| HOUSE | 16 x 18 |
| AIRSHIP | 16 x 14 |
| MINIGAME | 16 x 9 |
| ICE | 8 x 8 |
| CAVE, BLUE CAVE, DESERT BRICKS, BONUS | 4 x 4 |
| METAL | 2 x 2 |

A small backdrop repeats over the whole level; a large one stands on the bottom of the level.

**How many fit.** Creatures share 184 tiles of 8 x 8, cells 160. Setting a picture first gives back the tiles
only the old picture used, and a tile that is already there is used again, so replacing pictures one for one
always fits, and plain or symmetrical pictures leave room over. The hero has tiles of his own.

### From image files

`quantize` turns pixels into a picture: each pixel becomes the nearest of the three console colours you name,
see-through pixels become 0.

```python
from PIL import Image

im = Image.open("my_walker.png").convert("RGBA")                 # 16 x 16
rgba = [[im.getpixel((x, y)) for x in range(im.width)] for y in range(im.height)]
colours = [0x16, 0x28, 0x0F]                                     # red, gold, black: sprite palette 3
s.set_sprite_palette(3, colours)
s.set_sprite("GOOMBA1", s.quantize(rgba, colours), palette=3)
```

In a browser, a canvas gives the pixels:

```ts
async function picture(s: Skin, url: string, colours: number[]): Promise<number[][]> {
  const img = await createImageBitmap(await (await fetch(url)).blob());
  const ctx = new OffscreenCanvas(img.width, img.height).getContext("2d")!;
  ctx.drawImage(img, 0, 0);
  return s.quantize(ctx.getImageData(0, 0, img.width, img.height).data, img.width, img.height, colours);
}
const rom = new Uint8Array(await (await fetch("game.nes")).arrayBuffer());
const s = new Skin(rom, await (await fetch("skin.json")).json());
s.setSprite("GOOMBA1", await picture(s, "my_walker.png", [0x16, 0x28, 0x0f]), 3);
// s.rom is the cartridge to hand to the emulator
```

For a cell, pass a fourth argument (`zero=` in Python): the console colour that should become colour 0, usually
black (`0x0F`).

## What shows behind a coin

The console has one layer behind the sprites, so the see-through part of a coin (colour 0) cannot show the backdrop: it
shows the ground colour of the whole screen. In a sky that is right; on a grey castle wall it is a black box. Call
`see_through()` (`seeThrough()` in TypeScript) once, after everything else. For each theme it finds the colour the
backdrop has most of. If that is not the ground colour, and the coin's palette in that theme has an entry to spare (one
of its three colours is the ground colour again), the entry becomes that colour and the coin gets it behind it, and so do
the other cells of that palette one sees through (poles, springs, flags), as far as the tiles go. So: if the walls of a
theme are not the ground colour, give the coin's palette there the ground colour as one of its three.
It returns the themes it changed, with the colour.

`COIN_DARK` is the coin in a room filled with `WINDOW` (the dark wall); it keeps the ground colour behind it. It follows
`COIN` by itself.

## Colours

A colour is a console colour number, `$00` to `$3F`: the high digit is the brightness (0 dark to 3 pale), the
low digit the hue (`0` grey, `1`-`C` blue through violet, red, orange, yellow, green to teal). `$0F` is black,
`$30` white. `nes_rgb` in `skin.json` has the red, green and blue of each, for showing them or matching to them.

| Call (Python; TypeScript is the same in camelCase) | What |
|---|---|
| `set_sprite_palette(n, [c1, c2, c3])` | Sprite palette `n`: 0 the hero, 1 player 2, 2 and 3 the creatures and items |
| `set_hero_colours(player, [c1, c2], fire=True)` | A player's first two colours while he has the fire power (`player` 0 or 1) |
| `set_theme_palette(theme, n, [c1, c2, c3])` | Background palette `n` (1 to 3) of one theme: the cells' colours |
| `set_theme_palette(theme, 0, [c0, c1, c2, c3])` | The backdrop's: the ground colour of the whole screen, then its three tones |

`theme` is a number (0 to 29) or a name from the table above. Every theme has its own copy of the three cell
palettes, so a colour can change in one theme and stay in the others; loop over the themes to change it
everywhere. As built, palette 1 is greys and white, 2 brown, green and white, 3 blue (red in the fire themes),
gold and white; sprite palette 2 is black, brown, white and 3 red, gold, black.

## Tunes

`set_song(name, song)` / `setSong(name, song)` puts a new tune in place of one of the 47 (`songs.names`). The
ones the game plays by itself are `TITLE`, `DEAD` (a life lost), `FLAG` (the goal) and `GAMEOVER`; a level
plays the one its section asks for by name (`LAND`, `CAVE`, `CASTLE`, `SWIM`, `GHOST`, `ATHLETIC`, ...).

A song has a speed and up to four voices, which are the console's sound channels:

```python
song = dict(
    bpm=132, ticks_per_beat=4, loop=True,
    pulse1=dict(notes=[("E4", 2), ("G4", 2), ("A4", 4), ("r", 4)],        # the tune
                duty=1, envelope=[(13, 2), (10, 4), (7, 8), (5, 1)], release=8),
    pulse2=dict(notes=[("C4", 8), ("G3", 4)], duty=2, envelope=[(6, 1)], volume=9, gate=20),
    triangle=dict(notes=[("C3", 4), ("C3", 4), ("G2", 4)], gate=10),      # the bass
    noise=dict(drums=dict(k=(0x0D, [(13, 1), (8, 1), (4, 1), (0, 1)]),    # the drums
                          h=(0x01, [(5, 1), (2, 1), (0, 1)])),
               notes=[("k", 2), ("h", 2), ("h", 2), ("h", 2)]))
```

- A **note** is a name and a length in ticks: `"C4"`, `"F#3"`, from `A1` to `G#7`, or `"r"` for a rest.
  There are no flats: write `A#` for B flat. With `ticks_per_beat=4` a tick is a sixteenth note. At most one
  tick a frame: `bpm * ticks_per_beat` may not be more than 3600.
- `loop=True` goes round for ever; `False` plays once and stops (a jingle).
- For the two **pulse** voices: `duty` is the tone, 0 thin, 1, 2 hollow (a square wave), 3 like 1. `envelope`
  is the loudness of a note as it sounds, a list of (volume 0 to 15, frames 1 to 16); the last entry is held.
  `release` is how fast a note dies away when it ends, 0 at once to 14 slowly. `volume` (1 to 15) scales the
  whole voice. `gate` is how many frames a note sounds before it is let go; 0 means all of its length.
- The **triangle** has one loudness and one tone, and sounds an octave below what is written. `gate` makes its
  notes short.
- The **noise** voice plays drums. Each drum is a noise register value (the low four bits are the pitch, 0
  high to 15 low; add `0x80` for a metallic tone) and an envelope; its notes name the drums.

New tunes go into the song banks' free room, about 70 KB; a tune like the example is under 300 bytes. The
voices of a looping song should all be the same number of ticks long, or they drift apart.

## Sound effects

`set_sfx(name, pulse=, triangle=, noise=)` in Python, `setSfx(name, { pulse, triangle, noise })` in TypeScript,
replaces one of the 40 (`sfx.names`). An effect is a list with **one entry per frame** (a sixtieth of a
second) for each voice it uses:

| Voice | Entry |
|---|---|
| `pulse` | (frequency in Hz, volume 0 to 15, duty 0 to 2) |
| `triangle` | frequency in Hz, or `None` / `null` for silence |
| `noise` | (pitch 0 high to 15 low, volume 0 to 15) |

```python
s.set_sfx("JUMP", pulse=[(300 + 45 * i, 12 - i, 1) for i in range(10)])      # a rising chirp, a sixth of a second
```

The ones the game uses now: `JUMP BIGJUMP COIN BUMP BREAK STOMP KICK POWERUP APPEAR HURT FIREBALL ONEUP PIPE
PAUSE CURSOR PLACE ERASE SPRING DOOR SWIM CHECKPOINT THWOMP BOSSFALL`. While an effect sounds, the tune's
second voice, bass or drums (whichever the effect uses) give way to it. There are about 3 KB for new effects;
a frame costs one to four bytes.

## The whole example

`examples/reskin.py`:

```python
#!/usr/bin/env python3
"""An example re-skin: a clockwork robot, new colours, a new brick, a new cave wall, two tunes and a jump sound.
    python3 examples/reskin.py [build/game.nes [build/skin.json [out.nes]]]
"""
import json, os, sys
NES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(NES, "tools"))
from skin import Skin

rom_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(NES, "build", "game.nes")
map_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(NES, "build", "skin.json")
out_path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(NES, "build", "reskin_py.nes")
s = Skin(open(rom_path, "rb").read(), json.load(open(map_path)))

# ---- colours: console colour numbers ($00-$3F)
s.set_sprite_palette(0, [0x17, 0x27, 0x30])           # player 1: brown, orange, white
s.set_sprite_palette(1, [0x1C, 0x2C, 0x30])           # player 2: teal
s.set_hero_colours(0, [0x16, 0x26], fire=True)        # with the fire power: red
s.set_hero_colours(1, [0x14, 0x24], fire=True)
for theme in range(len(s.m["backdrops"])):
    s.set_theme_palette(theme, 1, [0x08, 0x18, 0x38])  # the grey blocks become brass

# ---- the hero: drawn with rectangles, one picture per frame
def canvas(w, h): return [[0] * w for _ in range(h)]
def rect(p, x, y, w, h, c):
    for yy in range(y, y + h):
        for xx in range(x, x + w): p[yy][xx] = c
def robot(legs, arms_up=False, low=0):
    p = canvas(16, 32); t = 4 + low                  # t: the top of the head
    rect(p, 7, t - 3, 2, 3, 1); rect(p, 6, t - 4, 4, 1, 2)            # aerial
    rect(p, 3, t, 10, 9, 1); rect(p, 4, t + 1, 8, 7, 2)               # head
    rect(p, 5, t + 3, 2, 2, 3); rect(p, 9, t + 3, 2, 2, 3)            # eyes
    rect(p, 6, t + 6, 4, 1, 1)                                        # mouth
    rect(p, 4, t + 10, 8, 10 - low, 1); rect(p, 6, t + 12, 4, 3, 3)   # body and its window
    ay = t + 5 if arms_up else t + 11
    rect(p, 1, ay, 2, 6, 2); rect(p, 13, ay, 2, 6, 2)                 # arms
    for x, dy in ((4, legs[0]), (9, legs[1])):                        # legs and feet
        rect(p, x, 24, 3, 6 - dy, 2); rect(p, x - 1, 30 - dy, 5, 2, 1)
    return p
def small(big):                                      # the small hero: the head, and every third line below it
    return big[1:13] + [big[y] for y in (20, 24, 28, 31)]
frames = dict(STAND=robot((0, 0)), WALK1=robot((2, 0)), WALK2=robot((0, 2)), JUMP=robot((3, 0), arms_up=True),
              HURT=robot((3, 3), arms_up=True), DUCK=robot((0, 0), low=6))
for name, big in frames.items(): s.set_hero(name, big, small(big))

# ---- a creature (16x16) and a block, as text: . is see-through, 1 2 3 the palette's colours
WALKER = ["................", "....11111111....", "...1222222221...", "..122222222221..",
          "..123322223321..", "..123322223321..", "..122222222221..", "..122111111221..",
          "..122222222221..", "...1222222221...", "....11111111....", ".....11..11.....",
          ".....11..11.....", "....111..111....", "...1111..1111...", "................"]
s.set_sprite("GOOMBA1", WALKER, palette=3)
s.set_sprite("GOOMBA2", WALKER[:11] + [WALKER[11], WALKER[13], WALKER[14], WALKER[15], WALKER[15]], palette=3)
BRICK = ["3333333333333331", "3222222232222221", "3222222232222221", "3222222232222221",
         "3222222232222221", "3222222232222221", "3222222232222221", "1111111111111111",
         "3222322222223222", "3222322222223222", "3222322222223222", "3222322222223222",
         "3222322222223222", "3222322222223222", "3222322222223222", "1111111111111111"]
s.set_cell("BRICK", BRICK, palette=1)                 # every kind of brick shows this picture now

# ---- a backdrop: the cave's is a 4 x 4 cell pattern that repeats
cave = s.m["backdrops"][1]
wall = canvas(16 * cave["w"], 16 * cave["h"])
for y in range(len(wall)):
    for x in range(len(wall[0])):
        if (x + y) % 16 == 0 or (x - y) % 16 == 0: wall[y][x] = 1          # a lattice
        if x % 16 in (7, 8) and y % 16 in (7, 8): wall[y][x] = 2           # with a rivet in each diamond
s.set_backdrop("CAVE", wall)
s.set_theme_palette("CAVE", 0, [0x0F, 0x08, 0x18, 0x28])

# ---- two tunes.  A note is (name, ticks); here a beat is 4 ticks.
def voice(text, **kw):                                # "C4:4 r:2 E4:2" -> notes
    return dict(notes=[(n, int(t)) for n, t in (w.split(":") for w in text.split())], **kw)
lead = voice("E4:2 G4:2 A4:4 G4:2 E4:2 D4:4  E4:2 G4:2 A4:2 C5:2 B4:4 r:4 "
             "A4:2 G4:2 E4:4 D4:2 E4:2 G4:4  E4:2 D4:2 C4:4 D4:4 r:4",
             duty=1, envelope=[(13, 2), (10, 4), (7, 8), (5, 1)], release=8)
chords = voice("C4:8 G3:8 A3:8 E3:8 F3:8 C4:8 G3:8 G3:8", duty=2, envelope=[(6, 1)], volume=9, gate=20)
bass = voice("C3:4 C3:4 G2:4 G2:4 A2:4 A2:4 E2:4 E2:4 F2:4 F2:4 C3:4 C3:4 G2:4 G2:4 G2:4 B2:4", gate=10)
kit = dict(drums=dict(k=(0x0D, [(13, 1), (8, 1), (4, 1), (0, 1)]), h=(0x01, [(5, 1), (2, 1), (0, 1)])),
           notes=[(d, 2) for d in "khhhkhhh" * 8])
march = dict(bpm=132, ticks_per_beat=4, loop=True, pulse1=lead, pulse2=chords, triangle=bass, noise=kit)
s.set_song("TITLE", march)
s.set_song("LAND", dict(march, bpm=150))
s.set_song("FLAG", dict(bpm=150, loop=False,          # played once, at the goal
                        pulse1=voice("C4:2 E4:2 G4:2 C5:6", duty=1, envelope=[(13, 3), (9, 6), (6, 1)]),
                        triangle=voice("C3:6 C3:6")))

# ---- a sound effect: one entry per frame (1/60 s)
s.set_sfx("JUMP", pulse=[(300 + 45 * i, 12 - i, 1) for i in range(10)])                 # (Hz, volume, duty)
s.set_sfx("COIN", pulse=[(988, 12, 2)] * 4 + [(1319, 12 - i, 2) for i in range(12)],
          noise=[(2, 6), (2, 3)])                                                       # (period, volume)

# ---- last of all: coins get the backdrop's commonest colour behind them, where there is a palette entry to spare
s.see_through()

open(out_path, "wb").write(s.rom)
print("wrote", out_path)
```

`examples/reskin.ts`:

```ts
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
```

`python3 tools/t_skin.py` runs the Python example, starts the re-skinned game in the emulator and checks that
the new tunes sound and the new hero is on the screen. With `TSC=/path/to/tsc` it also compiles and runs the
TypeScript example and checks that both made the same bytes.

## What is where: `skin.json` and the ROM

For writing a tool of your own, in any language. All offsets are from the start of the `.nes` file (so they
include its 16 byte header).

The ROM is mapper 4 with 512 KB of program in 8 KB banks, then 128 KB of pictures (CHR) in 1 KB pages. A CHR
tile is 16 bytes: eight bytes with the low bit of each pixel of the eight rows, then eight with the high bit;
the leftmost pixel is bit 7.

| Key | What |
|---|---|
| `rom.size`, `rom.sha1` | The ROM this map is of |
| `nes_rgb` | The 64 console colours as red, green, blue |
| `font.offset`, `font.chars` | The letters' tiles: letter number *i* of `chars` is the tile at `offset + 16 * i` |
| `cells.names` | Cell name to cell code |
| `cells.tables` | Offsets of six tables with one byte per cell code (`cells.count` of them): `tl tr bl br` the four tiles of the cell's picture, `pal` its palette, `bd` 1 if the cell shows the backdrop and has no picture |
| `cells.offset`, `cells.own_tiles`, `cells.shared_offsets` | Background tile *t* is at `offset + 16 * t` when *t* is below `own_tiles` (128). Tiles 128 to 159 are in every backdrop's page: write them at `shared_offsets[k] + 16 * (t - 128)` for every *k* |
| `sprites.offset` | Sprite tile *t* is at `offset + 16 * t` |
| `sprites.hero` | `frames`: the hero's poses in order. `small[f]`, `big[f]`: where pose *f* begins, once in player 1's pages and once in player 2's (write both): 4 tiles for the small hero (top left, top right, bottom left, bottom right), 8 for the big one (two tiles a row, four rows). `show`: one byte per pose, the number of the pose whose picture it shows, first for the small hero, then for the big one. `steps`: the steps of each of `cycles`, small then big. `borrow`: what a missing pose borrows, in order |
| `sprites.copies` | Sprite tiles `first` to `last` lie in the hero's pages, and each of these pages has its own copy: write tile *t* at `offsets[k] + 16 * (t - first)` for every *k* |
| `sprites.frames`, `sprites.tables` | A frame name gives a block number. Tables with one byte per block (`sprites.count` of them): `tl tr bl br` the block's four tiles, `pal` its palette, `up` the block above it (255: none), `wide` the block to its right (255: none) |
| `sprites.small`, `sprites.small_pal` | The 8 x 8 sprites' tile numbers (the code has these numbers in it: write the tile, do not move it) and the offset of their palettes, in the order of `small` |
| `sprites.creature_tiles` | The tile numbers creature blocks may use. The first is the empty tile |
| `palettes.sprite` | 16 bytes: four sprite palettes of four, the first of each unused |
| `palettes.hero` | 8 bytes: player 1's two colours, his two with fire, then player 2's |
| `palettes.theme` | 16 bytes per theme: the backdrop's palette, then cell palettes 1 to 3 |
| `backdrops[t]` | `w`, `h` in cells. At `offset`: four tables of 256 bytes (the top left, top right, bottom left and bottom right tile of each 16 x 16 piece), then `w * h` bytes, the piece of each cell, row by row. Its own tiles are numbers `first_tile` (160) to 255, at `tiles_offset + 16 * (n - 160)` |
| `songs.names`, `songs.tables` | A tune's number (from 1), and three tables with one byte per tune (index number - 1): its bank, and the low and high byte of its address |
| `songs.free` | Unused room in the song banks: `bank`, `addr` (the address it has when the bank is in, `$A000` to `$BFFF`), `offset`, `size` |
| `sfx.names`, `sfx.table`, `sfx.free` | An effect's number (from 1); the table has six bytes per effect: the addresses of its pulse, triangle and noise streams (0: none); free room in the sound bank |

A **tune** is a 12 byte header (the speed as ticks per frame times 65536, the address of its drum table, the
addresses of the four voices' streams, 0 for a voice it does not use) followed by its data, all in one bank;
every address inside is the address the data has when its bank is switched in. The stream's bytes, the
instrument (11 bytes) and the envelopes are described at the top of `tools/mml2nes.py`, and `set_song` in
`tools/skin.py` is a short assembler for them. An **effect** stream is described at the top of
`tools/sndfx.py`.

## Rebuilding from your own folders

The build takes its pictures and tunes from two folders, and fits them to the console itself (nearest colours,
shared tiles, backdrops reduced to 96 tiles):

```sh
NOIR_ART=/path/to/art MML_DIR=/path/to/music make
```

- `NOIR_ART` (default `~/dev/mario_editor/reskin/art`) holds `gen/spr_<name>_<frame>.png` for sprites and
  blocks, `gen_bg/bg_tiles.png` (the tileset, 16 x 16 slots) and `gen_bg/bg_<theme>.png` (the backdrops). The
  files the build reads are the ones in `art/noir/`, which is its own copy: replacing a file there, or giving a
  folder with the same file names, changes that picture. `tools/art.py` lists which file each picture comes
  from (`ENEMY_FRAMES`, `THEMES`, and `tools/tiles.py` for the cells), and which PC colours go to which console
  colour (`BG_PALS`, `SPR_PALS`).
- `MML_DIR` (default `~/dev/mario_editor/reskin/music`) holds the tunes as `.mml` files; `tools/mml2nes.py`
  lists them (`SONGS`) and says which of a tune's tracks goes to which voice. Without the folder the build uses
  the converted copy in `src/music.inc`.
- `build/preview_*.png` show the result.

To look like something else entirely, write an importer that reads your source of pictures and sound and calls
the functions on this page.
