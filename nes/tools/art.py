#!/usr/bin/env python3
"""Builds the graphics and the cell tables from the PlatformerEd art (the owner's noir re-skin).

  build/chr.bin        128 KB of CHR ROM, in 1 KB pages:
                         0-1 font and status bar, 2-3 the level's cells, 4 hero small, 5 hero big,
                         6-7 creatures and items, 8-9 the editor's brush pictures,
                         16+2t,17+2t the backdrop of theme t
  build/backdrops.bin  the backdrop maps, 8 KB PRG banks (see BACKDROP below)
  build/tiles.inc      cell classes, block contents, the four 8x8 tiles and palette of every cell; theme tables
  build/sprites.inc    sprite frame numbers
  build/tiles.json     cell names and classes, theme names, for the level converter (tools/level.js)
  build/skin_art.json  the layout of the pictures, for tools/mkskin.py (docs/RESKIN.md)
  build/tilemap.json   PC tileset slot -> cell name (tools/tilemap.json plus the terrain cells made here)
  build/objmap.json    PC object -> cell (tools/objmap.json plus the objects that have their own cell here)
  build/preview_*.png  what was made, in the console's colours, for looking at

The pictures are read from the PC game's art folder (NOIR_ART, default ~/dev/mario_editor/reskin/art) and every
file used is copied to art/noir/, which is what is read when that folder is not there.  Pixels are kept as they
are; only colours are fitted to the console's palettes (three colours and the backdrop colour per 16x16 cell,
three per sprite).  Where the console has fewer tiles than the art needs, near-identical 8x8 tiles are shared.
"""
import glob, hashlib, json, os, pickle, re, shutil, sys
from collections import Counter
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tiles as T
NES = os.path.join(HERE, "..")
OUT = os.path.join(NES, "build")
os.makedirs(OUT, exist_ok=True)
SRC = os.environ.get("NOIR_ART", os.path.expanduser("~/dev/mario_editor/reskin/art"))
KEEP = os.path.join(NES, "art", "noir")
LEVELS = os.environ.get("LEVELS_DIR", os.path.join(NES, "levels"))

def src(rel):
    """a picture of the PC game, RGBA; kept in art/noir/ so the build does not need the PC game's folder"""
    a, b = os.path.join(SRC, rel), os.path.join(KEEP, rel)
    if os.path.exists(a):
        os.makedirs(os.path.dirname(b), exist_ok=True)
        if not os.path.exists(b) or open(a, "rb").read() != open(b, "rb").read(): shutil.copyfile(a, b)
    if not os.path.exists(b): raise SystemExit("art.py: no picture " + rel)
    return Image.open(b).convert("RGBA")
def have(rel): return os.path.exists(os.path.join(SRC, rel)) or os.path.exists(os.path.join(KEEP, rel))
def spr(name, frame=0): return src("gen/spr_%s_%d.png" % (name, frame))

# ---------------------------------------------------------------- the console's colours
NESPAL = [
 (84,84,84),(0,30,116),(8,16,144),(48,0,136),(68,0,100),(92,0,48),(84,4,0),(60,24,0),(32,42,0),(8,58,0),(0,64,0),(0,60,0),(0,50,60),(0,0,0),(0,0,0),(0,0,0),
 (152,150,152),(8,76,196),(48,50,236),(92,30,228),(136,20,176),(160,20,100),(152,34,32),(120,60,0),(84,90,0),(40,114,0),(8,124,0),(0,118,40),(0,102,120),(0,0,0),(0,0,0),(0,0,0),
 (236,238,236),(76,154,236),(120,124,236),(176,98,236),(228,84,236),(236,88,180),(236,106,100),(212,136,32),(160,170,0),(116,196,0),(76,208,32),(56,204,108),(56,180,204),(60,60,60),(0,0,0),(0,0,0),
 (236,238,236),(168,204,236),(188,188,236),(212,178,236),(236,174,236),(236,174,212),(236,180,176),(228,196,144),(204,210,120),(180,222,120),(168,226,144),(152,226,180),(160,214,228),(160,162,160),(0,0,0),(0,0,0)]
BLACK = 0x0F
def d2(a, b): return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2

# A palette: three slots, each (console colour, [the PC colours that go to it]).  Colour 0 of a background cell is
# the backdrop's darkest tone (black in nearly every theme); colour 0 of a sprite is see-through.
WHITE = (0x30, [(255, 255, 255), (242, 239, 242), (214, 218, 230)])
BG_PALS = {
    1: [(0x00, [(84, 88, 104), (74, 81, 102), (60, 60, 60)]), (0x10, [(150, 156, 176), (145, 151, 174), (138, 147, 171), (201, 196, 207)]), WHITE],
    2: [(0x07, [(104, 66, 44), (174, 119, 87), (140, 36, 56)]), (0x1B, [(44, 112, 66)]), WHITE],
    3: [(0x11, [(48, 84, 168), (93, 145, 255), (85, 45, 128), (140, 36, 56), (227, 76, 105), (138, 28, 51)]), (0x28, [(242, 201, 76), (176, 136, 40)]), WHITE],
}
ACCENT_FIRE = 0x16          # slot 1 of palette 3 in the fire themes (it is blue elsewhere)
SPR_PALS = {
    0: [(0x11, [(86, 108, 160), (12, 14, 30), (47, 67, 143), (26, 35, 80), (85, 45, 128), (43, 21, 70)]), (0x31, [(176, 200, 232), (138, 85, 189)]), WHITE],
    2: [(BLACK, [(0, 0, 0), (14, 14, 22), (46, 28, 24), (38, 42, 54)]), (0x17, [(141, 98, 71), (90, 58, 44), (74, 81, 102), (138, 147, 171)]),
        (0x30, [(255, 255, 255), (242, 239, 242), (236, 196, 171), (201, 196, 207), (201, 143, 126)])],
    3: [(0x16, [(138, 28, 51), (124, 28, 52), (178, 58, 85), (140, 36, 56)]), (0x28, [(242, 201, 76), (176, 136, 40), (255, 255, 255)]), (BLACK, [(0, 0, 0), (14, 14, 22)])],
}
P2_HERO = [0x1B, 0x3B, 0x30]    # player 2: the same ghost, green

def fit(im, pals, zero=None):
    """im RGBA -> (palette number, rows of colour numbers 0..3, error).  zero: PC colours that become colour 0."""
    w, h = im.size; px = im.load(); best = None
    for pn, slots in pals.items():
        err = 0; rows = []
        for y in range(h):
            row = []
            for x in range(w):
                r, g, b, a = px[x, y]
                if a < 128: row.append(0); continue
                cands = [(min(d2((r, g, b), c) for c in refs), i + 1) for i, (_, refs) in enumerate(slots)]
                if zero: cands.append((min(d2((r, g, b), c) for c in zero), 0))
                e, i = min(cands); err += e; row.append(i)
            rows.append(row)
        if best is None or err < best[2]: best = (pn, rows, err)
    return best
BG_ZERO = [(0, 0, 0), (14, 14, 22), (24, 24, 40)]
def pad16(rows, w=16, h=16):
    """centre across, stand on the bottom"""
    out = [[0] * w for _ in range(h)]; hh = len(rows); ww = len(rows[0]); x0 = (w - ww) // 2
    for y in range(min(h, hh)):
        for x in range(min(w, ww)): out[h - 1 - y][x0 + x] = rows[hh - 1 - y][x] if 0 <= x0 + x < w else 0
    return out

