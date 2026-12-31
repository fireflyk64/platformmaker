#!/usr/bin/env python3
"""The sound driver inside the cartridge (build/game.nes; run make and tools/sndtest.sh first,
the latter for build/music_expect.json):
  * the title plays its tune; every level of the menu starts the song its music number names
    (src/sound_ids.inc LEVEL_SONGS = tools/level.js MUSIC_NAMES), from the right song bank,
    and the game goes on reading its level bank at $A000 (the NMI puts it back)
  * the song_of table in the ROM, entry by entry; every one of its songs starts in the game
  * every sound effect number plays and ends in the game
  * the stack never comes near the driver's RAM at the bottom of its page

    python3 tools/sndgame.py
"""
import json, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NES = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import emu
from emu import START, SELECT, RIGHT, A, B
import mml2nes as M
import sndfx

BUILD = os.path.join(NES, "build")
LBL = emu.labels()
for m_ in re.finditer(r"^(\w+)\s*=\s*\$([0-9A-Fa-f]+)\b", open(os.path.join(NES, "src", "sound.s")).read(), re.M):
    LBL.setdefault(m_.group(1), int(m_.group(2), 16))
ROM = emu.rom()
EXP = json.load(open(os.path.join(BUILD, "music_expect.json")))
IDS = [s[0] for s in M.SONGS]
BY_MUSIC = {s[1]: s[0] for s in M.SONGS if s[1]}
problems = []


def bad(msg):
    problems.append(msg)
    print("PROBLEM", msg)


n = emu.Nes(ROM)
n.keep_video = False
n.audio = []
r = lambda name, i=0: n.mem[LBL[name] + i]


def run(pad=0, k=1):
    for _ in range(k):
        n.mem[LBL["p_inv"]] = 3          # nothing hurts the player (he can still fall): lives never run out
        n.mem[LBL["lives"]] = 5
        n.frame(pad, 0, 1)


def tap(b, gap=3):
    run(b, 2)
    run(0, gap)


def level(a):
    return float(np.sqrt(np.mean(np.frombuffer(b"".join(a), dtype="<i2").astype(np.float64) ** 2))) if a else 0.0


def listen(k):
    n.audio = []
    run(0, k)
    out = level(n.audio)
    n.audio = []
    return out


# ---- the table in the ROM
at = 16 + 62 * 0x2000 + LBL["song_of"] - 0xC000
table = list(ROM[at:at + len(M.LEVEL_MUSIC)])
want = [IDS.index(BY_MUSIC[m]) + 1 if m in BY_MUSIC else 0xFF for m in M.LEVEL_MUSIC]
if table != want:
    bad(f"song_of in the ROM is {table}, expected {want}")
print(f"song_of: {len(table)} entries, as LEVEL_MUSIC says" if table == want else "song_of differs")

# ---- title
run(0, 40)
if r("snd_active") == 0 or r("snd_bank") != EXP["TITLE"]["bank"]:
    bad(f"title: active {r('snd_active')}, bank {r('snd_bank')}")
if listen(60) < 100:
    bad("title: silent")

# ---- every level of the menu
nfiles = r("nfiles")
seen = {}
def playing():
    """the song the driver plays: the one whose drum table it uses"""
    at = (r("snd_bank"), n.mem[0xF6] | n.mem[0xF7] << 8)
    for sid in IDS:
        if (EXP[sid]["bank"], LBL[f"mus_{sid.lower()}_drums"]) == at:
            return sid
    return None


for i in range(nfiles):
    tap(START)
    got = None
    for k in range(70):                  # the first song the level starts (the player may be lost a moment later)
        run(0, 1)
        if got is None and r("snd_active") and playing() != "TITLE":
            got = playing()
    mus = r("lvl_music")
    name = M.LEVEL_MUSIC[mus] if mus < len(M.LEVEL_MUSIC) else None
    sid = BY_MUSIC.get(name)
    f0 = r("frame")
    loud = listen(30)
    bank, active = EXP[got]["bank"] if got else None, r("snd_active")
    if got != sid:
        bad(f"level {i}: music number {mus} ({name}): plays {got}, expected {sid}")
    if sid is None:
        if name != "NO MUSIC" or r("snd_active"):
            bad(f"level {i}: music number {mus} ({name}) plays something or is unknown")
    else:
        if bank != EXP[sid]["bank"] or active == 0:
            bad(f"level {i}: music {name}: bank {bank} (expected {EXP[sid]['bank']}), active {active}")
        if loud < 100:
            bad(f"level {i}: silent")
    if not 3 <= r("r7_cur") <= 41:
        bad(f"level {i}: the game's bank at $A000 is {r('r7_cur')}")
    if r("frame") == f0 or (r("lvl_w") | r("lvl_w", 1) << 8) == 0:
        bad(f"level {i}: the game does not run")
    for k in range(400):                 # (lost at once in this level? wait until he is back)
        if r("a_state") == 1:
            break
        run(0, 1)
    run(0, 10)
    seen.setdefault(name, []).append(i)
    tap(START)
    tap(SELECT)
    run(0, 40)
    tap(RIGHT)
    run(0, 5)
print(f"{nfiles} levels started; their first sections' music: " + ", ".join(f"{k} x{len(v)}" for k, v in sorted(seen.items(), key=lambda kv: str(kv[0]))))

# ---- every song of the table, started while a level runs; then every sound effect
tap(START)
run(0, 60)
if r("snd_pause") or r("gstate") != 1:
    bad(f"not in a level for the song table test (pause {r('snd_pause')}, gstate {r('gstate')})")
for mus, song in enumerate(table):
    n.mem[LBL["snd_song_req"]] = song
    f0 = r("frame")
    loud = listen(45)
    name = M.LEVEL_MUSIC[mus]
    if song == 0xFF:
        if r("snd_active"):
            bad(f"music {mus} ({name}): the music does not stop")
        continue
    sid = IDS[song - 1]
    if playing() != sid or r("snd_active") == 0 or loud < 100:
        bad(f"music {mus} ({name}) -> {sid}: plays {playing()}, active {r('snd_active')}, level {loud:.0f}, pause {r('snd_pause')}")
    if r("frame") == f0 or not 3 <= r("r7_cur") <= 41:
        bad(f"music {mus} ({name}): the game stopped / bank {r('r7_cur')}")
n.mem[LBL["snd_song_req"]] = 0xFF
run(0, 200)
quiet = listen(30)
for i, (name, src, fn) in enumerate(sndfx.SFX):
    n.mem[LBL["snd_sfx_req"]] = i + 1
    loud = listen(4) + listen(6)
    k = 10
    while any(r("sfx_ptr_hi", c) for c in range(3)) and k < 400:
        run(0, 1)
        k += 1
    if loud < 100 or k >= 400:
        bad(f"sfx {name}: level {loud:.0f}, {k} frames")
    run(0, 20)
print(f"{len(table)} music numbers and {len(sndfx.SFX)} sound effects played in the game (silence between: {quiet:.0f})")

# ---- the stack
low = min(a for a in range(LBL["SND_RAM_END"], 0x200) if n.mem[a] != 0)
print(f"stack: lowest byte ever used ${low:04X} (the driver's RAM ends at ${LBL['SND_RAM_END'] - 1:04X})")
if low < LBL["SND_RAM_END"] + 32:
    bad("the stack comes within 32 bytes of the driver's RAM")
print("\n".join("PROBLEM " + p for p in problems) if problems else "all checks passed")
sys.exit(1 if problems else 0)
