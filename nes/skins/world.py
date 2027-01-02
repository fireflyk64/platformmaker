"""The world of the Sunny skin: blocks, ground, and a backdrop for every theme."""
import numpy as np
from cast import Pic
GOLD, EARTH, SEA = 1, 2, 3             # the blocks' palettes (palette 0 is the backdrop's)
CELL_PALETTES = {GOLD: [0x0F, 0x27, 0x30], EARTH: [0x07, 0x17, 0x2A], SEA: [0x0F, 0x2C, 0x30]}
rng = np.random.default_rng(5)

def full(v=2): p = Pic(16, 16); p.a[:] = v; return p
def frame(p, v=1): p.a[0] = p.a[-1] = v; p.a[:, 0] = p.a[:, -1] = v; return p
def soil(top=False, left=False, right=False, bottom=False):
    p = full(2); p.dots(1, (3, 11), (4, 11), (11, 13), (12, 13), (9, 9), (1, 14), (14, 9), (6, 14))
    if left: p.box(0, 0, 2, 16, 3); p.box(2, 0, 3, 16, 1)
    if right: p.box(14, 0, 16, 16, 3); p.box(13, 0, 14, 16, 1)
    if bottom: p.box(0, 14, 16, 16, 3); p.box(0, 13, 16, 14, 1)
    if top:
        p.box(0, 0, 16, 5, 3)
        for x, h in zip(range(16), (6, 7, 7, 6, 5, 6, 8, 8, 7, 5, 6, 7, 6, 5, 5, 6)): p.box(x, 4, x + 1, h, 3); p.a[h, x] = 1
    return p
def stone():
    p = frame(full(3)); p.box(1, 13, 15, 15, 2); p.box(13, 1, 15, 15, 2); p.box(3, 3, 5, 5, 2); p.box(9, 8, 11, 10, 2); p.dots(2, (5, 9), (10, 4)); return p
def used(): p = frame(full(2)); p.dots(1, (3, 3), (12, 3), (3, 12), (12, 12)); return p
def crate():
    p = frame(full(2)); p.box(1, 1, 15, 2, 3); p.box(1, 5, 15, 6, 1); p.box(1, 10, 15, 11, 1); p.box(1, 6, 15, 7, 3); p.box(1, 11, 15, 12, 3)
    p.dots(1, (3, 3), (12, 3), (3, 8), (12, 8), (3, 13), (12, 13)); return p
def gift():
    p = frame(full(2)); p.box(7, 1, 9, 15, 3); p.box(1, 7, 15, 9, 3); p.ell(5, 5, 2.4, 1.8, 3); p.ell(11, 5, 2.4, 1.8, 3); p.dots(1, (5, 4), (10, 4), (4, 4), (11, 4), (2, 13), (13, 13), (2, 2), (13, 2)); return p
def ice_crate(): p = frame(full(2)); p.box(1, 1, 15, 2, 3); p.box(1, 1, 2, 15, 3); p.box(7, 1, 8, 15, 1); p.box(1, 7, 15, 8, 1); p.box(8, 8, 9, 15, 3); p.box(8, 8, 15, 9, 3); return p
def drum():
    p = Pic(16, 16); p.box(0, 2, 16, 15, 2); p.box(0, 1, 16, 5, 3); p.box(0, 0, 16, 1, 1); p.box(0, 5, 16, 6, 1); p.box(0, 14, 16, 16, 1); p.a[:, 0] = p.a[:, 15] = 1
    for x in range(1, 15): p.a[6 + abs((x % 7) - 3) * 2, x] = 3
    return p
def spring():
    p = Pic(16, 16); p.box(1, 1, 15, 5, 2); p.box(1, 1, 15, 2, 3); p.box(2, 13, 14, 16, 2)
    for y in (6, 8, 10): p.box(4, y, 12, y + 1, 3)
    return p.outline()
def coin(): p = Pic(16, 16); p.ell(8, 8, 4.6, 6.2); p.outline(); p.box(7, 5, 9, 11, 3); p.dots(3, (5, 4), (5, 5), (6, 3)); return p
def leaf(): p = Pic(16, 16); p.box(0, 0, 16, 5, 3); p.box(0, 5, 16, 6, 1); [p.ell(x, 5, 2.4, 3, 3) for x in (3, 8, 13)]; p.box(0, 0, 16, 1, 1); p.box(7, 8, 9, 10, 2); return p
def cloud(): p = Pic(16, 16); p.ell(4, 6, 4.4, 4.6, 3); p.ell(12, 6, 4.4, 4.6, 3); p.ell(8, 4.5, 4, 3.6, 3); p.box(0, 4, 16, 9, 3); p.outline(); p.box(2, 8, 7, 9, 2); p.box(10, 8, 14, 9, 2); return p
def bridge(): p = Pic(16, 16); p.box(0, 0, 16, 7, 2); p.box(0, 1, 16, 2, 3); [p.box(x, 0, x + 1, 7, 1) for x in (3, 7, 11, 15)]; p.box(0, 0, 16, 1, 1); p.box(0, 6, 16, 7, 1); return p
def thorns():
    p = Pic(16, 16)
    for x in (4, 12): p.tri((x - 4, 16), (x, 2), (x + 4, 16), 3); p.tri((x, 16), (x, 3), (x + 4, 16), 2)
    return p.outline()
