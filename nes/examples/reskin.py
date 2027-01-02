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
