#!/usr/bin/env python3
"""Re-skinning the built cartridge: new pictures, colours, tunes and sound effects written straight into
game.nes, with build/skin.json saying where everything is.  docs/RESKIN.md explains it; tools/skin.ts is the
same thing in TypeScript and gives the same bytes.

    from skin import Skin
    s = Skin(open("build/game.nes", "rb").read(), json.load(open("build/skin.json")))
    s.set_hero("STAND", big_rows, small_rows); s.set_sprite_palette(0, [0x16, 0x27, 0x30]); ...
    open("mine.nes", "wb").write(s.rom)

A picture is a list of rows of colour numbers 0..3 (a string of digits per row will do; '.' is 0).  Colour 0 is
see-through in a sprite and the backdrop's dark tone in a cell.  Always start from the ROM the build made: the
room for new tunes and effects is counted from skin.json, not found in the ROM.
"""
CPU_HZ = 1789773.0
FRAME_HZ = CPU_HZ / (341 * 262 - 0.5) * 3
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# The hero's poses, in the cartridge's order.  A skin need not have them all: a pose it does not give is shown with
# the first of these that it does give (else STAND), and a cycle has as many steps as it gives, one after the other.
HERO_BORROW = {
    "STAND": [], "IDLE": [], "WALK1": [], "WALK2": ["WALK1"], "WALK3": ["WALK1"], "WALK4": ["WALK2", "WALK1"],
    "RUN1": ["WALK1"], "RUN2": ["WALK2", "WALK1"], "RUN3": ["WALK3", "WALK1"], "RUN4": ["WALK4", "WALK2", "WALK1"],
    "JUMP": ["WALK1"], "FALL": ["JUMP", "WALK1"], "SKID": ["WALK1"], "DUCK": [], "THROW": [], "CLIMB1": [], "CLIMB2": ["CLIMB1", "WALK1"],
    "SWIM1": ["JUMP", "WALK1"], "SWIM2": ["SWIM1", "JUMP", "WALK1"], "SWIM3": ["SWIM1", "JUMP", "WALK1"], "SWIM4": ["SWIM2", "SWIM1", "JUMP", "WALK1"],
    "GROW": [], "HURT": [], "WIN": []}
HERO_FRAMES = list(HERO_BORROW)
HERO_CYCLES = ["WALK", "RUN", "SWIM"]
def hero_tables(given, frames=HERO_FRAMES, borrow=HERO_BORROW, cycles=HERO_CYCLES):
    """the poses a skin gives -> (which picture each pose shows, the steps of each cycle)"""
    def steps(c):
        n = 0
        while n < 4 and c + str(n + 1) in given: n += 1
        return n
    pic = [frames.index(next((g for g in [f] + borrow[f] if g in given), "STAND")) for f in frames]
    n = {c: steps(c) for c in cycles}
    return pic, [n[c] or (n["WALK"] if c == "RUN" else 0) or 1 for c in cycles]

def rows_of(pic, w, h):
    rows = [[0 if ch in ". " else int(ch) for ch in r] if isinstance(r, str) else list(r) for r in pic]
    if len(rows) != h or any(len(r) != w for r in rows):
        raise ValueError("picture must be %d x %d, got %d x %d" % (w, h, len(rows[0]) if rows else 0, len(rows)))
    if any(v < 0 or v > 3 for r in rows for v in r): raise ValueError("colour numbers are 0..3")
    return rows

def tile_bytes(rows, x0, y0):
    """the 8x8 tile at (x0, y0) of a picture -> its 16 bytes of CHR"""
    lo = [sum((rows[y0 + y][x0 + x] & 1) << (7 - x) for x in range(8)) for y in range(8)]
    hi = [sum((rows[y0 + y][x0 + x] >> 1) << (7 - x) for x in range(8)) for y in range(8)]
    return bytes(lo + hi)

def note_number(name):
    """'A1' -> 0 ... 'G#7' -> 71 (the driver's period table); the triangle sounds an octave lower"""
    n = NOTE_NAMES.index(name[:-1]) + 12 * (int(name[-1]) + 1) - 33
    if not 0 <= n < 72: raise ValueError("note out of range A1..G#7: " + name)
    return n