def wavetop(v=3): p = full(2); p.a[:4] = 0; [p.put((p.x > x) & (p.x < x + 1) & (p.y > 3 + d) & (p.y < 6 + d), v) or p.put((p.x > x) & (p.x < x + 1) & (p.y < 3 + d), 0) for x, d in enumerate((2, 1, 0, 0, 0, 1, 2, 3, 2, 1, 0, 0, 0, 1, 2, 3))]; return p
def lava(): p = full(2); p.dots(3, (3, 4), (4, 4), (10, 10), (11, 10), (12, 11)); p.dots(1, (7, 7), (8, 7), (1, 12)); return p
def vine(): p = Pic(16, 16); p.box(7, 0, 9, 16, 3); p.ell(4, 4, 3, 2, 3); p.ell(12, 12, 3, 2, 3); p.box(7, 0, 8, 16, 1); return p.outline()
def pipe(part):                                                        # sea-glass pipes with a light stripe
    up = np.zeros((32, 32), int); up[:, 2:30] = 2; up[:, 5:8] = 3; up[:, 9:10] = 3; up[:, 2] = up[:, 29] = 1; up[:, 24:29] = np.where((np.add.outer(np.arange(32), np.arange(5)) % 2) == 0, 1, 2)
    up[:14] = 2; up[1:13, 4:8] = 3; up[1:13, 9:10] = 3; up[:14, 0] = up[:14, 31] = 1; up[0] = 1; up[13] = 1; up[14, 2:30] = 1; up[1:13, 26:31] = np.where((np.add.outer(np.arange(12), np.arange(5)) % 2) == 0, 1, 2)
    body = np.zeros((16, 32), int); body[:] = up[16:32]; flip = up[:16][::-1]; side = up.T
    q = {"PIPE_TL": up[:16, :16], "PIPE_TR": up[:16, 16:], "PIPE_L": body[:, :16], "PIPE_R": body[:, 16:], "PIPE_BL": flip[:, :16], "PIPE_BR": flip[:, 16:],
         "HPIPE_LT": side[:16, :16], "HPIPE_LB": side[16:, :16], "HPIPE_T": side[:16, 16:], "HPIPE_B": side[16:, 16:], "HPIPE_RT": side[:16, :16][:, ::-1], "HPIPE_RB": side[16:, :16][:, ::-1]}
    p = Pic(16, 16); p.a = q[part].copy(); return p
def pole(top=False):
    p = Pic(16, 16); p.box(7, 0, 9, 16, 3); p.box(8, 0, 9, 16, 2)
    if top: p.a[:] = 0; p.box(7, 8, 9, 16, 3); p.ell(8, 5, 4.4, 4.4, 2); p.dots(3, (6, 3), (6, 4), (7, 2))
    return p.outline()
def flag(on):
    p = Pic(16, 16); p.box(3, 0, 5, 16, 3); p.box(5, 2, 14, 9, 2 if on else 3); p.outline()
    if on: p.ell(9, 5.5, 2, 2, 3)
    return p
def axe(): p = Pic(16, 16); p.box(7, 3, 9, 15, 2); p.ell(8, 4, 5, 3, 3); return p.outline()         # a big switch: a mallet
def door(top):
    p = frame(full(2)); p.a[:, 1:3] = 3; p.a[:, 13:15] = 3; p.a[:, 3] = p.a[:, 12] = 1
    if top: p.a[1:3] = 3; p.box(3, 3, 13, 4, 1); p.a[0, :] = 1; p.a[15, 4:12] = 2; p.ell(8, 9, 2.4, 2.8, 1); p.ell(8, 9, 1.4, 1.8, 3); p.a[15, 0] = p.a[15, 15] = 1
    else: p.a[0, 4:12] = 2; p.a[0, 1:3] = p.a[0, 13:15] = 3; p.ell(10.5, 5, 1.2, 1.2, 3)
    return p