# ---------------------------------------------------------------- font
FONT = {
 '0': (0x3E,0x51,0x49,0x45,0x3E), '1': (0x00,0x42,0x7F,0x40,0x00), '2': (0x42,0x61,0x51,0x49,0x46), '3': (0x21,0x41,0x45,0x4B,0x31),
 '4': (0x18,0x14,0x12,0x7F,0x10), '5': (0x27,0x45,0x45,0x45,0x39), '6': (0x3C,0x4A,0x49,0x49,0x30), '7': (0x01,0x71,0x09,0x05,0x03),
 '8': (0x36,0x49,0x49,0x49,0x36), '9': (0x06,0x49,0x49,0x29,0x1E), 'A': (0x7E,0x11,0x11,0x11,0x7E), 'B': (0x7F,0x49,0x49,0x49,0x36),
 'C': (0x3E,0x41,0x41,0x41,0x22), 'D': (0x7F,0x41,0x41,0x22,0x1C), 'E': (0x7F,0x49,0x49,0x49,0x41), 'F': (0x7F,0x09,0x09,0x09,0x01),
 'G': (0x3E,0x41,0x49,0x49,0x7A), 'H': (0x7F,0x08,0x08,0x08,0x7F), 'I': (0x00,0x41,0x7F,0x41,0x00), 'J': (0x20,0x40,0x41,0x3F,0x01),
 'K': (0x7F,0x08,0x14,0x22,0x41), 'L': (0x7F,0x40,0x40,0x40,0x40), 'M': (0x7F,0x02,0x0C,0x02,0x7F), 'N': (0x7F,0x04,0x08,0x10,0x7F),
 'O': (0x3E,0x41,0x41,0x41,0x3E), 'P': (0x7F,0x09,0x09,0x09,0x06), 'Q': (0x3E,0x41,0x51,0x21,0x5E), 'R': (0x7F,0x09,0x19,0x29,0x46),
 'S': (0x46,0x49,0x49,0x49,0x31), 'T': (0x01,0x01,0x7F,0x01,0x01), 'U': (0x3F,0x40,0x40,0x40,0x3F), 'V': (0x1F,0x20,0x40,0x20,0x1F),
 'W': (0x3F,0x40,0x38,0x40,0x3F), 'X': (0x63,0x14,0x08,0x14,0x63), 'Y': (0x07,0x08,0x70,0x08,0x07), 'Z': (0x61,0x51,0x49,0x45,0x43),
 '-': (0x08,0x08,0x08,0x08,0x08), '.': (0x00,0x60,0x60,0x00,0x00), '!': (0x00,0x00,0x5F,0x00,0x00), '*': (0x44,0x28,0x10,0x28,0x44),
 ':': (0x00,0x36,0x36,0x00,0x00), '?': (0x02,0x01,0x51,0x09,0x06), '/': (0x20,0x10,0x08,0x04,0x02), '>': (0x41,0x22,0x14,0x08,0x00),
}
FONT_ORDER = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-.!*:?/>"      # tile number = position; '*' is the "times" cross

def glyph(ch):
    g = [[0] * 8 for _ in range(8)]
    if ch == ' ': return g
    for x, col in enumerate(FONT[ch]):
        for y in range(7):
            if col >> y & 1: g[y + 1][x + 1] = 3        # one line down: the first line of the status bar does not show
    return g


# ---------------------------------------------------------------- CHR packing
def chr_bytes(t):
    """8 rows of 8 colour numbers -> 16 bytes"""
    p0 = [sum((t[y][x] & 1) << (7 - x) for x in range(8)) for y in range(8)]
    p1 = [sum((t[y][x] >> 1 & 1) << (7 - x) for x in range(8)) for y in range(8)]
    return bytes(p0 + p1)
def quarters(g):
    return [[row[x0:x0 + 8] for row in g[y0:y0 + 8]] for y0 in (0, 8) for x0 in (0, 8)]   # TL TR BL BR
def flat(t): return tuple(v for row in t for v in row)

class Page:
    """a run of CHR tiles; equal tiles are shared, and (with `near`) tiles that differ in at most that many pixels"""
    def __init__(self, size, first=None):
        self.size, self.tiles, self.index = size, [], {}
        if first is not None: self.add(first)
    def find(self, t, near=0):
        f = flat(t)
        if f in self.index: return self.index[f]
        if near:
            best = min(((sum(a != b for a, b in zip(f, g)), i) for i, g in enumerate(self.tiles)), default=(99, -1))
            if best[0] <= near: return best[1]
        return None
    def add(self, t, dedupe=True, near=0):
        if dedupe:
            i = self.find(t, near)
            if i is not None: return i
        assert len(self.tiles) < self.size, "CHR page full (%d tiles)" % self.size
        self.index.setdefault(flat(t), len(self.tiles)); self.tiles.append(flat(t))
        return len(self.tiles) - 1
    def bytes(self):
        return b"".join(chr_bytes([list(t[y * 8:y * 8 + 8]) for y in range(8)]) for t in self.tiles) + bytes(16 * (self.size - len(self.tiles)))
BLANK8 = [[0] * 8 for _ in range(8)]

# ---------------------------------------------------------------- the status bar's page
fontpage = Page(128)
for ch in FONT_ORDER: fontpage.add(glyph(ch), dedupe=False)
# Lines that never change are drawn here in a narrow font, 7 high and mostly 3 wide, and cut into tiles: twice as many
# letters to a line as the 8 x 8 letters give.  Rows of a letter from the top, by spaces.
NARROW = {
 'A': "010 101 101 111 101 101 101", 'B': "110 101 101 110 101 101 110", 'C': "011 100 100 100 100 100 011", 'D': "110 101 101 101 101 101 110",
 'E': "111 100 100 110 100 100 111", 'F': "111 100 100 110 100 100 100", 'G': "011 100 100 101 101 101 011", 'H': "101 101 101 111 101 101 101",
 'I': "111 010 010 010 010 010 111", 'J': "001 001 001 001 101 101 010", 'K': "101 101 110 100 110 101 101", 'L': "100 100 100 100 100 100 111",
 'M': "10001 11011 10101 10101 10001 10001 10001", 'N': "1001 1101 1101 1011 1011 1001 1001", 'O': "010 101 101 101 101 101 010", 'P': "110 101 101 110 100 100 100",
 'R': "110 101 101 110 101 101 101", 'S': "011 100 100 010 001 001 110", 'T': "111 010 010 010 010 010 010", 'U': "101 101 101 101 101 101 111",
 'V': "101 101 101 101 101 010 010", 'W': "10001 10001 10001 10101 10101 11011 10001", 'X': "101 101 010 010 010 101 101", 'Y': "101 101 101 010 010 010 010",
 '2': "110 001 001 010 100 100 111", ':': "0 0 1 0 1 0 0", '+': "000 000 010 111 010 000 000", ' ': "00 00 00 00 00 00 00"}
LABELS = {"PICK": "LEFT AND RIGHT PICK THE LEVEL", "JOIN": "PAD 2 START: PLAYER 2 JOINS", "KEYS": "A PUT  B RUB  SEL TILE  HOLD SEL: MORE  START TRY",
          "HELD": "UP DOWN ALL TILES  LEFT TUNE  RIGHT SCENE"}
def label(text):
    rows = [[0] + sum(([3 * int(v) for v in NARROW[ch].split()[y]] + [0] for ch in text), []) for y in range(7)]
    w = -(-len(rows[0]) // 8) * 8; rows = [[0] * w] + [r + [0] * (w - len(r)) for r in rows]
    assert w <= 25 * 8, "%s: %d tiles wide, 25 fit beside the brush" % (text, w // 8)
    return [fontpage.add([r[x:x + 8] for r in rows]) for x in range(0, w, 8)]
label_tiles = {k: label(t) for k, t in LABELS.items()}
keys_n = max(len(label_tiles[k]) for k in ("KEYS", "HELD"))             # one is written over the other
for k in ("KEYS", "HELD"): label_tiles[k] += [0] * (keys_n - len(label_tiles[k]))

# ---------------------------------------------------------------- what the bundled levels use
tm0 = json.load(open(os.path.join(HERE, "tilemap.json"))); om0 = json.load(open(os.path.join(HERE, "objmap.json")))
# How often the levels use each picture of the tileset: the terrain cells, and with them the numbers a saved level is
# made of, go by it.  So the counts are kept in a file, and a level more or less in levels/ changes no cell;
# LEVELS_DIR=... counts afresh (and may give every terrain cell another number).
USE_FILE = os.path.join(HERE, "terrain_use.json")
if "LEVELS_DIR" in os.environ or not os.path.exists(USE_FILE):
    use = Counter()
    for f in sorted(glob.glob(os.path.join(LEVELS, "*.json"))):
        for sec in json.load(open(f)).values():
            if isinstance(sec, dict):
                for k in ("TILES", "TILES_BG"):
                    for v in sec.get(k, {}).values(): use[v] += 1
else: use = Counter(json.load(open(USE_FILE)))
TILESET = src("gen_bg/bg_tiles.png")
def skey(s): c, r = s.split(","); return (int(r), int(c))
def slot_im(slot):
    c, r = (int(v) for v in slot.split(","))
    return TILESET.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16))