class Skin:
    def __init__(self, rom, manifest):
        self.rom, self.m = bytearray(rom), manifest
        if len(rom) != manifest["rom"]["size"]: raise ValueError("this skin.json is not this ROM's")
        self.song_free = [dict(f) for f in manifest["songs"]["free"]]
        self.sfx_free = dict(manifest["sfx"]["free"])
        self.hero_given = {"small": set(), "big": set()}

    def _put(self, at, data): self.rom[at:at + len(data)] = data

    # ------------------------------------------------------------ colours
    def set_sprite_palette(self, n, colours):
        """sprite palette n (0 hero, 1 player 2, 2 and 3 creatures): three console colours ($00-$3F)"""
        self._put(self.m["palettes"]["sprite"] + 4 * n + 1, bytes(colours))
        if n < 2: self.set_hero_colours(n, colours[:2])
    def set_hero_colours(self, player, two, fire=False):
        """the first two colours of player 0 / 1, normally or while he has the fire power"""
        self._put(self.m["palettes"]["hero"] + 4 * player + (2 if fire else 0), bytes(two))
    def set_theme_palette(self, theme, n, colours):
        """background palette n of a theme: 0 = the backdrop's (four colours, the first is the screen's ground
        colour), 1..3 = the cells' (three colours)"""
        at = self.m["palettes"]["theme"] + 16 * self._theme(theme) + 4 * n
        if n == 0:
            for k in range(4): self.rom[at + 4 * k] = colours[0]      # (colour 0 is one colour for all four)
            self.rom[at + 1:at + 4] = bytes(colours[1:4])
        else: self.rom[at + 1:at + 4] = bytes(colours)
    def _theme(self, t):
        return t if isinstance(t, int) else [b["name"] for b in self.m["backdrops"]].index(t)
    def quantize(self, rgba, colours, zero=None):
        """rows of (r, g, b, a) -> a picture: each pixel the nearest of the three console colours given (1..3);
        see-through pixels, and those nearest to the console colour `zero`, become 0"""
        pal = self.m["nes_rgb"]; cands = [(pal[c], i + 1) for i, c in enumerate(colours)] + ([(pal[zero], 0)] if zero is not None else [])
        return [[0 if p[3] < 128 else min(((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2, i) for c, i in cands)[1]
                 for p in row] for row in rgba]

    # ------------------------------------------------------------ sprites
    def _spr_put(self, tile, data):
        """a creature's tile; those in the hero's pages are in every one of these pages"""
        for c in self.m["sprites"]["copies"]:
            if c["first"] <= tile <= c["last"]:
                for o in c["offsets"]: self._put(o + 16 * (tile - c["first"]), data)
                return
        self._put(self._spr(tile), data)
    def _spr(self, tile): return self.m["sprites"]["offset"] + 16 * tile
    def set_hero(self, frame, big=None, small=None):
        """frame: one of HERO_FRAMES.  big is 16 x 32, small 16 x 16; both players use them.  Once STAND has been given
        in a size, the poses not given in that size borrow from those that are (HERO_BORROW)"""
        h = self.m["sprites"]["hero"]; f = h["frames"].index(frame)
        for k, (size, pic, n) in enumerate((("small", small, 2), ("big", big, 4))):
            if pic is None: continue
            rows = rows_of(pic, 16, 8 * n)
            for at in h[size][f]:                          # (once in each player's pages)
                for i in range(2 * n): self._put(at + 16 * i, tile_bytes(rows, 8 * (i % 2), 8 * (i // 2)))
            given = self.hero_given[size]; given.add(frame)
            if "STAND" in given:
                show, steps = hero_tables(given, h["frames"], h["borrow"], h["cycles"])
                self._put(h["show"] + len(show) * k, bytes(show)); self._put(h["steps"] + len(steps) * k, bytes(steps))
    def _table(self, group, key, i): return self.m[group]["tables"][key] + i
    def _blocks(self, name):
        """the 16x16 blocks of a creature's frame: [(column, level above the ground, block number)]"""
        out = []; col = self.m["sprites"]["frames"][name]; c = 0
        while col != 255:
            b, lv = col, 0
            while b != 255:
                out.append((c, lv, b)); b = self.rom[self._table("sprites", "up", b)]; lv += 1
            col = self.rom[self._table("sprites", "wide", col)]; c += 1
        return out
    def sprite_size(self, name):
        b = self._blocks(name)
        return 16 * (1 + max(c for c, _, _ in b)), 16 * (1 + max(lv for _, lv, _ in b))
    def set_sprite(self, name, pic, palette=None):
        """a creature or item frame (skin.json sprites.frames), in the size sprite_size() gives; the picture stands
        on the bottom line.  Where the frame has no block (above a short column) the picture must be empty."""
        w, h = self.sprite_size(name); rows = rows_of(pic, w, h); sp = self.m["sprites"]
        blocks = self._blocks(name)
        keep = {sp["creature_tiles"][0]} | set(sp["small"].values())          # the blank tile and the 8x8 sprites stay
        for c, lv, b in blocks:
            for q in ("tl", "tr", "bl", "br"): self.rom[self._table("sprites", q, b)] = sp["creature_tiles"][0]
        used = {self.rom[self._table("sprites", q, b)] for b in range(sp["count"]) for q in ("tl", "tr", "bl", "br")} | keep
        for c, lv, b in blocks:
            for k, q in enumerate(("tl", "tr", "bl", "br")):
                data = tile_bytes(rows, 16 * c + 8 * (k % 2), h - 16 * (lv + 1) + 8 * (k // 2))
                t = next((t for t in sp["creature_tiles"] if t in used and t not in sp["small"].values()
                          and self.rom[self._spr(t):self._spr(t) + 16] == data), None)
                if t is None:
                    t = next((t for t in sp["creature_tiles"] if t not in used), None)
                    if t is None: raise ValueError("no sprite tile left for " + name)
                    self._spr_put(t, data); used.add(t)
                self.rom[self._table("sprites", q, b)] = t
            if palette is not None: self.rom[self._table("sprites", "pal", b)] = palette
    def set_small(self, name, pic, palette=None):
        """an 8x8 sprite: BALL SPARK HAMMER PLAT BRICKBIT COINSM CURSOR"""
        sp = self.m["sprites"]; self._spr_put(sp["small"][name], tile_bytes(rows_of(pic, 8, 8), 0, 0))
        if palette is not None: self.rom[sp["small_pal"] + list(sp["small"]).index(name)] = palette

    # ------------------------------------------------------------ cells, letters, backdrops
    def _bg_write(self, tile, data):
        c = self.m["cells"]
        if tile < c["own_tiles"]: self._put(c["offset"] + 16 * tile, data)
        else:
            for o in c["shared_offsets"]: self._put(o + 16 * (tile - c["own_tiles"]), data)
    def _bg_read(self, tile):
        c = self.m["cells"]
        o = c["offset"] + 16 * tile if tile < c["own_tiles"] else c["shared_offsets"][0] + 16 * (tile - c["own_tiles"])
        return bytes(self.rom[o:o + 16])
    def set_cell(self, name, pic, palette=None):
        """the 16x16 picture of a level cell (skin.json cells.names).  Cells that show the same picture now (the
        bricks with different things inside, say) change together.  palette: 1..3, or 0 for the backdrop's tones"""
        c = self.m["cells"]; rows = rows_of(pic, 16, 16); Q = ("tl", "tr", "bl", "br")
        look = lambda i: tuple(self.rom[self._table("cells", k, i)] for k in Q + ("pal", "bd"))
        me = c["names"][name]
        group = [i for i in range(c["count"]) if look(i) == look(me)] if look(me)[5] == 0 else [me]
        for i in group:
            for q in Q: self.rom[self._table("cells", q, i)] = 0
            self.rom[self._table("cells", "bd", i)] = 0
            if palette is not None: self.rom[self._table("cells", "pal", i)] = palette
        used = {0} | {self.rom[self._table("cells", q, i)] for i in range(c["count"]) for q in Q
                      if self.rom[self._table("cells", "bd", i)] == 0}
        for k, q in enumerate(Q):
            data = tile_bytes(rows, 8 * (k % 2), 8 * (k // 2))
            t = next((t for t in sorted(used) if self._bg_read(t) == data), None)
            if t is None:
                t = next((t for t in range(c["tiles"]) if t not in used), None)
                if t is None: raise ValueError("no background tile left for " + name)
                self._bg_write(t, data); used.add(t)
            for i in group: self.rom[self._table("cells", q, i)] = t
    def set_glyph(self, ch, pic):
        """a letter of the status bar and menus (skin.json font.chars); 8x8, drawn with colour 3"""
        f = self.m["font"]; self._put(f["offset"] + 16 * f["chars"].index(ch), tile_bytes(rows_of(pic, 8, 8), 0, 0))
    def set_backdrop(self, theme, pic):
        """the picture behind a theme's levels, in the size skin.json gives it (w x h cells of 16x16).  It may have
        at most 96 different 8x8 tiles and 256 different 16x16 pieces."""
        b = self.m["backdrops"][self._theme(theme)]; W, H = b["w"], b["h"]; rows = rows_of(pic, 16 * W, 16 * H)
        tiles, pieces, cells = {}, {}, []
        for y in range(H):
            for x in range(W):
                p = tuple(tiles.setdefault(tile_bytes(rows, 16 * x + 8 * (k % 2), 16 * y + 8 * (k // 2)), len(tiles)) for k in range(4))
                cells.append(pieces.setdefault(p, len(pieces)))
        if len(tiles) > b["tiles"] or len(pieces) > 256:
            raise ValueError("backdrop has %d tiles (of %d) and %d pieces (of 256)" % (len(tiles), b["tiles"], len(pieces)))
        for data, i in tiles.items(): self._put(b["tiles_offset"] + 16 * i, data)
        for p, i in pieces.items():
            for q in range(4): self.rom[b["offset"] + 256 * q + i] = b["first_tile"] + p[q]
        self._put(b["offset"] + 1024, bytes(cells))

    def see_through(self):
        """Call this last, when the cells, backdrops and colours are in.  The console has one layer behind the sprites, so
        the see-through part of a coin shows the screen's one ground colour, not the backdrop: a black box on a grey wall.
        Where a backdrop is mostly another colour, and the coin's palette has an entry to spare (one that only repeats
        the ground colour), that entry becomes the backdrop's commonest colour, and the see-through cells of that
        palette get it behind them; the coins in rooms filled with the dark wall keep the ground colour.  Returns
        {theme: colour} for the themes it changed."""
        c, rom, Q = self.m["cells"], self.rom, ("tl", "tr", "bl", "br")
        T = lambda k, i: rom[self._table("cells", k, i)]
        cells = [i for i in range(c["count"]) if T("bd", i) == 0]; coin = c["names"]["COIN"]
        pixels = lambda d: [(d[y] >> (7 - x) & 1) | (d[8 + y] >> (7 - x) & 1) << 1 for y in range(8) for x in range(8)]
        # for each theme: the colour its backdrop has most of, and for palettes 1..3 the entry to spare (0: none)
        themes = {}
        for t, b in enumerate(self.m["backdrops"]):
            pal = rom[self.m["palettes"]["theme"] + 16 * t:][:16]; seen = [0] * 64; tiles = {}
            for piece in rom[b["offset"] + 1024:b["offset"] + 1024 + b["w"] * b["h"]]:
                for q in range(4):
                    n = rom[b["offset"] + 256 * q + piece]; tiles[n] = tiles.get(n, 0) + 1
            for n, times in tiles.items():
                at = b["tiles_offset"] + 16 * (n - b["first_tile"]) if n >= b["first_tile"] else c["shared_offsets"][t] + 16 * (n - c["own_tiles"]) if n >= c["own_tiles"] else c["offset"] + 16 * n
                for v in pixels(rom[at:at + 16]): seen[pal[v] & 63] += times
            most = max(range(64), key=lambda v: (seen[v], -v))
            spare = [0] + [next((k for k in (1, 2, 3) if pal[4 * p + k] == pal[0]), 0) for p in (1, 2, 3)]
            if most != pal[0] and spare[T("pal", coin) & 3]: themes[t] = (most, spare)
        if not themes: return {}
        kinds = sorted({tuple(s) for _, s in themes.values()})
        # what becomes of a tile's pixels in a cell of palette p: the spare colour was the ground colour, so it is 0 now,
        # and 0 becomes the spare colour if the cell is one to see through
        def turned(d, p, see, kind, on):
            k = kind[p] if p in on else 0
            return [(k if see else 0) if v == 0 else 0 if v == k else v for v in pixels(d)] if k else pixels(d)
        def sorts(see):
            """every tile in use -> {what it becomes, in each kind of theme: the cells' corners that want it so}"""
            on = {T("pal", i) & 3 for i in cells if i in see}; out = {}
            for s in (False, True):                       # (the plain ones first: they keep the tile's number)
                for i in cells:
                    if (i in see) != s: continue
                    for q in Q:
                        t = T(q, i); w = tuple(tuple(turned(self._bg_read(t), T("pal", i) & 3, s, k, on)) for k in kinds)
                        out.setdefault(t, {}).setdefault(w, []).append((q, i))
            return on, out
        def room(out): return c["tiles"] - len(set(out) | {0}) - sum(len(w) - 1 for w in out.values())
        see = {coin}
        while room(sorts(see)[1]) < 0:                    # the coin must have its tiles: let the two most alike be one
            use = sorted({T(q, i) for i in cells for q in Q}); px = {t: pixels(self._bg_read(t)) for t in use}
            d, a, b = min((sum(x != y for x, y in zip(px[a], px[b])), a, b) for a in use for b in use if a < b)
            if d > 4: raise ValueError("no background tiles left for coins with the wall behind them")
            for i in cells:
                for q in Q:
                    if T(q, i) == b: rom[self._table("cells", q, i)] = a
        for n in c["see_through"]:                        # the others as far as the tiles go
            i = c["names"][n]
            if i in cells and i not in see and room(sorts(see | {i})[1]) >= 0: see.add(i)
        on, out = sorts(see); used = set(out) | {0}; become = {}
        for t in sorted(out):
            for n, (w, who) in enumerate(out[t].items()):
                to = t
                if n:
                    to = next(v for v in range(c["tiles"]) if v not in used); used.add(to); self._bg_write(to, self._bg_read(t))
                    for q, i in who: rom[self._table("cells", q, i)] = to
                become[to] = w
        raw = lambda v: tile_bytes([v[y:y + 8] for y in range(0, 64, 8)], 0, 0)
        pages = []
        for t, (most, spare) in themes.items():
            n = kinds.index(tuple(spare)); key = tuple(spare[p] if p in on else 0 for p in (1, 2, 3))
            if key not in pages:
                if len(pages) == len(c["alt"]): raise ValueError("too many kinds of themes")
                alt = c["alt"][len(pages)]; pages.append(key)
                self._put(alt["cells"], rom[c["offset"]:c["offset"] + 16 * c["own_tiles"]])
                for v, w in become.items():
                    if v < c["own_tiles"]: self._put(alt["cells"] + 16 * v, raw(w[n]))
                # the brushes' pictures stand on the status line, which has the ground colour
                br = c["brushes"]; self._put(alt["brushes"], rom[br["offset"]:br["offset"] + 2048]); want = {}
                for i in range(br["count"]):
                    for q in Q: want.setdefault(rom[br["tables"][q] + i], set()).add(rom[br["tables"]["pal"] + i] >> 2 & 3)
                for v, ps in want.items():
                    if v >= 128 and len(ps) == 1:
                        at = 16 * (v - 128); self._put(alt["brushes"] + at, raw(turned(rom[br["offset"] + at:br["offset"] + at + 16], min(ps), False, spare, on)))
            rom[c["page_of_theme"] + t] = c["alt"][pages.index(key)]["page"]
            for v, w in become.items():
                if v >= c["own_tiles"]: self._put(c["shared_offsets"][t] + 16 * (v - c["own_tiles"]), raw(w[n]))
            for p in on:
                if spare[p]: rom[self.m["palettes"]["theme"] + 16 * t + 4 * p + spare[p]] = most
        return {self.m["backdrops"][t]["name"]: most for t, (most, _) in themes.items()}

    # ------------------------------------------------------------ tunes
    def set_song(self, name, song):
        """Replace a tune (skin.json songs.names).  song = dict(bpm=, ticks_per_beat=, loop=, pulse1=, pulse2=,
        triangle=, noise=); a voice is dict(notes=[(note, ticks), ...]) with note 'C4', 'F#3' or 'r' for a rest,
        and for the pulses duty (0..3), envelope [(volume 0..15, frames 1..16), ...] (the last is held), release
        (0 = cut .. 14 = slow), volume (1..15) and gate (frames a note sounds; 0 = all of it).  The noise voice
        has drums={name: (noise register value, envelope)} and its notes name drums."""
        tempo = int(song["bpm"] * song.get("ticks_per_beat", 4) / 60.0 / FRAME_HZ * 65536 + 0.5)
        if not 0 < tempo < 65536: raise ValueError("too fast: at most one tick a frame")
        out = bytearray(12); fix = []                       # fix: (where, label) addresses to fill in
        labels = {}
        def env(e): return bytes((f - 1) << 4 | v for v, f in e) + b"\xff"
        drums = list(song.get("noise", {}).get("drums", {}).items())
        fix.append((2, "drums")); labels["drums"] = len(out)
        for i, (dn, (reg, e)) in enumerate(drums):
            fix.append((len(out) + 1, "env_d%d" % i)); out += bytes([reg, 0, 0, 0])
        for i, (dn, (reg, e)) in enumerate(drums): labels["env_d%d" % i] = len(out); out += env(e)
        for ch, key in enumerate(("pulse1", "pulse2", "triangle", "noise")):
            v = song.get(key)
            if not v: continue
            if ch < 3:
                labels["env%d" % ch] = len(out); out += env(v.get("envelope", [(12, 1)]) if ch < 2 else [(15, 1)])
                labels["ins%d" % ch] = len(out); ctl = 0x30 | v.get("duty", 2) << 6
                fix.append((len(out) + 3, "env%d" % ch))
                out += bytes([ctl, ctl, 255, 0, 0, v.get("release", 6) << 4, 0, 0, 0, 0, 1])
            fix.append((4 + 2 * ch, "ch%d" % ch)); labels["ch%d" % ch] = len(out)
            if ch < 3:
                fix.append((len(out) + 1, "ins%d" % ch)); out += bytes([0x67, 0, 0])            # INST
                out += bytes([0x65, v.get("volume", 15) << 4, 0x62, v.get("gate", 0)])          # VOL, GATE
            labels["loop%d" % ch] = len(out); length = None
            for note, ticks in v["notes"]:
                code = 0x60 if note == "r" else [d for d, _ in drums].index(note) if ch == 3 else note_number(note)
                while ticks > 0:
                    n = min(ticks, 127)
                    if n != length: out.append(0x80 | n); length = n
                    out.append(code); ticks -= n
                    if code != 0x60: code = 0x61                                                # TIE: the note goes on
            if song.get("loop", True): fix.append((len(out) + 1, "loop%d" % ch)); out += bytes([0x6A, 0, 0])   # JUMP
            else: out.append(0x6B)                                                              # END
        out[0:2] = tempo.to_bytes(2, "little")
        slot = next((f for f in self.song_free if f["size"] >= len(out)), None)
        if slot is None: raise ValueError("no room left for the tune " + name)
        for where, label in fix: out[where:where + 2] = (slot["addr"] + labels[label]).to_bytes(2, "little")
        self.rom[slot["offset"]:slot["offset"] + len(out)] = out
        i = self.m["songs"]["names"][name] - 1; t = self.m["songs"]["tables"]
        self.rom[t["bank"] + i], self.rom[t["lo"] + i], self.rom[t["hi"] + i] = slot["bank"], slot["addr"] & 255, slot["addr"] >> 8
        for k in ("addr", "offset"): slot[k] += len(out)
        slot["size"] -= len(out)

    # ------------------------------------------------------------ sound effects
    def set_sfx(self, name, pulse=None, triangle=None, noise=None):
        """Replace a sound effect (skin.json sfx.names).  One entry per frame (1/60 s) for each voice it uses:
        pulse (Hz, volume 0..15, duty 0..2), triangle Hz or None for silence, noise (period 0..15, volume 0..15)"""
        def encode(frames, is_noise):
            b, per, i = bytearray(), None, 0
            while i < len(frames):
                ctl, p = frames[i]
                if p is None: p = per if per is not None else 0
                n = 1
                while i + n < len(frames) and n < 256 and frames[i + n][0] == ctl and (frames[i + n][1] in (p, None) or ctl & 15 == 0): n += 1
                head = ctl | (0x10 if p != per else 0) | (0x20 if n > 1 else 0)
                if head == 0xFF: head, n = head & ~0x20, 1                  # ($FF ends the effect)
                b.append(head)
                if p != per: b += bytes([p]) if is_noise else bytes([p & 255, p >> 8]); per = p
                if n > 1: b.append(n - 1)
                i += n
            return bytes(b) + b"\xff"
        period = lambda hz, div: max(8, min(2047, int(CPU_HZ / (div * hz) + 0.5) - 1))
        voices = [
            pulse and encode([(d << 6 | v, period(hz, 16)) if v else (0, None) for hz, v, d in pulse], False),
            triangle and encode([(15, period(hz, 32)) if hz else (0, None) for hz in triangle], False),
            noise and encode([(v, p) if v else (0, None) for p, v in noise], True)]
        i = self.m["sfx"]["names"][name] - 1; f = self.sfx_free
        for k, data in enumerate(voices):
            at = self.m["sfx"]["table"] + 6 * i + 2 * k
            if not data: self.rom[at:at + 2] = b"\0\0"; continue
            if len(data) > f["size"]: raise ValueError("no room left for the sound effect " + name)
            self.rom[f["offset"]:f["offset"] + len(data)] = data
            self.rom[at:at + 2] = f["addr"].to_bytes(2, "little")
            f["addr"] += len(data); f["offset"] += len(data); f["size"] -= len(data)