def cannon(): p = frame(full(2)); p.ell(8, 8, 5.4, 5.4, 1); p.ell(8, 8, 4, 4, 3); p.ell(8, 8, 2.6, 2.6, 1); return p
def castle(): p = full(2); p.a[0] = p.a[8] = 1; p.a[1] = p.a[9] = 3; p.a[:8, 7] = 1; p.a[8:, 15] = 1; return p
def bricks_far(): p = Pic(16, 16); p.a[7] = p.a[15] = 1; p.a[:7, 4] = 1; p.a[8:15, 12] = 1; return p
def battlement(): p = castle(); p.box(0, 0, 4, 6, 0); p.box(12, 0, 16, 6, 0); p.box(4, 0, 12, 1, 1); return p
def fence(): p = Pic(16, 16); [p.box(x, 4, x + 3, 16, 3) or p.dots(3, (x + 1, 3)) for x in (2, 10)]; p.box(0, 7, 16, 9, 3); p.box(0, 12, 16, 14, 3); return p.outline()
def puff(): p = Pic(16, 16); p.ell(8, 12, 7, 5, 3); return p.outline()
def grass(): p = Pic(16, 16); [p.tri((x - 2, 16), (x + d, 16 - h), (x + 2, 16), 3) for x, h, d in ((3, 7, -1), (7, 10, 0), (11, 8, 1), (14, 5, 1))]; return p.outline()
def flower(): p = Pic(16, 16); p.box(7, 9, 9, 16, 2); [p.ell(x, y, 2.3, 2.3, 3) for x, y in ((5, 6), (11, 6), (8, 3.4), (8, 8))]; p.ell(8, 6, 1.6, 1.6, 2); return p.outline()
def net(): p = Pic(16, 16); p.a[((p.x + p.y).astype(int) % 8 == 0) | ((p.x - p.y).astype(int) % 8 == 0)] = 3; return p
def slope(up, upper):                                                   # a gentle hillside, one cell high over two
    p = soil(); y = (p.x / 2 + (0 if upper else 8)) if not up else (8 - p.x / 2 + (0 if upper else 8)); g = p.y - y
    p.put(g < 0, 0); p.put((g >= 0) & (g < 3.4), 3); p.put((g >= 3.4) & (g < 4.4), 1); return p
def toad_top(part):                                                     # wide round platforms: caps of giant toadstools
    w = np.zeros((16, 48), int); y, x = np.mgrid[0:16, 0:48] + .5
    w[((x - 24) / 23) ** 2 + ((y - 13) / 12) ** 2 <= 1] = 2; w[13:] = 0
    for cx, cy, r in ((12, 8, 3), (24, 5, 3.4), (36, 8, 3)): w[np.hypot(x - cx, y - cy) < r] = 3
    p = Pic(48, 16); p.a = w; p.outline(); q = Pic(16, 16); q.a = p.a[:, 16 * part:16 * part + 16].copy(); return q

CELLS = {  # cell: (picture, palette); the cells that shared a picture in the old skin get it too
    "GROUND_TOP": (soil(True), EARTH), "GROUND": (soil(), EARTH), "STONE": (stone(), GOLD), "USED": (used(), GOLD), "SEMI": (leaf(), EARTH), "BRIDGE": (bridge(), GOLD), "SPIKE": (thorns(), GOLD),
    "LAVA_TOP": (wavetop(), GOLD), "LAVA": (lava(), GOLD), "NOTE": (drum(), SEA), "ICE": (full(2).box(0, 0, 16, 2, 3).dots(3, (4, 6), (5, 5), (6, 4), (10, 12), (11, 11)), SEA), "CLOUD": (cloud(), SEA), "SPRING": (spring(), GOLD),
    "VINE": (vine(), EARTH), "COIN": (coin(), GOLD), "BRICK": (crate(), GOLD), "Q_COIN": (gift(), GOLD), "BRICK_BLUE": (ice_crate(), SEA),
    **{n: (pipe(n), SEA) for n in ("PIPE_TL", "PIPE_TR", "PIPE_L", "PIPE_R", "PIPE_BL", "PIPE_BR", "HPIPE_LT", "HPIPE_LB", "HPIPE_T", "HPIPE_B", "HPIPE_RT", "HPIPE_RB")},
    "POLE_TOP": (pole(True), GOLD), "POLE": (pole(), GOLD), "CHECKPOINT": (flag(False), GOLD), "CHECK_ON": (flag(True), GOLD), "AXE": (axe(), GOLD), "DOOR_TOP": (door(True), GOLD), "DOOR_BOT": (door(False), GOLD),
    "CANNON": (cannon(), GOLD), "CASTLE": (castle(), GOLD), "CASTLE_TOP": (battlement(), GOLD), "CASTLE_BG": (bricks_far(), GOLD), "WATER_TOP": (wavetop(), SEA), "CLOUD_DECO": (puff(), SEA), "FENCE": (fence(), GOLD), "GRASS": (grass(), EARTH), "FLOWER_DECO": (flower(), GOLD),
    "T11_4": (soil(True), EARTH), "T11_12": (soil(True), EARTH), "T17_6": (soil(True), EARTH), "T36_19": (soil(), EARTH), "T49_20": (soil(), EARTH), "T32_10": (soil(bottom=True), EARTH), "T36_26": (soil(right=True), EARTH),
    "T11_13": (soil(), EARTH), "T35_30": (net(), GOLD), "T38_16": (slope(False, True), EARTH), "T38_17": (slope(False, True), EARTH), "T39_16": (slope(False, False), EARTH)}
