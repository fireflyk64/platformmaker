# Platform Maker (NES)

A side-scrolling platformer with a level editor built in, for the NES, in 6502 assembly.

- One or two players at the same time. A player who is lost sits out and comes back at the next pipe or door;
  a life is lost only when both are.
- Levels of any size (the largest on the cartridge is 2061 x 357 cells), scrolling in all eight directions.
- A level editor on the console. The level being made is kept in the cartridge's battery RAM, so it is
  there the next time the console is switched on.
- Reads the level files of the PC editor in `~/dev/mario_editor` (`Level/*.json`), for the cells this
  game has: `tools/level.js` converts both ways. The 40 levels in `levels/` are on the cartridge; the two halves of TOWER AND HALL, joined by a pipe, were made in the cartridge's own editor.
- The look is PlatformerEd's (the noir PC game in `~/dev/mario_editor`): its ghost hero, its creatures, blocks
  and items, its tileset and its 30 backdrops, taken pixel for pixel from `reskin/art` and fitted to the
  console's colours (see "The pictures" below). The music is that project's too (`reskin/music/*.mml`).
  Nothing from any commercial game is in the ROM.

## More to read

- [`docs/TUTORIAL.md`](docs/TUTORIAL.md): making a level with the editor in the cartridge, step by step, and sharing it.
- [`docs/RESKIN.md`](docs/RESKIN.md): a cartridge with different pictures, colours, tunes and sound effects, made by a
  program in Python or TypeScript (`tools/skin.py`, `tools/skin.ts`, `examples/`).

## Hardware

Mapper 4 (MMC3) with 512 KB PRG ROM, 128 KB CHR ROM and 8 KB battery RAM: the common TKROM board. No MMC5.
The MMC3's scanline counter splits the picture: a status bar, then the level, whose 14 rows of cells wrap
inside the name table at line 224 rather than 240 (`src/kernel.s`).

## The pictures

`tools/art.py` reads the PC game's art (`NOIR_ART`, default `~/dev/mario_editor/reskin/art`) and keeps a copy of
every file it uses in `art/noir/`, so the ROM builds without that folder. Nothing is redrawn or resized. What the
console imposes:

- **Colours.** A 16x16 cell has three colours and the backdrop's dark tone; a sprite has three. Each picture
  takes the palette that fits it best: greys and white (blocks), brown and green, blue and gold (blue turns red in
  the fire themes), and for sprites the ghost's blues (green for player 2), black-brown-white and black-red-gold.
- **Backdrops.** There is one background layer, so the backdrop is what the empty cells show: it scrolls with the
  level instead of slower than it. It stands on the bottom of the level; small patterns repeat. Each backdrop has
  96 tiles of its own (a 512 x 432 picture has up to 2000 different ones: the nearest-looking tile is shared),
  and its three tones become the nearest three console colours of its hue.
- **Terrain.** The 49 tileset slots the bundled levels use most are cells with their own picture; any other
  slot is shown as the cell of its kind that looks most like it. 160 tiles hold all the cells.
- **Sprites.** Tall and wide creatures are built from 16x16 blocks. The small hero is the big one with lines taken out below the head.
  The hero has room for 24 poses (walk, run, jump, fall, skid, throw, climb, swim and so on), two to a picture page
  that the kernel switches for each player; a skin may leave poses out (`docs/RESKIN.md`).

`build/preview_*.png` show the cells, the sprites and every backdrop as the console will.

## Building

    make            # build/game.nes and build/skin.json   (needs cc65, python3 with Pillow, node)
    make test       # the tests
    make sunny      # build/sunny.nes: the Sunny cartridge: its own look and tunes, and more creatures (skins/; also needs numpy, scipy)
    python3 tools/t_route.py    # plays the main game through with the pad alone, section by section (slow: tens of minutes)
    ROM=$PWD/build/sunny.nes python3 tools/t_route.py    # the same for Sunny's harder levels
    make clean

`TOOLS` is where cc65 lives (default `~/dev/nes-tools`).

## Playing

| | |
|---|---|
| Title | up/down choose, left/right pick the level, A or START go |
| Play | d-pad move, A jump (swim under water), B run / throw fire, down on a pipe or up at a door to go in, START pause, then SELECT leaves the level |
| Player 2 | START on pad 2 joins a game in progress |
| Editor | d-pad moves the cursor; A puts the brush, B rubs out; SELECT next of the seven brushes a level needs most (START while there is none, ground, brick, walker, turtle, pipe, goal pole: `QUICK_PALETTE` in `tools/tiles.py`); SELECT+up/down all the brushes; SELECT+right next backdrop (there are 30), which brings its tune; SELECT+left next tune (one chosen so stays when the backdrop changes); pipes and doors pair up as they are put down: the first waits (a mark shows on it), the next is joined to it both ways, and rubbing one out removes its way in; the LINK brush is only for something else (A on a pipe or door, then A where it should lead instead); START tries the level (pause, then SELECT comes back); SELECT+START back to the title |

## How it is made

| File | What |
|---|---|
| `src/kernel.s` | start-up, the vblank and scanline interrupts, bank switching, the queue of name table writes |
| `src/scroll.s` | the level format, the 32 x 16 window of cells around the camera, drawing rows and columns as they scroll in, the log of changed cells |
| `src/actors.s` | enemies, items, platforms and projectiles |
| `src/player.s`, `src/game.s` | the players, blocks, pipes and doors, the camera, the status bar, the game loop |
| `src/edit.s` | the title menu and the editor (it edits the stored level in place) |
| `src/sound.s` | the sound driver. `tools/mml2nes.py` turns the PC game's MML tunes (all of them) into its data, in PRG banks 50 and up, and `tools/sndfx.py` the PC game's sound effect recipes; `tools/sndtest.sh`, `tools/sndcheck.py`, `tools/sndgame.py` and `tools/sndcompare.py` test it |
| `tools/tiles.py` | the list of cell codes: the one place the assembler, the art tool and the converter all read |
| `tools/art.py` | builds the CHR ROM, the backdrop maps and the cell and theme tables from the PC game's art |
| `art/noir/` | the copies of the PC game's pictures the build uses (`gen/` sprites, `gen_bg/` tileset and backdrops) |
| `tools/level.js`, `tools/mklevels.js` | level conversion, and packing `levels/` into the ROM's level banks |
| `tools/tilemap.json`, `tools/objmap.json` | which of our cells each tile and object of the PC editor becomes (`tools/mapgen/` made them) |
| `skins/` | the Sunny skin, a bright daytime look drawn by program: `cast.py` (Pip the fox and the yellow and purple critters), `world.py` (blocks), `sky.py` (30 backdrops), `tunes.py` (14 tunes), `critters.js` (300 more creatures that patrol the ground, put into the levels as the cartridge is made; `levels/` stays as it is); picture in `docs/img/sunny.png` |
| `tools/mkskin.py`, `tools/skin.py`, `tools/skin.ts`, `examples/` | re-skinning: `build/skin.json` says where every picture, colour, tune and sound effect is in the ROM; the two libraries write new ones in (`docs/RESKIN.md`) |
| `tools/emu.py`, `tools/t_*.py` | tests: the game run headless in Mesen's libretro core |

A level section is a row of columns; a column is `[n] [n tokens] [n]`, a token below `$C0` being a cell and
`$C0+k` repeating the cell before it `k+1` more times. Columns are found by walking from a neighbour, in
either direction, so a level can be read straight out of ROM or battery RAM without unpacking it.