def slots_named(name): return sorted([s for s, n in tm0.items() if n == name], key=lambda s: (-use[s], skey(s)))

def cell_image(name, gfx):
    kind = gfx["src"][0]
    if kind == "slot": return slot_im(gfx["src"][1]), gfx["src"][1]
    if kind == "auto":
        ss = slots_named(gfx["src"][1] or name)
        if not ss: raise SystemExit("art.py: no tileset slot for " + name)
        s = ss[min(gfx["src"][2], len(ss) - 1)]
        return slot_im(s), s
    _, nm, fr, part = gfx["src"]
    im = spr(nm, fr)
    if im.width == 16 and im.height >= 16 * (part + 1): return im.crop((0, 16 * part, 16, 16 * part + 16)), None
    box = im.getbbox(); im = im.crop(box); out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))     # (the axe is 20x19)
    out.alpha_composite(im.crop((max(0, (im.width - 16) // 2), max(0, im.height - 16), min(im.width, (im.width - 16) // 2 + 16), im.height)),
                        (max(0, (16 - im.width) // 2), max(0, 16 - im.height)))
    return out, None

def bg_rgb(pal, i, fire=False):
    if i == 0: return NESPAL[BLACK]
    c = BG_PALS[pal][i - 1][0]
    return NESPAL[ACCENT_FIRE if fire and pal == 3 and i == 1 else c]
def differ(a, b):
    """how many of the 256 pixels of two fitted cell pictures show a different colour"""
    return sum(bg_rgb(a[0], u) != bg_rgb(b[0], v) for ra, rb in zip(a[1], b[1]) for u, v in zip(ra, rb))

NEAR = 3                                   # background tiles this close (pixels of 64) are one tile
CELL_TILES, EXT_TILES = 128, 32            # the cells' own page, and the tiles every backdrop page carries for them
cellpage = Page(CELL_TILES + EXT_TILES, BLANK8)
CELLS = list(T.CELLS)                      # + the terrain cells made below
pic = {}                                   # cell name -> (palette, rows)
taken = set()                              # slots that are a base cell's picture
SCENERY = {n for c, n, k, a, g in T.CELLS if 0x40 <= c <= 0x4D}       # pictures only: they get tiles if the levels use them enough
scenery_pic = {}
for code, name, cls, arg, gfx in T.CELLS:
    if gfx is None: continue
    im, slot = cell_image(name, gfx)
    pn, rows, _ = fit(im, BG_PALS, BG_ZERO)
    if name in SCENERY: scenery_pic[name] = (pn, rows, slot); continue
    pic[name] = (pn, rows)
    if slot: taken.add(slot)
cell_tiles = {}; cell_pal = {}
def place(name):
    pn, rows = pic[name]
    cell_tiles[name] = [cellpage.add(q, near=NEAR) for q in quarters(rows)]; cell_pal[name] = pn
for code, name, cls, arg, gfx in T.CELLS:
    if name in pic: place(name)
base_tiles = len(cellpage.tiles)
if os.environ.get("ARTDBG"):
    for code, name, cls, arg, gfx in T.CELLS:
        if name in pic: print("base", name, sorted(set(cell_tiles[name])))

# terrain: the tileset slots the levels use most get a cell of their own, with the slot's own picture; every
# other slot is shown as the cell of its kind that looks most like it
CLASS_OF = {n: c for _, n, c, _, _ in T.CELLS}
OWNABLE = {n for n, c in CLASS_OF.items() if c in ("SOLID", "TOP", "AIR", "ICE", "CLIMB", "HURT") and "PIPE" not in n and n not in ("USED", "STONE", "BRIDGE")}
FREE = [0x27, 0x3E, 0x3F] + list(range(0x4E, 0x60)) + list(range(0x7B, 0xBF))
tm = dict(tm0); own = {}                   # slot -> terrain cell name
by_class = {}                              # class -> names whose picture a slot may borrow
def empty(im): return im.getbbox() is None
def nearest(p, cls, base):
    c = [(differ(p, pic[n]), n) for n in by_class.get(cls, []) + ([base] if base in pic else [])]
    return min(c) if c else (999, None)
def named_use(n): return sum(use[s] for s in tm0 if tm0[s] == n)
scenery_slot = {v[2]: n for n, v in scenery_pic.items() if v[2]}
cands = sorted([s for s, n in tm0.items() if n in OWNABLE and s not in taken],
               key=lambda s: (-(named_use(scenery_slot[s]) if s in scenery_slot else use[s]), skey(s)))
fitted = {}
for s in cands:
    im = slot_im(s)
    if empty(im): continue
    pn, rows, _ = fit(im, BG_PALS, BG_ZERO); fitted[s] = (pn, rows)
def tiles_needed(p):
    need = 0; seen = []
    for q in quarters(p[1]):
        if cellpage.find(q, NEAR) is None and flat(q) not in seen: need += 1; seen.append(flat(q))
    return need
for s in cands:
    if s not in fitted: continue
    base = tm0[s]; cls = CLASS_OF[base]; p = fitted[s]
    if s in scenery_slot:                                        # a scenery cell of the game's own list
        name = scenery_slot[s]
        if named_use(name) > 0 and len(cellpage.tiles) + tiles_needed(p) <= cellpage.size:
            pic[name] = p; place(name); by_class.setdefault(cls, []).append(name)
        continue
    d, n = nearest(p, cls, base)
    if d <= 6: tm[s] = n; continue                               # as good as the same picture
    need = tiles_needed(p)
    if use[s] > 0 and FREE and len(cellpage.tiles) + need <= cellpage.size:
        name = "T%s" % s.replace(",", "_"); code = FREE.pop(0)
        CELLS.append((code, name, cls, 0, dict(src=("slot", s)))); pic[name] = p; place(name)
        by_class.setdefault(cls, []).append(name); own[s] = name; tm[s] = name
        if os.environ.get("ARTDBG"): print("own", s, cls, use[s], len(cellpage.tiles))
    elif cls == "AIR":
        tm[s] = n if d <= 70 else "AIR"                          # scenery with no near picture: left out
    else:
        tm[s] = n
CELLS.sort(key=lambda c: c[0])
for n in scenery_pic:                                            # scenery that got no tiles: borrow a look-alike, or show nothing
    if n in pic: continue
    d, m = nearest(scenery_pic[n][:2], "AIR", None)
    if m and d <= 70: pic[n] = pic[m]; cell_tiles[n] = cell_tiles[m]; cell_pal[n] = cell_pal[m]
# a hanging pipe's mouth is the standing one's, turned over.  It is drawn over the tiles its own picture had, when all
# the others have theirs: no cell gets another code or picture by it
MOUTH = [("PIPE_BL", "PIPE_TL"), ("PIPE_BR", "PIPE_TR")]
room = sorted({t for n, _ in MOUTH for t in cell_tiles[n]} - {t for n, q in cell_tiles.items() if n not in ("PIPE_BL", "PIPE_BR") for t in q} - {0})
kept = [i for i in range(len(cellpage.tiles)) if i not in room]
for n, m in MOUTH:
    pic[n] = (pic[m][0], pic[m][1][::-1]); cell_pal[n] = pic[m][0]; cell_tiles[n] = []
    for g in map(flat, quarters(pic[n][1])):
        d, t = min((sum(a != b for a, b in zip(g, cellpage.tiles[k])), k) for k in kept)
        if d > NEAR:
            if not room: raise SystemExit("art.py: no tile for the hanging pipe's mouth (nearest differs in %d pixels)" % d)
            t = room.pop(0); cellpage.tiles[t] = g; kept.append(t)
        cell_tiles[n].append(t)
print("level cells: %d pictures of the game's own, %d terrain cells; %d of %d tiles (%d before terrain and scenery); %d codes left; scenery without a picture: %s"
      % (len([c for c in T.CELLS if c[1] in pic]), len(own), len(cellpage.tiles), cellpage.size, base_tiles, len(FREE), " ".join(sorted(n for n in SCENERY if n not in pic)) or "none"))
covered = sum(use[s] for s in use if s in own or s in taken or (s in tm and tm0.get(s) == tm[s] and differ(fitted[s], pic[tm[s]]) <= 6 if s in fitted and tm.get(s) in pic else False))
print("  of %d tiles placed in the bundled levels, %d are shown with their own picture" % (sum(use.values()), covered))
json.dump(tm, open(os.path.join(OUT, "tilemap.json"), "w"), indent=0)
om = dict(om0)
for obj, cell in (("BLUE BRICK", "BRICK_BLUE"),):
    e = dict(om.get(obj) or {}); e["cell"] = cell; e.setdefault("mods", {}); om[obj] = e
json.dump(om, open(os.path.join(OUT, "objmap.json"), "w"), indent=1)

# ---------------------------------------------------------------- sprites
def blocks(rows):
    """a fitted sprite, any size -> {(column, level): 16x16 rows}; level 0 is the bottom 16 lines.  Empty blocks, and
    blocks with only a line or two of the picture in them, are left out."""
    h, w = len(rows), len(rows[0]); out = {}
    cols = (w + 15) // 16; x0 = (cols * 16 - w) // 2
    for c in range(cols):
        for lv in range((h + 15) // 16):
            g = [[0] * 16 for _ in range(16)]
            for y in range(16):
                sy = h - 16 * (lv + 1) + y
                if sy < 0: continue
                for x in range(16):
                    sx = c * 16 + x - x0
                    if 0 <= sx < w: g[y][x] = rows[sy][sx]
            lines = sum(any(r) for r in g)
            if lines > (2 if lv > 0 else 0): out[(c, lv)] = g
    return out

def hero_fit(im): return fit(im, {0: SPR_PALS[0]})[1]
def hero_small(rows):
    """the 16x32 ghost as a 16x16 one: the head keeps its lines, the rest gives up every line it can spare"""
    used = [y for y, r in enumerate(rows) if any(r)]
    if not used: return [[0] * 16 for _ in range(16)]
    top, n = used[0], 32 - used[0]
    if n <= 16: keep = list(range(top, 32))
    else:
        head = 8; rest = n - head
        keep = list(range(top, top + head)) + [top + head + round(i * (rest - 1) / 7) for i in range(8)]
    out = [rows[y] for y in keep]
    return [[0] * 16 for _ in range(16 - len(out))] + out
sys.path.insert(0, HERE)
from skin import HERO_FRAMES, hero_tables
def tall32(im):
    """16 x 32, standing on the bottom line; of a wider picture the 16 columns with the most in them"""
    im = im.crop((0, 0, im.width, min(32, im.height))); a = np.array(im)[:, :, 3] > 127
    x = max(range(im.width - 15), key=lambda x: (a[:, x:x + 16].sum(), -abs(x - (im.width - 16) // 2)))
    out = Image.new("RGBA", (16, 32), (0, 0, 0, 0)); out.alpha_composite(im.crop((x, 0, x + 16, im.height)), (0, 32 - im.height))
    return out
# the hero's poses and the PC game's pictures for them (those it has none for borrow another: tools/skin.py)
HERO_SRC = dict(STAND=("big_walk", 0), WALK1=("big_walk", 1), WALK2=("big_walk", 2), WALK3=("big_walk", 3), WALK4=("big_walk", 0),
                RUN1=("big_run", 1), RUN2=("big_run", 2), RUN3=("big_run", 3), RUN4=("big_run", 0), JUMP=("big_jump", 0), FALL=("big_runjump", 0),
                SKID=("big_skid", 0), DUCK=("big_duck", 0), THROW=("fire_shoot", 0), CLIMB1=("big_climb", 0), CLIMB2=("big_climb", 1),
                SWIM1=("big_swim", 0), SWIM2=("big_swim", 1), HURT=("dead", 0), WIN=("big_goal", 0))
EMPTY = [[0] * 16 for _ in range(32)]
hero_big = {n: hero_fit(tall32(spr("mario_" + f, k))) for n, (f, k) in HERO_SRC.items()}
hero_sm = {n: hero_small(g) for n, g in hero_big.items()}
hero_sm["HURT"] = hero_big["HURT"][16:]                          # (the fallen ghost is 16 lines as it is)
def half_grown(rows):                                            # between the two sizes: 24 lines of the big one's
    used = [y for y, r in enumerate(rows) if any(r)]; n = len(used)
    return [[0] * 16 for _ in range(8)] + ([[0] * 16] * 24 + [rows[used[round(i * (n - 1) / (min(n, 23) - 1))]] for i in range(min(n, 23))])[-24:]
hero_big["GROW"] = half_grown(hero_big["STAND"]); hero_sm["GROW"] = hero_sm["STAND"]
def hero_tiles(name):
    """a pose's 12 tiles: the small hero's four, the big one's eight"""
    return b"".join(chr_bytes([row[x0:x0 + 8] for row in g[y0:y0 + 8]])
                    for g in (hero_sm.get(name, EMPTY[:16]), hero_big.get(name, EMPTY)) for y0 in range(0, len(g), 8) for x0 in (0, 8))

# creatures and items: NAME, sprite, frame.  A walk's two frames stay next to each other.
ENEMY_FRAMES = [
    ("GOOMBA1", "goomba", 0), ("GOOMBA2", "goomba", 1), ("GOOMBA_FLAT", "goomba_sq", 0),
    ("KOOPA1", "koopa", 0), ("KOOPA2", "koopa", 1), ("SHELL", "shell", 0),
    ("KOOPAR1", "koopa_red", 0), ("KOOPAR2", "koopa_red", 1),
    ("SPINY1", "spiney", 0), ("SPINY2", "spiney", 1),
    ("BUZZY1", "buzzybeetle", 0), ("BUZZY2", "buzzybeetle", 1),
    ("WING1", "paragoomba", 0), ("WING2", "paragoomba", 1),
    ("PKOOPA1", "parakoopa", 0), ("PKOOPA2", "parakoopa", 1),
    ("PIRANHA1", "piranhaplant", 0), ("PIRANHA2", "piranhaplant", 1),
    ("CHEEP1", "cheepcheep", 0), ("CHEEP2", "cheepcheep", 1), ("BLOOPER1", "blooper", 0), ("BLOOPER2", "blooper", 1),
    ("BULLET", "bulletbill", 0), ("PODOBOO", "podoboo", 0),
    ("BRO1", "hammerbro", 0), ("BRO2", "hammerbro", 1), ("LAKITU", "lakitu", 0), ("THWOMP", "thwomp", 0), ("BOO", "boo", 0),
    ("BOSS1", "bowser", 0),
    ("MUSH", "mushroom", 0), ("FLOWER", "fireflower", 0), ("STAR", "star", 0), ("ONEUP", "1up", 0), ("POISON", "poison", 0),
    ("VINEHEAD", "beanstalk", 0),
]
EN_SPARE = list(range(0x18, 0x40)) + list(range(0x70, 0x80))     # room left in the hero's two pages
en = Page(128 + len(EN_SPARE), BLANK8)
def en_no(i): return 0x80 + i if i < 128 else EN_SPARE[i - 128]
frames = []                      # per frame: dict(tiles=[tl,tr,bl,br], up=index or 255, wide=index or 255, pal=n)
frame_no = {}
def quad(g): return [en.add(q) for q in quarters(g)]
pending = []
for name, sn, fr in ENEMY_FRAMES:
    pn, rows, _ = fit(spr(sn, fr), SPR_PALS)
    frame_no[name] = len(frames); frames.append(dict(pal=pn, up=255, wide=255, tiles=[0, 0, 0, 0], name=name))
    pending.append((frame_no[name], blocks(rows), pn))
# the goal pole's flag, in crimson and gold: the PC game's is a hanging cloth, this is a pennant that comes down the pole
def pennant(h=15):
    """a triangle: upright along the pole at its right edge, its point to the left"""
    g = [[0] * 16 for _ in range(16)]; mid = h // 2
    for y in range(h):
        x0 = round(abs(y - mid) * 2)
        for x in range(x0, 16): g[y][x] = 2 if x < x0 + 2 or x == 15 else 1
        if abs(y - mid) <= 2:
            for x in range(9 + abs(y - mid), 14 - abs(y - mid)): g[y][x] = 2
    return g
frame_no["FLAG"] = len(frames); frames.append(dict(pal=3, up=255, wide=255, tiles=[0, 0, 0, 0], name="FLAG"))
pending.append((frame_no["FLAG"], {(0, 0): pennant()}, 3))
for no, bl, pn in pending:
    cols = sorted({c for c, _ in bl}); top = max(lv for _, lv in bl)
    first = {}
    for c in cols:
        prev = None
        for lv in range(0, max(l for cc, l in bl if cc == c) + 1):
            g = bl.get((c, lv), [[0] * 16 for _ in range(16)])
            if lv == 0 and c == cols[0]: i = no
            else: i = len(frames); frames.append(dict(pal=pn, up=255, wide=255, tiles=[0, 0, 0, 0], name=None))
            frames[i]["tiles"] = quad(g)
            if lv == 0: first[c] = i
            else: frames[prev]["up"] = i
            prev = i
    if len(cols) > 1: frames[first[cols[0]]]["wide"] = first[cols[1]]
assert len(frames) < 255

def small8(pts):
    g = [[0] * 8 for _ in range(8)]
    for y, row in enumerate(pts):
        for x, ch in enumerate(row):
            g[y][x] = {'.': 0, '1': 1, '2': 2, '3': 3}[ch]
    return g
def from_spr(name, box, fr=0, pals=SPR_PALS):
    pn, rows, _ = fit(spr(name, fr).crop(box), pals); return rows, pn
SPARK = small8(["...3....", ".3.3.3..", "..333...", "3332333.", "..333...", ".3.3.3..", "...3....", "........"])
CURSOR = small8(["33333...", "3.......", "3.......", "3.......", "3.......", "........", "........", "........"])
small = {  # name -> (tile rows, palette)
    "BALL": from_spr("fireball", (4, 4, 12, 12)), "SPARK": ([[2 if v else 0 for v in row] for row in SPARK], 3), "HAMMER": from_spr("hammer2", (0, 0, 8, 8)),
    "PLAT": from_spr("platform", (16, 0, 24, 8)), "BRICKBIT": from_spr("shard", (0, 0, 8, 8)),
    "COINSM": from_spr("coin", (4, 4, 12, 12)), "CURSOR": (CURSOR, 2),
    "MASK": ([[1] * 8] * 8, 2),          # solid: hides what of a player is inside a pipe (src/player.s, warp_mask)
}
small_tiles = {n: en.add(g, dedupe=False) for n, (g, _) in small.items()}
print("creature and item sprite tiles: %d of %d (%d frames and parts)" % (len(en.tiles), en.size, len(frames)))

# ---------------------------------------------------------------- backdrops
# One per PC background, in the order of the theme number a level carries (0..7 are what they always were).
THEMES = [("CLASSIC", "classic"), ("CAVE", "underground"), ("CASTLE", "castle"), ("UNDERWATER", "underwater"), ("STARRY NIGHT", "starrynight_0"),
          ("SNOW", "snow"), ("DESERT", "desert"), ("GHOST", "ghost"), ("CLOUDS", "clouds"), ("BLUE CAVE", "cave_blue"),
          ("CAVE ENTRANCE", "cave_entrance"), ("DESERT BRICKS", "desertbricks"), ("CASTLE GARDEN", "castlegarden"), ("MOUNTAIN", "mountain"),
          ("HILLS", "hills"), ("SKY HILLS", "skyhills"), ("SNOW HILLS", "snowhills"), ("ICE", "ice_0"), ("METAL", "metal"), ("PIPES", "pipes"),
          ("WATERFALL", "waterfall_0"), ("FOREST", "forest_0"), ("BONUS", "bonus"), ("HOUSE", "toadhouse"), ("MINIGAME", "minigame"),
          ("DUNGEON", "dungeon"), ("VOLCANO", "volcano"), ("FORT", "fort"), ("AIRSHIP", "airship"), ("STORM", "stormy")]
FIRE = {"CASTLE", "VOLCANO", "FORT", "AIRSHIP", "DUNGEON"}
WALLS = {"CASTLE", "GHOST", "DUNGEON", "FORT", "UNDERWATER", "HOUSE", "MINIGAME", "AIRSHIP", "PIPES"}    # no sky above these
BD_BANK0, BD_BANKS, BD_TILES, MAX_ROWS = 42, 8, 128 - EXT_TILES, 27
USABLE = [i for i in range(64) if (i & 15) < 13 and i not in (0x0D, 0x20)]
def lum(c): return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
def tone_d(a, b):
    ya, yb = lum(a), lum(b)
    return (ya - yb) ** 2 + 1.2 * (((a[0] - ya) - (b[0] - yb)) ** 2 + ((a[2] - ya) - (b[2] - yb)) ** 2)
HUE_COL = [(215, 1), (240, 2), (265, 3), (300, 4), (332, 5), (2, 6), (25, 7), (55, 8), (90, 9), (120, 10), (150, 11), (190, 12)]
def tones_to_nes(tones):
    """the backdrop's tones, lighter than its ground tone, as console colours: the column of the tone's own hue (the
    grey column for a tone with next to no colour), a row for its lightness, and each tone a row above the one before"""
    import colorsys
    out = {}; row = -1
    for t in sorted(tones, key=lum):
        h, s, v = colorsys.rgb_to_hsv(t[0] / 255, t[1] / 255, t[2] / 255); h *= 360; y = lum(t)
        if s < 0.14:
            row = row + 1 if row >= 0 else (0 if y < 120 else 1); out[t] = (0x00, 0x10, 0x30, 0x30)[min(row, 3)]; continue
        col = min(HUE_COL, key=lambda hc: min(abs(h - hc[0]), 360 - abs(h - hc[0])))[1]
        row = min(3, row + 1 if row >= 0 else (0 if y < 120 else 1))
        out[t] = row * 16 + col
    return out

def reduce_to(vecs, weight, k, seed_n):
    """choose k of the vectors (rows of a float array) to stand for all: the commonest seed_n, then again and again the
    one that is worst served, by how often it is used.  -> for each vector, the index of the one that stands for it"""
    n = len(vecs)
    if n <= k: return list(range(n))
    order = np.argsort(-weight); chosen = list(order[:seed_n])
    sq = (vecs ** 2).sum(1)
    def dist_to(i): return sq + sq[i] - 2 * vecs @ vecs[i]
    best = np.full(n, np.inf); who = np.zeros(n, dtype=int)
    for i in chosen:
        d = dist_to(i); m = d < best; best[m] = d[m]; who[m] = i
    w = np.sqrt(weight)
    while len(chosen) < k:
        i = int(np.argmax(best * w)); chosen.append(i)
        d = dist_to(i); m = d < best; best[m] = d[m]; who[m] = i
    return list(who)

def backdrop(name, file):
    im = src("gen_bg/bg_%s.png" % file).convert("RGB")
    key = hashlib.sha1(im.tobytes() + repr((im.size, BD_TILES, MAX_ROWS, 3)).encode()).hexdigest()
    cache = os.path.join(OUT, "bd_%s.pickle" % file)
    if os.path.exists(cache):
        got = pickle.load(open(cache, "rb"))
        if got["key"] == key: return got
    w, h = im.size
    W = max(c for c in (2, 4, 8, 16, 32) if c * 16 <= w)
    if h <= 128 and h % 16 == 0 and (h // 16) & (h // 16 - 1) == 0: H, repeat = h // 16, 1
    else: H, repeat = min(h // 16, MAX_ROWS), 0
    im = im.crop((0, h - H * 16, W * 16, h))
    count = Counter(im.getdata()); ground = count.most_common(1)[0][0]
    tones = [c for c in count if c != ground]
    remap = {ground: ground}
    lighter = [c for c in tones if lum(c) > lum(ground)]
    for c in tones:
        if c not in lighter: remap[c] = ground                   # darker than the commonest tone: one with it
    while len(lighter) > 3:                                       # (does not happen with this art: 4 tones at most)
        a = min(lighter, key=lambda c: count[c]); lighter.remove(a); remap[a] = min(lighter, key=lambda c: d2(a, c))
    nes = tones_to_nes(lighter); order = sorted(lighter, key=lum)
    idx = {ground: 0}
    for i, c in enumerate(order): idx[c] = i + 1
    for c in tones:
        if c not in idx: idx[c] = idx[remap[c]]
    px = np.array([idx[c] for c in im.getdata()], dtype=np.uint8).reshape(H * 16, W * 16)
    # 8x8 tiles, then as few as the page holds
    tl = px.reshape(H * 2, 8, W * 2, 8).swapaxes(1, 2).reshape(-1, 64)
    uniq, inv, cnt = np.unique(tl, axis=0, return_inverse=True, return_counts=True)
    level = np.array([0] + [lum(c) for c in order] + [0] * (3 - len(order)))
    def feature(tiles8):
        """how alike two tiles look: mostly how light each quarter of a quarter is (so two dither patterns of one
        shade are near each other), a little the pixels themselves"""
        v = level[tiles8].reshape(-1, 8, 8)
        coarse = v.reshape(-1, 4, 2, 4, 2).mean(axis=(2, 4)).reshape(-1, 16)
        return np.concatenate([coarse * 2.0, v.reshape(-1, 64) * 0.3], axis=1)
    who = reduce_to(feature(uniq), cnt.astype(float), BD_TILES, 24)
    reps = sorted(set(who)); slot = {r: i for i, r in enumerate(reps)}
    tmap = np.array([slot[who[i]] for i in inv.reshape(-1)]).reshape(H * 2, W * 2)
    tiles = [uniq[r].reshape(8, 8).tolist() for r in reps]
    # 16x16 pieces: at most 256
    mt = tmap.reshape(H, 2, W, 2).swapaxes(1, 2).reshape(-1, 4)
    um, minv, mcnt = np.unique(mt, axis=0, return_inverse=True, return_counts=True)
    if len(um) > 256:
        vec = np.array([[level[v] for q in m for v in np.array(tiles[q]).reshape(-1)] for m in um])
        mwho = reduce_to(vec, mcnt.astype(float), 256, 64)
        mreps = sorted(set(mwho)); mslot = {r: i for i, r in enumerate(mreps)}
        minv = np.array([mslot[mwho[i]] for i in minv.reshape(-1)]); um = um[mreps]
    got = dict(key=key, W=W, H=H, repeat=repeat, tiles=tiles, metas=um.tolist(), map=minv.reshape(H, W).tolist(),
               pal=[nes[c] for c in order] + [BLACK] * (3 - len(order)), raw_tiles=len(uniq))
    pickle.dump(got, open(cache, "wb"))
    return got

bd = [backdrop(n, f) for n, f in THEMES]
bd_banks = [bytearray() for _ in range(BD_BANKS)]
theme_rec = []
for t, ((name, file), b) in enumerate(zip(THEMES, bd)):
    blob = bytearray(1024)
    for i, m in enumerate(b["metas"]):
        for q in range(4): blob[q * 256 + i] = 128 + EXT_TILES + m[q]
    for row in b["map"]: blob += bytes(row)
    bank = next((i for i, k in enumerate(bd_banks) if len(k) + len(blob) <= 0x2000), None)
    if bank is None: raise SystemExit("art.py: the backdrop maps need more than %d banks" % BD_BANKS)
    at = len(bd_banks[bank]); bd_banks[bank] += blob
    pal = [BLACK] + b["pal"]
    for p in (1, 2, 3):
        pal += [BLACK] + [(ACCENT_FIRE if name in FIRE and p == 3 and i == 0 else c) for i, (c, _) in enumerate(BG_PALS[p])]
    theme_rec.append(dict(bank=BD_BANK0 + bank, hi=0xA0 + (at >> 8), wmask=b["W"] - 1, shift={2: 1, 4: 2, 8: 3, 16: 4, 32: 5}[b["W"]], h=b["H"],
                          repeat=1 if b["repeat"] else 2 if name in WALLS else 0, chr=16 + 2 * t, pal=pal))
    assert at & 255 == 0
    while len(bd_banks[bank]) & 255: bd_banks[bank].append(0xFF)
open(os.path.join(OUT, "backdrops.bin"), "wb").write(b"".join(bytes(k) + bytes([0xFF]) * (0x2000 - len(k)) for k in bd_banks))
print("backdrops: %d themes in %d of %d banks; tiles before sharing: %s" % (len(bd), sum(1 for k in bd_banks if k), BD_BANKS,
      " ".join("%s:%d" % (f, b["raw_tiles"]) for (n, f), b in zip(THEMES, bd))))

# ---------------------------------------------------------------- the CHR ROM
CHR_FONT, CHR_CELLS, CHR_HERO_S, CHR_HERO_B, CHR_EN, CHR_BD = 0, 2, 4, 5, 6, 16
chr_rom = bytearray(0x20000)
def put(page_no, data): chr_rom[page_no * 0x400:page_no * 0x400 + len(data)] = data
allcells = cellpage.bytes()
put(CHR_FONT, fontpage.bytes()); put(CHR_CELLS, allcells[:CELL_TILES * 16]); 
# The hero's pages.  Player 1's are seen at sprite tiles $00-$3F, two poses to a page; player 2's at $40-$7F, four to a
# page; the kernel puts in the one with the pose.  What is left of both ($18-$3F, $70-$7F) is the creatures', the same in all.
CHR_HERO_MORE = CHR_BD + 2 * len(bd); NPOSE = len(HERO_FRAMES)
HERO_PAGES = [[CHR_HERO_S] + [CHR_HERO_MORE + i for i in range(NPOSE // 2 - 1)], [CHR_HERO_B] + [CHR_HERO_MORE + NPOSE // 2 - 1 + i for i in range(NPOSE // 4 - 1)]]
for k, pages in enumerate(HERO_PAGES):
    for f, n in enumerate(HERO_FRAMES):
        o = pages[f // (2, 4)[k]] * 0x400 + 192 * (f % (2, 4)[k]); chr_rom[o:o + 192] = hero_tiles(n)
enb = en.bytes(); put(CHR_EN, enb[:128 * 16])
for i, no in enumerate(EN_SPARE):
    for p in HERO_PAGES[no >> 6]: chr_rom[p * 0x400 + (no & 63) * 16:p * 0x400 + (no & 63) * 16 + 16] = enb[(128 + i) * 16:(129 + i) * 16]
for t, b in enumerate(bd):
    put(CHR_BD + 2 * t, allcells[CELL_TILES * 16:] + b"".join(chr_bytes(tl) for tl in b["tiles"]))

# ---------------------------------------------------------------- the editor's brushes
cell_tiles["WINDOW"] = [0] * 4; cell_pal["WINDOW"] = 0          # a plain dark wall (the backdrop's ground colour): fills rooms that are not to show the backdrop
EDPAL = list(T.EDITOR_PALETTE)
terrain_brushes = sorted(own, key=lambda s: -use[s])[:14]
at = EDPAL.index("GROUND") + 1
for i, s in enumerate(terrain_brushes): EDPAL.insert(at + i, own[s])
EDPAL.insert(EDPAL.index("BRICK") + 1, "BRICK_BLUE")
BYNAME = {c[1]: c[0] for c in CELLS}
BRUSH_LABEL = dict(Q_COIN="? COIN", Q_MUSH="? MUSHROOM", Q_FLOWER="? FLOWER", Q_STAR="? STAR", Q_1UP="? 1UP", Q_MULTI="? 10 COINS", Q_VINE="? VINE",
                   BRICK_MULTI="BRICK 10 COINS", BRICK_STAR="BRICK STAR", BRICK_1UP="BRICK 1UP", HID_COIN="HIDDEN COIN", HID_1UP="HIDDEN 1UP",
                   SEMI="PLATFORM", LAVA_TOP="LAVA", PIPE_TL="PIPE UP", HPIPE_LT="PIPE SIDEWAYS", PIPE_BL="PIPE DOWN", DOOR_TOP="DOOR", LINK="LINK PIPE DOOR",
                   POLE_TOP="GOAL POLE", CLOUD_DECO="CLOUD PICTURE", TREE_TOP="TREE TOP", TREE_TRUNK="TREE TRUNK", FLOWER_DECO="FLOWERS",
                   CASTLE_BG="WALL PICTURE", CASTLE_TOP="BATTLEMENT", START="START", KOOPA="TURTLE", KOOPA_RED="RED TURTLE", GOOMBA="WALKER",
                   PARAGOOMBA="HOPPER", PARAKOOPA="HOP TURTLE", PARAKOOPA_RED="FLY TURTLE", BUZZY="CRAB", SPINY="SPIKY", PIRANHA="PIPE PLANT",
                   CHEEP="FISH", BLOOPER="SQUID", BULLET="BULLETS", PODOBOO="LAVA BALL", FIREBAR_CW="FIRE BAR", FIREBAR_CCW="FIRE BAR BACK",
                   HAMMER_BRO="THROWER", PLATFORM_H="LIFT SIDEWAYS", PLATFORM_V="LIFT UP DOWN", PLATFORM_FALL="LIFT FALLING", BOO="GHOST",
                   THWOMP="CRUSHER", MUSHROOM="MUSHROOM", ONEUP="1UP", CASTLE="CASTLE BLOCK", STONE="HARD BLOCK", NOTE="BOUNCE BLOCK")
# the tunes' names in the editor, by a level's music number (tools/level.js MUSIC_NAMES): nine letters fit
MUSIC_NAMES = re.findall(r'"([^"]+)"', re.search(r"const MUSIC_NAMES = \[(.*?)\]", open(os.path.join(HERE, "level.js")).read(), re.S)[1])
TUNE_LABEL = {"SUBCON": "DREAM", "SUBCON CAVE": "DREAMCAVE", "SUBCON BOSS": "NIGHTMARE", "YOSHI": "MARSH", "CHOCO": "MIRE", "HAMMER BATTLE": "BRAWL", "FINAL BOSS": "LAST BOSS", "NO MUSIC": "NONE"}
BRUSH_LABEL["BRICK_BLUE"] = "BLUE BRICK"; BRUSH_LABEL["WINDOW"] = "DARK WALL"
for i, s in enumerate(terrain_brushes): BRUSH_LABEL[own[s]] = "TERRAIN %d" % (i + 1)

# the editor shows the brush's picture in its status line, where the cells' page is not: a page of the brushes'
# tiles, which is behind tiles 128.. while the status line is drawn (src/kernel.s)
CHR_BRUSH = 8
# Other copies of the cells' page, each followed by its copy of the brushes': for backdrops whose see-through cells are to
# have another colour behind them than the screen's (tools/skin.py see_through).  Noir needs none of them.
CHR_ALT, ALT_PAGES = 92, 4
assert max(max(p) for p in HERO_PAGES) < CHR_ALT
brushpage = Page(128, BLANK8)
brush_rec = []
for n in EDPAL:
    if n in cell_tiles:
        brush_rec.append([128 + brushpage.add([list(cellpage.tiles[t][y * 8:y * 8 + 8]) for y in range(8)]) for t in cell_tiles[n]] + [0xF3 | cell_pal[n] << 2])
    else: brush_rec.append([0, 0, 0, 0, 0xFF])
put(CHR_BRUSH, brushpage.bytes())
open(os.path.join(OUT, "chr.bin"), "wb").write(chr_rom)
print("editor brush pictures: %d of %d tiles" % (len(brushpage.tiles), brushpage.size))

# ---------------------------------------------------------------- tables for the assembler
def table(name, vals, per=16):
    s = "%s:\n" % name
    for i in range(0, len(vals), per):
        s += "    .byte " + ",".join("$%02X" % v for v in vals[i:i + per]) + "\n"
    return s

N = T.NCELL
assert len({c[0] for c in CELLS}) == len(CELLS), "two cells with one code"
cls = [0] * N; arg = [0] * N; tl = [0] * N; tr = [0] * N; bl = [0] * N; br = [0] * N; pal = [0] * N; isbd = [1] * N
for code in range(T.SPAWN, T.SPAWN + 0x1B): cls[code] = T.CL["SPAWN"]
inc = "; made by tools/art.py from tools/tiles.py and the PC game's art: do not edit\n"
for k, v in T.CL.items(): inc += "CL_%s = %d\n" % (k, v)
for k, v in T.IT.items(): inc += "IT_%s = %d\n" % (k, v)
inc += "SPAWN_BASE = $%02X\nNCELL = $%02X\n" % (T.SPAWN, N)
for code, name, c, a, gfx in CELLS:
    inc += "C_%s = $%02X\n" % (name, code)
    cls[code] = T.CL[c]; arg[code] = T.IT[a] if isinstance(a, str) else a
    if name in cell_tiles:
        tl[code], tr[code], bl[code], br[code] = cell_tiles[name]; pal[code] = cell_pal[name]; isbd[code] = 0
inc += "EDPAL_N = %d\nNTHEMES = %d\n" % (len(EDPAL), len(THEMES))
inc += "CHR_BRUSH = %d\nQUICK_N = %d\n" % (CHR_BRUSH, len(T.QUICK_PALETTE))
inc += "CHR_FONT = %d\nCHR_CELLS = %d\nCHR_HERO_S = %d\nCHR_HERO_B = %d\nCHR_EN = %d\nBANK_BACKDROP = %d\n" % (CHR_FONT, CHR_CELLS, CHR_HERO_S, CHR_HERO_B, CHR_EN, BD_BANK0)
for k, t in label_tiles.items(): inc += ".macro LABEL_%s\n    .byte %s\n.endmacro\n" % (k, ",".join("$%02X" % v for v in t))
inc += ".macro CELL_TABLES\n" + table("cell_class", cls) + table("cell_arg", arg) + table("cell_tl", tl) + table("cell_tr", tr) + table("cell_bl", bl) + table("cell_br", br) + table("cell_pal", pal)
inc += table("cell_bd", isbd)
inc += table("editor_palette", [BYNAME[n] for n in EDPAL]) + ".endmacro\n"
inc += ".macro BRUSH_NAMES\n" + table("brush_names", [FONT_ORDER.index(ch) for n in EDPAL for ch in BRUSH_LABEL.get(n, n.replace("_", " ")).ljust(14)[:14]], 14)
names14 = lambda name, l: table(name, [FONT_ORDER.index(ch) for n in l for ch in n.ljust(14)[:14]], 14)
inc += names14("theme_names", [n for n, _ in THEMES]) + names14("tune_names", ["TUNE " + TUNE_LABEL.get(n, n) for n in MUSIC_NAMES])
inc += table("quick_brushes", [EDPAL.index(n) for n in T.QUICK_PALETTE])
for k, nm in enumerate(("tl", "tr", "bl", "br", "pal")): inc += table("brush_" + nm, [r[k] for r in brush_rec])
inc += ".endmacro\n"
inc += ".macro THEME_TABLES\n"
for k in ("bank", "hi", "wmask", "shift", "h", "repeat", "chr"): inc += table("theme_" + k, [r[k] for r in theme_rec])
inc += table("theme_cells", [CHR_CELLS] * len(theme_rec))
inc += table("theme_pal", [v for r in theme_rec for v in r["pal"]])
inc += ".endmacro\n"
open(os.path.join(OUT, "tiles.inc"), "w").write(inc)

s = "; made by tools/art.py: do not edit\n; sprite tile numbers: $00-$17 player 1's hero, $40-$6F player 2's, $80-$FF and the rest of the hero's pages creatures and items\n"
for i, n in enumerate(HERO_FRAMES): s += "PF_%s = %d\n" % (n, i)
s += "PF_COUNT = %d\n" % len(HERO_FRAMES)
for n, i in frame_no.items(): s += "EF_%s = %d\n" % (n, i)
for n, t in small_tiles.items(): s += "ST_%s = $%02X\nSP_%s = %d\n" % (n, en_no(t), n, small[n][1])
s += ".macro SPRITE_TABLES\n"
for q, nm in enumerate(("ef_tl", "ef_tr", "ef_bl", "ef_br")): s += table(nm, [en_no(f["tiles"][q]) for f in frames])
s += table("ef_up", [f["up"] for f in frames]) + table("ef_wide", [f["wide"] for f in frames]) + table("ef_pal", [f["pal"] for f in frames])
sp = [BLACK] + [c for c, _ in SPR_PALS[0]] + [BLACK] + P2_HERO + [BLACK] + [c for c, _ in SPR_PALS[2]] + [BLACK] + [c for c, _ in SPR_PALS[3]]
s += table("sprite_pal", sp)
shown = [hero_tables(set(g)) for g in (hero_sm, hero_big)]
s += table("hero_pic", shown[0][0] + shown[1][0]) + table("hero_n", shown[0][1] + shown[1][1])
s += table("hero_page1", HERO_PAGES[0]) + table("hero_page2", HERO_PAGES[1])
s += "NSMALL = %d\n" % len(small)
s += table("st_tile", [en_no(small_tiles[n]) for n in small]) + table("st_pal", [small[n][1] for n in small])
s += ".endmacro\n"
open(os.path.join(OUT, "sprites.inc"), "w").write(s)

json.dump(dict(cells=[dict(code=c, name=n, cls=k) for c, n, k, a, g in CELLS], spawn=T.SPAWN,
               font=FONT_ORDER, editor_palette=EDPAL, themes=[n for n, _ in THEMES],
               slot_of={own[s]: s for s in own}, ef=frame_no),
          open(os.path.join(OUT, "tiles.json"), "w"), indent=0)

# what a re-skinning tool needs to know about the pictures (tools/mkskin.py adds where each table is in the ROM)
json.dump(dict(font=FONT_ORDER, labels={LABELS[k]: t for k, t in label_tiles.items()}, ncell=N, cells={n: c for c, n, *_r in CELLS}, cell_tiles=CELL_TILES, ext_tiles=EXT_TILES,
               nframes=len(frames), frames=frame_no, small={n: en_no(t) for n, t in small_tiles.items()},
               hero_pages=HERO_PAGES, hero_spare=[[EN_SPARE[0], 0x3F], [0x70, 0x7F]], creature_tiles=[en_no(i) for i in range(en.size)],
               themes=[dict(name=n, w=b["W"], h=b["H"], bank=r["bank"], addr=r["hi"] << 8, chr_page=r["chr"])
                       for (n, f), b, r in zip(THEMES, bd, theme_rec)],
               brush_page=CHR_BRUSH, brushes=len(EDPAL), alt_pages=[CHR_ALT + 4 * i for i in range(ALT_PAGES)],
               see_through=["COIN"] + [n for c, n, k, a, g in CELLS if k in ("SPRING", "GOAL", "CHECK", "AXE", "CLIMB") or (k == "AIR" and g and n not in ("WINDOW", "WATER_TOP"))],
               nes_rgb=NESPAL),
          open(os.path.join(OUT, "skin_art.json"), "w"))

# ---------------------------------------------------------------- previews, in the console's colours
def rgb_bg(theme):
    p = theme_rec[theme]["pal"]
    return lambda pn, i: NESPAL[p[pn * 4 + i]]
def draw(im, x0, y0, rows, col):
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            c = col(v)
            if c is not None: im.putpixel((x0 + x, y0 + y), c)
col = rgb_bg(0)
names = [c for c in CELLS if c[1] in pic]
im = Image.new("RGB", (16 * 18, ((len(names) + 15) // 16) * 18), (60, 0, 60))
for i, (code, name, *_r) in enumerate(names):
    pn, rows = pic[name]
    # (as the page holds it: with the shared tiles)
    q = [cellpage.tiles[t] for t in cell_tiles[name]]
    got = [[q[(y // 8) * 2 + x // 8][(y % 8) * 8 + x % 8] for x in range(16)] for y in range(16)]
    draw(im, i % 16 * 18 + 1, i // 16 * 18 + 1, got, lambda v, pn=pn: col(pn, v))
im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(os.path.join(OUT, "preview_cells.png"))

def spr_col(pn):
    p = [None] + ([c for c, _ in SPR_PALS[pn]] if pn in SPR_PALS else P2_HERO)
    return lambda v: None if v == 0 else NESPAL[p[v]]
im = Image.new("RGB", (16 * 36, 36 + 54 * 4), (24, 24, 40))
for i, g in enumerate(list(hero_big.values())[:6]): draw(im, i * 18 + 1, 1, g, spr_col(0))
for i, g in enumerate(list(hero_sm.values())[:6]): draw(im, 120 + i * 18 + 1, 17, g, spr_col(0))
for i, g in enumerate(list(hero_big.values())[:6]): draw(im, 240 + i * 18 + 1, 1, g, spr_col(1))
def tile_rows(t): return [list(en.tiles[t][y * 8:y * 8 + 8]) for y in range(8)]
def draw_frame(im, x, y, i):
    f = frames[i]; c = spr_col(f["pal"]); lv = 0; j = i
    while j != 255:
        for q, (dx, dy) in enumerate(((0, 0), (8, 0), (0, 8), (8, 8))): draw(im, x + dx, y - 16 * lv + dy, tile_rows(frames[j]["tiles"][q]), c)
        j = frames[j]["up"]; lv += 1
    if f["wide"] != 255: draw_frame(im, x + 16, y, f["wide"])
x = 1; y = 36 + 36
for n, i in frame_no.items():
    wd = 34 if frames[i]["wide"] != 255 else 18
    if x + wd > im.width: x = 1; y += 54
    draw_frame(im, x, y, i); x += wd
for k, (n, (g, pn)) in enumerate(small.items()): draw(im, 1 + k * 10, 36 + 54 * 4 - 9, g, spr_col(pn))
im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(os.path.join(OUT, "preview_sprites.png"))

for t, ((name, file), b) in enumerate(zip(THEMES, bd)):
    col = rgb_bg(t)
    im = Image.new("RGB", (b["W"] * 16, b["H"] * 16))
    for r, row in enumerate(b["map"]):
        for c, m in enumerate(row):
            for q, (dx, dy) in enumerate(((0, 0), (8, 0), (0, 8), (8, 8))):
                draw(im, c * 16 + dx, r * 16 + dy, b["tiles"][b["metas"][m][q]], lambda v: col(0, v))
    im.save(os.path.join(OUT, "preview_bd_%02d_%s.png" % (t, file)))