def share(like, *names):                                                # rarer pieces use the drawing of a common one with the same job
    for n in names: CELLS[n] = CELLS[like]
share("ICE", "T43_3", "T21_4", "T27_6", "T1_12", "T1_14"); CELLS["T1_13"] = (full(2).dots(3, (4, 6), (5, 5), (6, 4), (10, 12), (11, 11)), SEA); share("T1_13", "T21_5", "T21_6", "T22_6", "T31_1")
share("CASTLE", "T49_4", "T49_5", "T49_3", "T50_4"); share("SEMI", "T40_12", "T35_12", "T36_12", "T39_12", "T34_11"); share("BRIDGE", "T38_12"); share("CASTLE_BG", "T45_1")
CELLS["T37_11"] = (Pic(16, 16), SEA); share("T37_11", "T37_13", "T38_13", "T35_13", "T36_10", "T39_10", "T36_11")

def apply_cells(s):
    c = s.m["cells"]; r = s.rom; Q = ("tl", "tr", "bl", "br"); look = lambda i: tuple(r[s._table("cells", k, i)] for k in Q + ("pal", "bd"))
    names = {}                                                          # the picture groups, and who leads each
    for n, i in c["names"].items():
        if look(i)[5] == 0: names.setdefault(look(i), []).append(n)
    jobs = []
    for k, ns in names.items():
        mine = [n for n in ns if n in CELLS]
        if mine:
            for n in mine: jobs.append(([m for m in ns if m == n or (n == mine[0] and m not in CELLS)], CELLS[n][0].a, CELLS[n][1]))
        else:                                                           # the old drawing: body and shade change places, black becomes outline where it is solid
            a = np.zeros((16, 16), int)
            for q in range(4):
                d = s._bg_read(k[q])
                for y in range(8):
                    for x in range(8): a[y + 8 * (q // 2), x + 8 * (q % 2)] = (d[y] >> (7 - x) & 1) | (d[8 + y] >> (7 - x) & 1) << 1
            jobs.append((ns, np.array([0, 2, 1 if k[4] != 3 else 3, 3])[a], k[4] & 3))
    for j, (ns, _, _) in enumerate(jobs):                               # blank everything first, so that there is room
        for n in ns:
            for q in Q: r[s._table("cells", q, c["names"][n])] = 0
            r[s._table("cells", "pal", c["names"][n])] = 100 + j
    for ns, a, pal in jobs: s.set_cell(ns[0], a.tolist(), pal)
    for t in s.m["backdrops"]:
        for n, p in CELL_PALETTES.items(): s.set_theme_palette(t["name"], n, p)

def apply_brushes(s, label_file, editor_palette):
    """the little pictures in the editor's status line: they have a page of 64 tiles to themselves (not in skin.json: found by the build's labels)"""
    from skin import tile_bytes
    lab = {p[2].lstrip("."): int(p[1], 16) for p in (l.split() for l in open(label_file)) if len(p) == 3}; at = lambda n: 16 + 0x2000 + lab[n] - 0x8000
    base = 16 + 512 * 1024 + 8 * 1024; tiles = {bytes(16): 0x80}; c = s.m["cells"]
    order = sorted(range(len(editor_palette)), key=lambda i: editor_palette[i] in ("CASTLE_TOP", "FENCE", "GRASS", "CLOUD_DECO", "HPIPE_LT", "T35_30") or editor_palette[i].startswith("T"))
    for i in order:
        n = editor_palette[i]; k = c["names"].get(n); got = [0] * 4; pal = 0
        if k is not None and s.rom[s._table("cells", "bd", k)] == 0:
            want = [s._bg_read(s.rom[s._table("cells", q, k)]) for q in ("tl", "tr", "bl", "br")]
            if len(set(want) - set(tiles)) + len(tiles) <= 64: got = [tiles.setdefault(d, 0x80 + len(tiles)) for d in want]; pal = s.rom[s._table("cells", "pal", k)] & 3
        for q, t in zip(("tl", "tr", "bl", "br"), got): s.rom[at("brush_" + q) + i] = t
        old = s.rom[at("brush_pal") + i]; s.rom[at("brush_pal") + i] = (old & ~0x0C) | pal << 2 if pal else old
    for d, t in tiles.items(): s.rom[base + 16 * (t - 0x80):base + 16 * (t - 0x80) + 16] = d
