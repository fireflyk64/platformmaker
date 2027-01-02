#!/usr/bin/env python3
"""build/skin.json: where the pictures, colours, tunes and sound effects of build/game.nes are, as offsets
into the .nes file.  It is what a re-skinning tool reads (tools/skin.py, tools/skin.ts, docs/RESKIN.md).

Made from build/skin_art.json (tools/art.py: the layout of the pictures), build/game.dbg (ld65: where every
table ended up) and src/sound_ids.inc (the names of the tunes and sound effects).
"""
import hashlib, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "..", "build")
art = json.load(open(os.path.join(B, "skin_art.json")))
rom = open(os.path.join(B, "game.nes"), "rb").read()

segs, syms = {}, {}
for line in open(os.path.join(B, "game.dbg")):
    kind, _, rest = line.strip().partition("\t")
    f = dict(p.split("=", 1) for p in rest.split(",") if "=" in p)
    if kind == "seg" and "ooffs" in f:
        segs[f["id"]] = dict(name=f["name"].strip('"'), start=int(f["start"], 16), size=int(f["size"], 16), at=int(f["ooffs"]))
    elif kind == "sym" and f.get("type") == "lab" and "seg" in f:
        syms.setdefault(f["name"].strip('"'), (f["seg"], int(f["val"], 16)))
def at(name):
    seg, val = syms[name]
    return segs[seg]["at"] + val - segs[seg]["start"]
from skin import HERO_FRAMES, HERO_BORROW, HERO_CYCLES
seg_by_name = {s["name"]: s for s in segs.values()}

HEADER, BANK = 16, 0x2000
chr0 = seg_by_name["CHR"]["at"]
def page(player, n): return chr0 + art["hero_pages"][player][n] * 0x400
ids = open(os.path.join(HERE, "..", "src", "sound_ids.inc")).read()
songs = {m[0]: int(m[1]) for m in re.findall(r"^SONG_(\w+)\s*=\s*(\d+)", ids, re.M)}
sfx = {m[0]: int(m[1]) for m in re.findall(r"^SFX_(\w+)\s*=\s*(\d+)", ids, re.M)}
bank_songs = int(re.search(r"^BANK_SONGS\s*=\s*(\d+)", ids, re.M)[1])

# room for new tunes: what is left of the last song bank in use, then the song banks nothing is in
free = []
for n in range(12):
    s = seg_by_name.get("SONG%d" % n)
    used = s["size"] if s else 0
    if BANK - used >= 64:
        free.append(dict(bank=bank_songs + n, addr=0xA000 + used, offset=HEADER + (bank_songs + n) * BANK + used, size=BANK - used))
snd = seg_by_name["SOUND"]

out = dict(
    format=2,
    rom=dict(size=len(rom), sha1=hashlib.sha1(rom).hexdigest()),
    nes_rgb=art["nes_rgb"],
    font=dict(chars=art["font"], offset=chr0, labels=art["labels"]),
    cells=dict(
        names=art["cells"], count=art["ncell"],
        tables={k: at("cell_" + k) for k in ("tl", "tr", "bl", "br", "pal", "bd")},
        tiles=art["cell_tiles"] + art["ext_tiles"], own_tiles=art["cell_tiles"], offset=chr0 + 2 * 0x400,
        # tiles own_tiles.. of the background are in every backdrop's page, so each is written once per backdrop
        shared_offsets=[chr0 + t["chr_page"] * 0x400 for t in art["themes"]],
        # cells with a see-through part, the coin first, and the other copies of the cells' and the brushes' pages (see_through())
        see_through=art["see_through"], page_of_theme=at("theme_cells"),
        alt=[dict(page=p, cells=chr0 + p * 0x400, brushes=chr0 + (p + 2) * 0x400) for p in art["alt_pages"]],
        brushes=dict(count=art["brushes"], offset=chr0 + art["brush_page"] * 0x400, tables={k: at("brush_" + k) for k in ("tl", "tr", "bl", "br", "pal")})),
    sprites=dict(
        offset=chr0 + 4 * 0x400,
        # small, big: where each pose's tiles begin (4 or 8 in a row), once for player 1's pages and once for player 2's;
        # show: which picture each pose shows (the small hero's poses, then the big one's), steps: of each cycle
        hero=dict(frames=HERO_FRAMES, borrow=HERO_BORROW, cycles=HERO_CYCLES, show=at("hero_pic"), steps=at("hero_n"),
                  small=[[page(0, f // 2) + 192 * (f % 2), page(1, f // 4) + 192 * (f % 4)] for f in range(len(HERO_FRAMES))],
                  big=[[page(0, f // 2) + 192 * (f % 2) + 64, page(1, f // 4) + 192 * (f % 4) + 64] for f in range(len(HERO_FRAMES))]),
        # the creatures' tiles that lie in the hero's pages are in all of them
        copies=[dict(first=a, last=b, offsets=[chr0 + p * 0x400 + 16 * (a & 63) for p in art["hero_pages"][k]]) for k, (a, b) in enumerate(art["hero_spare"])],
        frames=art["frames"], count=art["nframes"],
        tables={k: at("ef_" + k) for k in ("tl", "tr", "bl", "br", "up", "wide", "pal")},
        small=art["small"], small_pal=at("st_pal"),
        creature_tiles=art["creature_tiles"]),
    palettes=dict(sprite=at("sprite_pal"), hero=at("hero_cols"), theme=at("theme_pal")),
    backdrops=[dict(name=t["name"], w=t["w"], h=t["h"], offset=HEADER + t["bank"] * BANK + t["addr"] - 0xA000,
                    tiles_offset=chr0 + t["chr_page"] * 0x400 + art["ext_tiles"] * 16, tiles=128 - art["ext_tiles"],
                    first_tile=128 + art["ext_tiles"]) for t in art["themes"]],
    songs=dict(names=songs, tables=dict(bank=at("snd_song_bank"), lo=at("snd_song_lo"), hi=at("snd_song_hi")), free=free),
    sfx=dict(names=sfx, table=at("sfx_table"),
             free=dict(addr=snd["start"] + snd["size"], offset=snd["at"] + snd["size"], size=BANK - snd["size"])),
)
json.dump(out, open(os.path.join(B, "skin.json"), "w"), indent=1)
print("skin.json: %d cells, %d sprite frames, %d backdrops, %d tunes (%d bytes free for new ones), %d sound effects (%d bytes free)"
      % (len(art["cells"]), len(art["frames"]), len(art["themes"]), len(songs), sum(f["size"] for f in free), len(sfx), BANK - snd["size"]))
