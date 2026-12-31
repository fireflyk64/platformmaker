#!/usr/bin/env python3
"""MML tunes (mario_editor/reskin/music/*.mml) -> 2A03 song data for nes/src/sound.s, and the
sound effects (tools/sndfx.py: ports of mario_editor/mod/reskin/audio/sfx.py) with them.

    python3 tools/mml2nes.py            # writes build/music.inc and src/sound_ids.inc, prints sizes
    python3 tools/mml2nes.py --expect   # also writes build/music_expect.json (what each channel
                                        # should play, in ticks; used by tools/sndcheck.py)

Every tune of the PC game is here. SONGS says which of a tune's soft-synth tracks go to the four
2A03 voices (pulse 1 = tune, pulse 2 = second voice / chords as a fast arpeggio, triangle = bass,
noise = all kit tracks merged). How a voice sounds is worked out from the track's synth patch
(make_inst): pulse duty and duty sweep, the ADSR curve as a volume envelope scaled by the
track's level and each note's velocity, the release time, vibrato (delay, rate, depth), the
bend into a note and the glide between notes; note lengths follow the patch's gate.

Song data lives in its own PRG banks (BANK_SONGS.., mapped at $A000 by the driver); each bank
holds whole songs with the instruments, envelopes, drums and shared bars they use.

Data format (read by sound.s; one byte stream per channel):
    $00-$5F   note (index into the period table; on the noise channel: a drum of the song's drum
              table), lasts the current length
    $60 REST  (a sounding note is released)   $61 TIE (the note goes on for another length)
    $62 GATE n   frames after which the notes that follow are released (0: held to their end)
    $63 CALL addr   $64 RET   $69 CALLN count addr     (one level of subroutines: a shared bar)
    $65 VOL n (note volume 0-15, in the high nibble)   $66 ARP n (chord shape, 0 = none)
    $67 INST addr   $68 TR n (signed semitones)   $6A JUMP addr (loop)   $6B END
    $80-$FF   set the current length to (byte & $7F) ticks
A song header is: tempo (16 bit: ticks per frame * 65536), the address of its drum table, then
four channel addresses (0 = unused).
The triangle and the noise read their events one frame after the pulses (the driver spreads
the work of a bar line over two frames).
Time is counted in ticks; the tick is the coarsest grid of at most 5 frames that holds every
note of the song (swing is put on the grid here: 0.62 becomes 5/8), so tempo stays exact and
bars stay identical.
Every bar is encoded by itself; bars that repeat (also transposed) become subroutines.
"""
import argparse, json, math, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
NES = os.path.dirname(HERE)
MUSIC_DIR = os.environ.get("MML_DIR", os.path.expanduser("~/dev/mario_editor/reskin/music"))
MML_LIB = os.environ.get("MML_LIB", os.path.expanduser("~/dev/mario_editor/mod/reskin/audio"))

CPU_HZ = 1789773.0
FRAME_HZ = CPU_HZ / (341 * 262 - 0.5) * 3      # NTSC: 60.0988 frames a second
NOTE_LO = 33                                   # period table entry 0 = A1 (lowest pulse note)
NOTE_N = 72                                    # ... up to G#7
TRI_SHIFT = 12                                 # the triangle sounds an octave below a pulse
BANK_SONGS = 50                                # first PRG bank of song data
MAX_SONG_BANKS = 12
BANK_SIZE = 0x2000
TRI_ON = 4                                     # the triangle sounds while its envelope is at least this

# ------------------------------------------------------------------------------- drums
# drum: noise register ($400E: bit 7 = short "metallic" mode, low 4 bits = period), envelope
def D(reg, env):
    return dict(reg=reg, env=env)

DRUMS = {
    "k":  D(0x0D, [(13, 1), (10, 1), (7, 1), (4, 1), (2, 1), (0, 1)]),
    "s":  D(0x07, [(12, 1), (10, 1), (8, 1), (6, 2), (4, 2), (3, 2), (2, 2), (1, 2), (0, 1)]),
    "sb": D(0x06, [(7, 1), (6, 1), (5, 2), (4, 2), (3, 2), (2, 3), (1, 3), (0, 1)]),      # brush snare
    "x":  D(0x04, [(9, 1), (4, 1), (1, 1), (0, 1)]),
    "p":  D(0x06, [(11, 1), (4, 1), (9, 1), (6, 1), (4, 2), (2, 2), (0, 1)]),
    "h":  D(0x01, [(5, 1), (2, 1), (0, 1)]),
    "j":  D(0x02, [(3, 1), (1, 1), (0, 1)]),
    "o":  D(0x02, [(6, 2), (5, 2), (4, 3), (3, 3), (2, 4), (1, 4), (0, 1)]),
    "c":  D(0x03, [(10, 2), (8, 3), (7, 4), (6, 5), (5, 6), (4, 8), (3, 10), (2, 12), (1, 14), (0, 1)]),
    "i":  D(0x01, [(4, 1), (3, 1), (2, 2), (1, 3), (0, 1)]),
    "y":  D(0x82, [(7, 1), (5, 2), (4, 3), (3, 4), (2, 6), (1, 8), (0, 1)]),
    "t":  D(0x0C, [(12, 1), (10, 2), (8, 2), (6, 2), (4, 3), (2, 3), (1, 3), (0, 1)]),
    "m":  D(0x0A, [(12, 1), (10, 2), (8, 2), (6, 2), (4, 3), (2, 3), (1, 3), (0, 1)]),
    "u":  D(0x08, [(12, 1), (10, 2), (8, 2), (6, 2), (4, 2), (2, 2), (1, 2), (0, 1)]),
    "w":  D(0x03, [(1, 2), (2, 2), (3, 3), (2, 3), (1, 3), (0, 1)]),
    "z":  D(0x02, [(4, 1), (2, 1), (1, 2), (0, 1)]),
    "g":  D(0x0E, [(10, 3), (9, 5), (8, 7), (7, 9), (6, 11), (5, 13), (4, 15), (3, 15), (2, 15), (1, 15), (0, 1)]),
    "b":  D(0x85, [(9, 1), (4, 1), (1, 1), (0, 1)]),
    "n":  D(0x89, [(7, 1), (3, 1), (6, 1), (2, 1), (5, 1), (1, 2), (3, 1), (1, 2), (0, 1)]),
}
# when two kit tracks hit on the same tick the noise channel plays the first of these
DRUM_PRIORITY = "g c k s sb p t m u x o n b y i h j z w".split()

# ------------------------------------------------------------------------------- song list
def T(track, mode="top", oct=0, only=None):
    """track -> channel: mode top / low (which chord note a one-note voice takes) or arp
    (chords become an arpeggio); oct = octave shift; only = 'mono' / 'chord' takes just the
    single notes / just the chords of a track (splits a piano left hand)"""
    return dict(track=track, mode=mode, oct=oct, only=only)

# id, the MUSIC name of the PC level files (None: not level music), file, pulse 1, pulse 2,
# triangle, kit tracks. Several tracks on one voice: the first listed wins where they overlap.
# Order = SONG_ numbers (the first 21 are as they always were).
SONGS = [
    ("LAND", "LAND", "snd_music_land", [T("lead")], [T("vibes", "arp")], [T("bass")], ["kick", "snare", "ride"]),
    ("CAVE", "CAVE", "snd_music_under", [T("lead")], [T("drip")], [T("ost")], ["drums"]),
    ("CASTLE", "CASTLE", "snd_music_castle", [T("lead")], [T("organ", "arp")], [T("bass")], ["fx", "kick"]),
    ("SWIM", "SWIM", "snd_music_swim", [T("lead")], [T("acc", "arp")], [T("bass")], ["kit"]),
    ("SECRET", "SECRET", "snd_palacemusic", [T("sop")], [T("chime"), T("inner")], [T("pedal")], ["gong"]),
    ("ATHLETIC", "ATHLETIC", "snd_music_athletic", [T("lead")], [T("gtr", "arp")], [T("bass")], ["cym", "drums", "hats"]),
    ("BOSS", "BOSS", "snd_music_boss", [T("lead")], [T("choir", "arp")], [T("bass")], ["gong", "kick", "snare", "cym"]),
    ("GHOST", "GHOST", "snd_music_ghost", [T("voice")], [T("box")], [T("drone")], ["fx"]),
    ("DEAD", None, "snd_dead", [T("lead")], [T("harm", "arp")], [T("bass", "low")], ["drums"]),
    ("FLAG", None, "snd_flagsong", [T("lead")], [T("vibes", "arp"), T("keys", "arp")], [T("bass")], ["brush", "ride"]),
    ("GAMEOVER", None, "snd_gameover", [T("lead")], [T("organ", "arp")], [T("bass")], ["drum"]),
    ("BOSSCLEAR", None, "snd_bossclear", [T("lead")], [T("bell"), T("horns", "arp"), T("choir", "arp")], [T("bass")], ["timp"]),
    ("BONUS", "BONUS", "snd_music_bonus", [T("rh")], [T("lh", "arp", only="chord")], [T("lh", only="mono")], ["bell", "brush"]),
    ("STAR", None, "snd_starman", [T("lead")], [T("arp")], [T("bass")], ["kick", "snare", "hats"]),
    ("SWITCH", None, "snd_switchsong", [T("lead")], [T("stab", "arp")], [T("bass")], ["kick", "snare", "tick"]),
    ("TITLE", None, "snd_titlemusic", [T("lead")], [T("keys", "arp")], [T("bass")], ["gong", "brush", "ride"]),
    ("GRASS", "GRASS", "snd_music_grass", [T("lead")], [T("vibes", "arp")], [T("bass")], ["kick", "rim", "shaker"]),
    ("DESERT", "DESERT", "snd_music_desert", [T("lead")], [T("pluck", "arp")], [T("bass")], ["doum", "shaker"]),
    ("ICE", "ICE", "snd_music_ice", [T("flute")], [T("glass")], [T("bass")], ["kick", "tick"]),
    ("GROUND", "GROUND", "snd_music_ground", [T("lead")], [T("piano", "arp")], [T("bass")], ["kick", "rim", "hats"]),
    ("FINALBOSS", "FINAL BOSS", "snd_music_finalboss", [T("lead")], [T("horn"), T("choir", "arp")], [T("bass")],
     ["gong", "drums", "cym", "hats"]),
    # the rest of the PC game's tunes
    ("BLOCKS", "BLOCKS", "snd_music_blocks", [T("lead")], [T("brass", "arp")], [T("bass")], ["drums", "clock"]),
    ("WATER", "WATER", "snd_music_water", [T("bell")], [T("arp")], [T("bass")], ["gong"]),
    ("FOREST", "FOREST", "snd_music_forest", [T("fiddle")], [T("viol")], [T("drone", "low")], ["drums", "shaker"]),
    ("RAILROAD", "RAILROAD", "snd_music_railroad", [T("harp")], [T("whistle"), T("comp", "arp")], [T("bass")],
     ["kick", "bell", "chug"]),
    ("ROAD", "ROAD", "snd_music_road", [T("lead")], [T("arp")], [T("bass")], ["kick", "snare", "hats"]),
    ("SAFARI", "SAFARI", "snd_music_safari", [T("lead")], [T("balafon")], [T("bass"), T("drone", "low")],
     ["gong", "toms", "shaker"]),
    ("SUBCON", "SUBCON", "snd_music_subcon", [T("bell")], [T("arp")], [T("bass")], ["gong", "shaker"]),
    ("SUBCONCAVE", "SUBCON CAVE", "snd_music_subcon_cave", [T("lead")], [T("drip"), T("arp")], [T("bass")], ["gong", "kick"]),
    ("SUBCONBOSS", "SUBCON BOSS", "snd_music_subcon_boss", [T("lead")], [T("run")], [T("bass")], ["kick", "snare", "hat"]),
    ("TOWER", "TOWER", "snd_music_tower", [T("lead")], [T("harpsi")], [T("bass")], ["timp", "chime", "clock"]),
    ("WINE", "WINE", "snd_music_wine", [T("clar")], [T("tpt"), T("banjo", "arp")], [T("tuba")], ["kick", "brush", "ride"]),
    ("YOSHI", "YOSHI", "snd_music_yoshi", [T("slide")], [T("organ", "arp")], [T("bass")], ["kick", "rim", "shaker"]),
    ("FACTORY", "FACTORY", "snd_music_factory", [T("lead")], [T("anvil"), T("pad", "arp")], [T("bass")], ["kick", "clap", "chain"]),
    ("VOLCANO", "VOLCANO", "snd_music_volcano", [T("lead")], [T("riff", "arp")], [T("bass")], ["kick", "snare", "toms", "hat"]),
    ("HAMMER", "HAMMER BATTLE", "snd_hammerbattle", [T("lead")], [T("stab", "arp")], [T("bass")], ["kick", "snare", "hat"]),
    ("FORT", "FORT", "snd_music_fort", [T("lead")], [T("horns", "arp")], [T("bass")], ["cym", "kick", "snare"]),
    ("AIRSHIP", "AIRSHIP", "snd_music_airship", [T("lead")], [T("arp")], [T("bass")], ["thunder", "kick", "snare", "hat"]),
    ("CIRCUIT", "CIRCUIT", "snd_music_circuit", [T("lead")], [T("seq")], [T("bass")], ["kick", "clap", "hat"]),
    ("CHOCO", "CHOCO", "snd_music_choco", [T("lead")], [T("bubble"), T("keys", "arp")], [T("bass")], ["kick", "snare", "hat"]),
    ("MUSICBOX", "MUSIC BOX", "snd_music_musicbox", [T("bell")], [T("comb")], [T("bass")], ["clock"]),
    ("BEACH", "BEACH", "snd_music_beach", [T("lead")], [T("guitar")], [T("bass")], ["drums", "hat"]),
    ("GIANT", "GIANT", "snd_music_giant", [T("horn")], [T("choir", "arp")], [T("bass")], ["gong", "step", "tom", "chain"]),
    ("SKY", "SKY", "snd_music_sky", [T("bells")], [T("vibes")], [T("bass")], ["perc"]),
    ("PIPE", "PIPE", "snd_music_pipe", [T("melodica")], [T("drip"), T("skank", "arp")], [T("bass")], ["kick", "rim", "hats"]),
    ("DARK", "DARK", "snd_music_dark", [T("eerie")], [T("drone", "arp", oct=1)], [T("sub")], ["gong", "heart"]),
    ("BONUSMUSIC", None, "snd_bonusmusic", [T("box")], [T("comb")], [T("low")], ["tick", "ratchet"]),
]
# The music byte of a level section (tools/level.js has the same list; checked below).
# 0-7 are what they always were; a level saved by the on-console editor has 0-7.
LEVEL_MUSIC = ["LAND", "CAVE", "CASTLE", "SWIM", "SECRET", "ATHLETIC", "BOSS", "GHOST",
               "BLOCKS", "WATER", "FOREST", "RAILROAD", "ROAD", "SAFARI", "SUBCON", "SUBCON CAVE", "SUBCON BOSS",
               "TOWER", "WINE", "YOSHI", "FACTORY", "VOLCANO", "BONUS", "HAMMER BATTLE", "FORT", "AIRSHIP",
               "CIRCUIT", "CHOCO", "MUSIC BOX", "GRASS", "DESERT", "BEACH", "GIANT", "GROUND", "SKY", "ICE",
               "PIPE", "DARK", "FINAL BOSS", "NO MUSIC"]

# ------------------------------------------------------------------------------- commands
REST, TIE, GATE, CALL, RET, VOL, ARP, INST, TR, CALLN, JUMP, END = range(0x60, 0x6C)
CMD_NAMES = "REST TIE GATE CALL RET VOL ARP INST TR CALLN JUMP END".split()
# instrument record (sound.s reads it through a pointer)
INS_FIELDS = "CTL0 CTL1 DUTYF ENV ENVH REL VIBD VIBINC VIBDELAY BEND SLIDE".split()
INS_SIZE = len(INS_FIELDS)


def load_mml():
    sys.path.insert(0, MML_LIB)
    import mml
    return mml


def patch_swing(patch, default):
    m = re.search(r"\bswing=([\d.]+)", patch)
    return float(m.group(1)) if m else default


# the PC synth's patch defaults (mario_editor/mod/reskin/audio/synth.py PARAMS), the ones used here
PATCH = dict(osc="pulse", duty=0.5, dutyto=None, dutyt=0.5, table="organ", ratio=2.0, a=0.005, d=0.15, s=0.7,
             r=0.08, vib=None, bend=0.0, bendt=0.05, lp=0.0, vol=0.7, gate=0.92, mono=0, glide=0.0, uni=1)


def parse_patch(text):
    p = dict(PATCH)
    for tok in text.split():
        if "=" not in tok:
            p["osc"] = tok
            continue
        k, v = tok.split("=", 1)
        if k in ("osc", "table", "kit"):
            p[k] = v
        elif k == "vib":
            p[k] = tuple(float(x) for x in v.split(","))
        else:
            p[k] = float(v)
    return p


# ------------------------------------------------------------------------------- instruments
def duty_class(d):
    """nearest of the 2A03's 12.5 %, 25 %, 50 %"""
    return min((0, 1, 2), key=lambda i: abs((0.125, 0.25, 0.5)[i] - d))


def patch_duty(p):
    """the pulse width that comes closest to the patch's wave: (duty at the start, duty later,
    frames until the change or None)"""
    osc = p["osc"]
    if osc == "pulse":
        d0 = duty_class(p["duty"])
        if p["dutyto"] is not None and duty_class(p["dutyto"]) != d0:
            return d0, duty_class(p["dutyto"]), max(1, int(round(p["dutyt"] * FRAME_HZ / 2)))
        return d0, d0, None
    if osc == "saw":                     # all harmonics: 25 %; a filtered pad: the hollow 50 %
        d = 2 if 0 < p["lp"] < 1300 else 1
    elif osc == "wave":
        d = dict(organ=2, hollow=2, bass=2, eerie=2, reed=1, glass=1, buzz=0).get(p["table"], 2)
    elif osc == "fm":                    # bells are thin and bright, the e-piano round
        d = 0 if p["ratio"] >= 2.5 else 1 if p["ratio"] > 1.2 else 2
    else:                                # sine, tri
        d = 2
    return d, d, None


def patch_weight(p):
    """how loud the patch's wave is next to a square of the same level"""
    return dict(pulse=1.0, saw=0.75, wave=0.8, fm=0.8, sine=0.7, tri=0.8).get(p["osc"], 0.8)


def patch_env(p, level):
    """the patch's attack / decay / sustain curve, one volume a frame -> [(volume, frames)],
    the last one held"""
    A, Dc, S = max(p["a"], 1e-4), max(p["d"], 1e-4), p["s"]
    vols = []
    curve = lambda t: t / A if t < A else S + (1 - S) * math.exp(-(t - A) * 4.6 / Dc)
    for i in range(900):
        t = (i + 0.5) / FRAME_HZ
        e = curve(t)
        if i == 0 and A < 1 / FRAME_HZ:          # the attack's peak is inside the first frame: keep it
            e = max(e, curve(max(A, 0.25 / FRAME_HZ)))
        v = int(round(e * level))
        if S > 0 and t >= A:
            v = max(1, v)
            if abs(e - S) * level < 0.3:
                vols.append(max(1, int(round(S * level))))
                break
        vols.append(v)
        if S <= 0 and t >= A and v == 0:
            break
    env = []
    for v in vols:
        if env and env[-1][0] == v and env[-1][1] < 16:
            env[-1][1] += 1
        else:
            env.append([v, 1])
    while len(env) > 1 and env[-2][0] == env[-1][0]:      # the hold needs no run before it
        env.pop()
    env[-1][1] = 1
    return [tuple(e) for e in env]


def decay_code(ratio):
    """what is left of a pitch offset after a frame -> the driver's 1 (half), 2 (quarter), 3 (three quarters)"""
    return 2 if ratio < 0.36 else 1 if ratio < 0.64 else 3


def make_inst(p, level, kind):
    """the driver's instrument for a patch; level = volume of its loudest moment (1-15)"""
    d0, d1, df = patch_duty(p)
    inst = dict(ctl0=0x30 | d0 << 6, ctl1=0x30 | d1 << 6, dutyf=255 if df is None else min(254, df + 1),
                env=tuple(patch_env(p, 15 if kind == "tri" else level)))
    inst["rel"] = max(0, min(14, int(round(15 * math.exp(-6.9 / (max(p["r"], 1e-3) * FRAME_HZ))))))
    inst["vibd"] = inst["vibinc"] = inst["vibdelay"] = 0
    if p["vib"] and p["vib"][2] > 0:
        delay, rate, depth = p["vib"]
        inst["vibd"] = max(1, min(7, int(round(depth * 16))))                # eighths of half a semitone
        inst["vibinc"] = max(1, min(255, int(round(rate * 256 / FRAME_HZ))))
        inst["vibdelay"] = min(254, int(round((delay + 0.075) * FRAME_HZ)) + 1)   # (the PC fades it in over 0.15 s)
    inst["bend"], code = 0, 1
    if p["bend"]:
        k = 4.6 / (max(p["bendt"], 1e-3) * FRAME_HZ)
        b = -p["bend"] * (1 - math.exp(-k)) / k * 4                         # quarter semitones in the first frame
        if abs(b) >= 0.7:                # the driver has 1, 2, 4, 8 or 16 of them (n = 1..5); bit 7: sharp
            inst["bend"] = max(1, min(5, int(round(math.log2(abs(b)))) + 1)) | (0x80 if b < 0 else 0)
        code = decay_code(math.exp(-k))
    glide = p["mono"] and p["glide"] > 0
    if glide:
        code = decay_code(math.exp(-4.6 / (p["glide"] * FRAME_HZ)))
    inst["slide"] = code | (0x80 if glide else 0)
    return inst


def inst_key(inst):
    return tuple(inst[k] for k in ("ctl0", "ctl1", "dutyf", "env", "rel", "vibd", "vibinc", "vibdelay", "bend", "slide"))


def env_bytes(env):
    b = bytearray()
    for vol, frames in env:
        assert 0 <= vol <= 15 and 1 <= frames <= 16
        b.append((frames - 1) << 4 | vol)
    b.append(0xFF)
    return bytes(b)


class Arps:
    """chord shapes, shared by all songs (they are in the sound bank)"""

    def __init__(self):
        self.shapes = [(1, 0, 0, 0)]

    def id(self, offsets):
        o = list(offsets)
        shape = tuple([len(o) + 1] + o + [0] * (3 - len(o)))
        if shape not in self.shapes:
            self.shapes.append(shape)
        assert len(self.shapes) <= 256, "more than 255 chord shapes"
        return self.shapes.index(shape)


# ------------------------------------------------------------------------------- timing
def pick_grid(mml, song, tracks):
    """ticks per quarter note: the coarsest grid that holds every note start and end. When no
    grid does (swung sixteenths, say) the finest one whose tick is still a frame or more: every
    time is then at most half a frame from where the MML puts it."""
    def fits(tpq, slack):
        for t in tracks:
            sw = patch_swing(song.insts[t], song.meta["swing"])
            seen = {}
            for tick, dur, _, _, _ in song.events[t]:
                for x in (tick, tick + dur):
                    q = mml.swing_warp(x, sw) * tpq / mml.PPQ
                    if abs(q - round(q)) > slack or seen.setdefault(round(q), x) != x:
                        return False
        return True
    frames = lambda tpq: 60.0 * FRAME_HZ / (song.meta["tempo"] * tpq)
    whole = lambda tpq: song.bar_ticks * tpq % mml.PPQ == 0
    for tpq in (1, 2, 3, 4, 6, 8, 12, 16, 24, 48):
        # a tick is at most 5 frames
        if whole(tpq) and frames(tpq) <= 5.05 and fits(tpq, 0.13):
            return tpq
    for tpq in (96, 72, 64, 48, 36, 32, 24, 16, 12):
        if whole(tpq) and frames(tpq) >= 1.0 and fits(tpq, 0.5):
            return tpq
    raise SystemExit("no tick grid fits " + song.meta["title"])


class Timeline:
    """one voice: who sounds on every tick, from several tracks in priority order"""

    def __init__(self, total):
        self.total = total
        self.owner = [None] * total
        self.events = []

    def add(self, on, off, what):
        """later adds lose against earlier ones"""
        ev = dict(what, on=on, off=min(off, self.total))
        self.events.append(ev)
        for t in range(on, ev["off"]):
            if self.owner[t] is None:
                self.owner[t] = ev

    def runs(self):
        """[(on, off, event)]: each event keeps only the stretch that begins at its start"""
        out, t = [], 0
        while t < self.total:
            ev = self.owner[t]
            if ev is None or ev["on"] != t:
                t += 1
                continue
            e = t
            while e < self.total and self.owner[e] is ev:
                e += 1
            out.append((t, e, ev))
            t = e
        return out


def chvol(vel, top, power=1.5, low=1):
    """a note's volume 1-15 next to the loudest velocity of its track"""
    return max(low, min(15, int(round(15 * (vel / float(top)) ** power))))


def build_voice(mml, song, tpq, total, specs, kind, insts, fpt):
    """-> tokens [(tick, len, dict)] covering the whole song: notes and rests, and for the
    checker the notes as [(start tick, end tick, midi pitches or drum letter)]"""
    tl = Timeline(total)
    hits = []
    for spec in specs:
        track = spec if kind == "noise" else spec["track"]
        brush = "kit=brush" in song.insts[track]
        sw = patch_swing(song.insts[track], song.meta["swing"])
        q = lambda x: int(round(mml.swing_warp(x, sw) * tpq / mml.PPQ))
        top = max(e[3] for e in song.events[track])
        for tick, dur, pitches, vel, gate in song.events[track]:
            on, off = q(tick), q(tick + dur)
            if kind == "noise":
                letter = {v: k for k, v in mml.KIT.items()}[pitches[0]]
                if letter == "s" and brush:
                    letter = "sb"
                hits.append(dict(kind="drum", drum=letter, vol=chvol(vel, top, 1.4, 6), on=on, off=on + 1))
                continue
            if spec["only"] == "mono" and len(pitches) > 1 or spec["only"] == "chord" and len(pitches) == 1:
                continue
            ps = [p + 12 * spec["oct"] for p in pitches]
            if spec["mode"] == "top":
                ps = ps[-1:]
            elif spec["mode"] == "low":
                ps = ps[:1]
            elif len(ps) > 4:
                ps = ps[:1] + ps[-3:]
            p = insts[track]["patch"]
            g = 1.0 if gate >= 8 else p["gate"] if gate == 7 else gate / 8.0
            frames = (off - on) * fpt
            tl.add(on, off, dict(kind="note", pitches=ps, inst=insts[track].get("name", "?"), vol=chvol(vel, top),
                                 gate=0 if g >= 0.999 else max(1, int(round(frames * g)))))
    if kind == "noise":
        for e in sorted(hits, key=lambda e: (DRUM_PRIORITY.index(e["drum"]), e["on"])):
            tl.add(e["on"], e["off"], {k: v for k, v in e.items() if k not in ("on", "off")})
    runs = tl.runs()
    toks, expect, at = [], [], 0
    for i, (on, off, ev) in enumerate(runs):
        if ev["kind"] == "drum":                    # a drum rings until the next one
            off = runs[i + 1][0] if i + 1 < len(runs) else total
        if on > at:
            toks.append((at, on - at, dict(kind="rest")))
        toks.append((on, off - on, ev))
        expect.append((on, off, ev["pitches"] if ev["kind"] == "note" else ev["drum"]))
        at = off
    if at < total:
        toks.append((at, total - at, dict(kind="rest")))
    return toks, expect


# ------------------------------------------------------------------------------- bars
def split_bars(toks, bar, nbars, fpt):
    """cut tokens at bar lines (and so that a piece is at most 127 ticks and 250 frames): a cut
    note continues as a TIE. Each piece of a note gets the frames after which it is released
    (0: not in this piece)."""
    piece_max = max(1, min(127, int(250 / fpt)))
    bars = [[] for _ in range(nbars)]
    for tick, ln, ev in toks:
        start, first = tick, True
        while ln > 0:
            b = tick // bar
            piece = min(ln, (b + 1) * bar - tick, piece_max)
            if ev["kind"] == "rest":
                bars[b].append(("r", piece))
            else:
                gate = 0
                if ev["kind"] == "note" and ev["gate"]:
                    left = ev["gate"] - int(round((tick - start) * fpt))
                    if 0 < left < piece * fpt - 0.5:
                        gate = min(255, left)
                bars[b].append(("n" if first else "t", piece, ev, gate))
            first = False
            tick += piece
            ln -= piece
    return bars


class Voice:
    """turns the bars of one channel into operations"""

    def __init__(self, kind, bars, arps, drums):
        self.kind, self.bars, self.arp_table, self.drums = kind, bars, arps, drums
        notes = [t[2] for b in bars for t in b if t[0] == "n"]
        self.insts = sorted({n["inst"] for n in notes}) if kind != "noise" else []
        self.vols = sorted({n["vol"] for n in notes})
        self.arps = kind == "pulse" and any(len(n["pitches"]) > 1 for n in notes)
        self.base = NOTE_LO - (TRI_SHIFT if kind == "tri" else 0)

    def index(self, pitch):
        i = pitch - self.base
        if not 0 <= i < NOTE_N:
            raise SystemExit(f"note {pitch} is outside the {self.kind} range")
        return i

    def bar_ops(self, toks):
        """[(op, args...)] for one bar; it sets every state it needs itself (length, gate; and
        instrument / volume / arpeggio where the voice changes them), so it can be called from
        anywhere"""
        ops, ln, inst, arp, vol, gate = [], None, None, None, None, None
        for t in toks:
            if t[1] != ln:
                ln = t[1]
                ops.append(("len", ln))
            if t[0] == "r":
                ops.append(("rest",))
                continue
            ev = t[2]
            if self.kind != "noise" and t[3] != gate:
                gate = t[3]
                ops.append(("gate", gate))
            if t[0] == "t":
                ops.append(("tie",))
                continue
            if len(self.vols) > 1 and ev["vol"] != vol:
                vol = ev["vol"]
                ops.append(("vol", vol << 4))
            if self.kind == "noise":
                ops.append(("drum", self.drums.index(ev["drum"])))
                continue
            if len(self.insts) > 1 and ev["inst"] != inst:
                inst = ev["inst"]
                ops.append(("inst", inst))
            if self.arps:
                ps = ev["pitches"]
                a = self.arp_table.id([p - ps[0] for p in ps[1:]]) if len(ps) > 1 else 0
                if a != arp:
                    arp = a
                    ops.append(("arp", a))
                for p in ps:
                    self.index(p)
            ops.append(("note", self.index(ev["pitches"][0])))
        return ops

    @staticmethod
    def shape(ops):
        """key for 'the same bar, maybe transposed', and its first note"""
        first = next((o[1] for o in ops if o[0] == "note"), None)
        return tuple(("note", o[1] - first) if o[0] == "note" else o for o in ops), first


def ops_items(ops, tr=0):
    """-> list of byte values and ('addr', label) pairs"""
    out = []
    for o in ops:
        k = o[0]
        if k == "len":
            out.append(0x80 | o[1])
        elif k == "rest":
            out.append(REST)
        elif k == "tie":
            out.append(TIE)
        elif k == "gate":
            out += [GATE, o[1]]
        elif k == "vol":
            out += [VOL, o[1]]
        elif k == "inst":
            out += [INST, ("addr", o[1])]
        elif k == "arp":
            out += [ARP, o[1]]
        elif k in ("note", "drum"):
            v = o[1] - tr
            assert 0 <= v < 0x60
            out.append(v)
    return out


def size_of(items):
    return sum(2 if isinstance(x, tuple) else 1 for x in items)


def byte_lines(items, per=24):
    lines, cur = [], []
    def flush():
        if cur:
            lines.append("    .byte " + ",".join("$%02X" % x for x in cur))
            cur.clear()
    for x in items:
        if isinstance(x, tuple):
            flush()
            lines.append("    .addr " + x[1])
        else:
            cur.append(x)
            if len(cur) == per:
                flush()
    flush()
    return lines


class Pool:
    """bars that are worth a subroutine, shared by every channel of every song of one bank.
    A bar is known by its shape (its operations with the notes relative to the first note); the
    stored copy has the pitch most uses have, other uses call it with a TR in front."""
    TR_MIN = 8                      # smaller bars are not worth calling transposed

    def __init__(self, prefix):
        self.prefix = prefix
        self.runs = defaultdict(list)   # shape -> [(first note, times in a row)]
        self.ops = {}                   # shape -> {first note: ops}
        self.first = {}                 # shape -> first note of the stored copy (only for subs)
        self.label = {}

    @staticmethod
    def sequence(v):
        """the voice's bars as runs: [[shape, first note, times, ops]]"""
        seq = []
        for b in v.bars:
            ops = v.bar_ops(b)
            key, first = Voice.shape(ops)
            if seq and seq[-1][0] == key and seq[-1][1] == first:
                seq[-1][2] += 1
            else:
                seq.append([key, first, 1, ops])
        return seq

    def count(self, voices):
        for v in voices:
            for key, first, n, ops in self.sequence(v):
                self.runs[key].append((first, n))
                self.ops.setdefault(key, {}).setdefault(first, ops)

    def plan(self):
        """decide which shapes become subroutines: when bar + RET + calls cost less than the
        copies they replace"""
        for key, runs in self.runs.items():
            canon = Counter()
            for first, n in runs:
                canon[first] += 1
            first0 = canon.most_common(1)[0][0]
            size = size_of(ops_items(self.ops[key][first0]))
            inline = cost = 0
            for first, n in runs:
                if first == first0:
                    cost += 3 if n == 1 else 4
                    inline += size * n
                elif size >= self.TR_MIN:
                    cost += (3 if n == 1 else 4) + 3        # TR before, and often one after
                    inline += size * n
            if size + 1 + cost < inline:
                self.first[key] = first0

    def calls(self, key, first):
        return key in self.first and (first == self.first[key] or
                                      size_of(ops_items(self.ops[key][self.first[key]])) >= self.TR_MIN)

    def name(self, key):
        if key not in self.label:
            self.label[key] = f"{self.prefix}_bar_{len(self.label)}"
        return self.label[key]

    def emit(self, lines):
        size = 0
        for key, lab in self.label.items():
            items = ops_items(self.ops[key][self.first[key]]) + [RET]
            lines.append(lab + ":")
            lines += byte_lines(items)
            size += size_of(items)
        return size


def emit_voice(v, pool, name, lines, loop):
    """the channel's main stream (labels + data lines); -> its size in bytes"""
    size = 0
    def data(items):
        nonlocal size
        lines.extend(byte_lines(items))
        size += size_of(items)
    lines.append(f"{name}:")
    if len(v.insts) == 1:
        data([INST, ("addr", v.insts[0])])
    if len(v.vols) == 1 and v.vols[0] != 15:
        data([VOL, v.vols[0] << 4])
    lines.append(f"{name}_loop:")
    tr = 0
    for key, first, n, ops in pool.sequence(v):
        if pool.calls(key, first):
            want = 0 if first is None else first - pool.first[key]
            if want != tr:
                tr = want
                data([TR, tr & 0xFF])
            data([CALL, ("addr", pool.name(key))] if n == 1 else [CALLN, n, ("addr", pool.name(key))])
        else:
            if tr:
                tr = 0
                data([TR, 0])
            for _ in range(n):
                data(ops_items(ops))
    if tr:
        data([TR, 0])
    if loop:
        data([JUMP, ("addr", f"{name}_loop")])
    else:
        data([END])
    return size


# ------------------------------------------------------------------------------- main
def note_names():
    names = "C Cs D Ds E F Fs G Gs A As B".split()
    return [(f"NT_{names[m % 12]}{m // 12 - 1}", m - NOTE_LO) for m in range(NOTE_LO, NOTE_LO + NOTE_N)]


def periods():
    return [int(round(CPU_HZ / (16 * 440.0 * 2 ** ((m - 69) / 12.0)))) - 1 for m in range(NOTE_LO, NOTE_LO + NOTE_N)]


def song_insts(song, p1, p2, tri):
    """the instruments of a song: {track: dict(name, patch, inst)}. A pulse track's level is
    its mix level next to the loudest pulse track (which gets the full 15)."""
    weight = {}
    for spec in p1 + p2:
        p = parse_patch(song.insts[spec["track"]])
        top = max(e[3] for e in song.events[spec["track"]])
        w = p["vol"] * patch_weight(p) * (top / 127.0) ** 1.5
        if spec["mode"] == "arp" and any(len(e[2]) > 1 for e in song.events[spec["track"]]):
            w *= 1.3                    # a chord is louder than one of its notes
        weight[spec["track"]] = max(w, weight.get(spec["track"], 0))
    loudest = max(weight.values())
    out = {}
    for kind, specs in (("pulse", p1 + p2), ("tri", tri)):
        for spec in specs:
            t = spec["track"]
            p = parse_patch(song.insts[t])
            level = 15 if kind == "tri" else max(4, min(15, int(round(15 * weight[t] / loudest))))
            out[(kind, t)] = dict(patch=p, inst=make_inst(p, level, kind), level=level)
    return out


def convert(only=None):
    mml = load_mml()
    arps = Arps()
    songs = []
    for sid, music, fname, p1, p2, tri, kit in SONGS:
        if only and sid not in only:
            continue
        s = mml.parse_file(os.path.join(MUSIC_DIR, fname + ".mml"))
        used = [x["track"] for x in p1 + p2 + tri] + kit
        tpq = pick_grid(mml, s, used)
        bar = s.bar_ticks * tpq // mml.PPQ
        total = bar * s.meta["bars"]
        tempo = tpq * s.meta["tempo"] / 60.0 / FRAME_HZ * 65536
        assert tempo < 65536
        tempo = int(round(tempo))
        fpt = 65536.0 / tempo
        insts = song_insts(s, p1, p2, tri)
        drums = []
        hit = {v: k for k, v in mml.KIT.items()}
        for t in kit:
            for e in s.events[t]:
                d = hit[e[2][0]]
                d = "sb" if d == "s" and "kit=brush" in s.insts[t] else d
                if d not in drums:
                    drums.append(d)
        voices, expect = [], {}
        for cname, kind, specs in (("p1", "pulse", p1), ("p2", "pulse", p2), ("tri", "tri", tri), ("noise", "noise", kit)):
            vi = {t: v for (k, t), v in insts.items() if k == kind}
            toks, exp = build_voice(mml, s, tpq, total, specs, kind, vi, fpt) if specs else ([], [])
            v = Voice(kind, split_bars(toks, bar, s.meta["bars"], fpt), arps, drums)
            v.name, v.used = cname, bool(specs) and bool(exp)
            voices.append(v)
            expect[cname] = exp
        songs.append(dict(id=sid, music=music, file=fname, song=s, tpq=tpq, total=total, voices=voices, expect=expect,
                          tempo=tempo, fpt=fpt, loop=s.meta["loop"], insts=insts, drums=drums,
                          specs=dict(p1=p1, p2=p2, tri=tri, kit=kit)))
    return mml, arps, songs


def name_insts(bank_songs, prefix):
    """give the bank's instruments and envelopes their labels: equal ones are stored once"""
    by_key, envs = {}, {}
    for so in bank_songs:
        for v in so["insts"].values():
            key = inst_key(v["inst"])
            if key not in by_key:
                by_key[key] = (f"{prefix}_ins_{len(by_key)}", v["inst"])
            v["name"] = by_key[key][0]
            envs.setdefault(env_bytes(v["inst"]["env"]), f"{prefix}_env_{len(envs)}")
        for d in so["drums"]:
            envs.setdefault(env_bytes(DRUMS[d]["env"]), f"{prefix}_env_{len(envs)}")
    return by_key, envs


def rebuild_voices(mml, so, arps):
    """(the notes carry their instrument's label, which is known once the bank is)"""
    s, sp = so["song"], so["specs"]
    bar = s.bar_ticks * so["tpq"] // mml.PPQ
    for v, (kind, specs) in zip(so["voices"], (("pulse", sp["p1"]), ("pulse", sp["p2"]), ("tri", sp["tri"]), ("noise", sp["kit"]))):
        vi = {t: x for (k, t), x in so["insts"].items() if k == kind}
        toks, _ = build_voice(mml, s, so["tpq"], so["total"], specs, kind, vi, so["fpt"]) if specs else ([], [])
        nv = Voice(kind, split_bars(toks, bar, s.meta["bars"], so["fpt"]), arps, so["drums"])
        v.bars, v.insts, v.vols, v.arps = nv.bars, nv.insts, nv.vols, nv.arps


def emit_bank(mml, bank_songs, n, arps):
    """-> (lines, size) of song bank n"""
    prefix = f"sb{n}"
    by_key, envs = name_insts(bank_songs, prefix)
    pool = Pool(prefix)
    for so in bank_songs:
        rebuild_voices(mml, so, arps)
        pool.count([v for v in so["voices"] if v.used])
    pool.plan()
    lines, size = [f'.segment "SONG{n}"', f"; ======== song bank {n} (PRG bank {BANK_SONGS + n})"], 0
    for so in bank_songs:
        lab = "mus_" + so["id"].lower()
        lines += [f"; ---- {so['id']}: {so['song'].meta['title']} ({so['file']}), tempo {so['song'].meta['tempo']:g}, "
                  f"{so['song'].meta['bars']} bars, {so['tpq']} ticks a quarter note",
                  f"{lab}:", f"    .word {so['tempo']}", f"    .addr {lab}_drums",
                  "    .addr " + ", ".join(f"{lab}_{v.name}" if v.used else "0" for v in so["voices"])]
        sz = 12
        lines.append(f"{lab}_drums:            ; $400E value, envelope")
        for d in so["drums"]:
            lines.append(f"    .byte ${DRUMS[d]['reg']:02X}, <{envs[env_bytes(DRUMS[d]['env'])]}, >{envs[env_bytes(DRUMS[d]['env'])]}, 0    ; {d}")
            sz += 4
        for v in so["voices"]:
            if v.used:
                sz += emit_voice(v, pool, f"{lab}_{v.name}", lines, so["loop"])
        so["size"] = sz
        size += sz
    lines.append("; ---- bars used more than once")
    bars = pool.emit(lines)
    lines.append("; ---- instruments: " + " ".join(INS_FIELDS))
    for key, (lab, inst) in by_key.items():
        e = envs[env_bytes(inst["env"])]
        lines.append(f"{lab}: .byte ${inst['ctl0']:02X},${inst['ctl1']:02X},{inst['dutyf']},<{e},>{e},${inst['rel'] << 4:02X},"
                     f"{inst['vibd']},{inst['vibinc']},{inst['vibdelay']},{inst['bend'] & 0xFF},${inst['slide']:02X}")
    lines.append("; ---- volume envelopes: high nibble = extra frames, low nibble = volume; $FF = hold")
    for b, lab in envs.items():
        lines.append(f"{lab}: .byte " + ",".join("$%02X" % x for x in b))
    extra = bars + INS_SIZE * len(by_key) + sum(len(b) for b in envs)
    lines.append("")
    return lines, size + extra, extra, len(pool.label)


def pack(mml, songs, arps):
    """songs -> banks, as few as hold them (first fit, biggest first); -> [(songs, lines, size, ...)]"""
    for so in songs:                                      # how big is each alone?
        so["alone"] = emit_bank(mml, [so], 0, arps)[1]
    cap = BANK_SIZE
    while True:
        banks = []
        for so in sorted(songs, key=lambda so: -so["alone"]):
            for b in banks:
                if sum(x["alone"] for x in b) + so["alone"] <= cap:
                    b.append(so)
                    break
            else:
                banks.append([so])
        out = []
        for n, b in enumerate(banks):
            b.sort(key=lambda so: [x["id"] for x in songs].index(so["id"]))
            out.append((b,) + emit_bank(mml, b, n, arps))
        if all(o[2] <= BANK_SIZE for o in out):
            break
        cap -= 64
    if len(out) > MAX_SONG_BANKS:
        raise SystemExit(f"the songs need {len(out)} banks, there are {MAX_SONG_BANKS}")
    for n, o in enumerate(out):
        for so in o[0]:
            so["bank"] = n
    return out


def check_level_js():
    """tools/level.js keeps the same list of music names: say so when it does not"""
    path = os.path.join(HERE, "level.js")
    if not os.path.exists(path):
        return
    m = re.search(r"const MUSIC_NAMES = \[(.*?)\];", open(path).read(), re.S)
    if not m:
        print("warning: tools/level.js has no MUSIC_NAMES list to compare with", file=sys.stderr)
        return
    names = re.findall(r'"([^"]*)"', m.group(1))
    if names != LEVEL_MUSIC:
        raise SystemExit("tools/level.js MUSIC_NAMES differs from LEVEL_MUSIC in tools/mml2nes.py")


def write(args):
    import sndfx
    mml, arps, songs = convert(args.songs.split(",") if args.songs else None)
    banks = pack(mml, songs, arps)
    ids = {so["music"]: so["id"] for so in songs if so["music"]}
    if not args.songs:
        check_level_js()
        missing = [m for m in LEVEL_MUSIC if m not in ids and m != "NO MUSIC"]
        assert not missing, missing

    per = periods()
    semi = [max(1, int(round((p + 1) * (2 ** (1 / 24.0) - 1)))) for p in per]
    L = ["; generated by tools/mml2nes.py from mario_editor/reskin/music/*.mml and tools/sndfx.py -- do not edit",
         ".ifndef MUSIC_INC", "MUSIC_INC = 1", ""]
    L += ["; ---- names"]
    L += [f"INS_{n} = {i}" for i, n in enumerate(INS_FIELDS)]
    L += [f"{n} = {i}" for n, i in note_names()]
    L += ["", "; ---- tables (in the sound bank)", f"NUM_SONGS = {len(songs)}", f"SND_SONG_BANKS = {len(banks)}"]
    for what, f in (("bank", lambda so: f"BANK_SONGS + {so['bank']}"), ("lo", lambda so: f"<mus_{so['id'].lower()}"),
                    ("hi", lambda so: f">mus_{so['id'].lower()}")):
        L.append(f"snd_song_{what}:")
        L += ["    .byte " + ", ".join(f(so) for so in songs[i:i + 8]) for i in range(0, len(songs), 8)]
    L.append("; note periods (pulse; the triangle plays the same entry an octave lower)")
    L.append("snd_period_lo: .byte " + ",".join("$%02X" % (p & 255) for p in per))
    L.append("snd_period_hi: .byte " + ",".join("$%02X" % (p >> 8) for p in per))
    L.append("; half a semitone of each note, in period units (vibrato depth, bends)")
    L.append("snd_semi: .byte " + ",".join(str(x) for x in semi))
    L.append("; chord shapes: number of notes, then the semitones of the 2nd, 3rd, 4th above the written note")
    for k, nm in enumerate(("n", "1", "2", "3")):
        L.append(f"snd_arp_{nm}: .byte " + ",".join(str(a[k]) for a in arps.shapes))
    L.append("; note volume (high nibble) x envelope volume (low nibble)")
    vm = [0 if v == 0 or c == 0 else max(1, int(round(v * c / 15.0))) for c in range(16) for v in range(16)]
    L += ["snd_velmul:"] + ["    .byte " + ",".join(str(x) for x in vm[i:i + 16]) for i in range(0, 256, 16)]
    L.append("; release: what is left of a volume (low nibble) after a frame, by the instrument's rate (high nibble)")
    rm = [max(0, min(v - 1, int(round(v * s / 15.0)))) for s in range(16) for v in range(16)]
    L += ["snd_relmul:"] + ["    .byte " + ",".join(str(x) for x in rm[i:i + 16]) for i in range(0, 256, 16)]
    tab_size = 3 * len(songs) + 3 * NOTE_N + 4 * len(arps.shapes) + 512
    fx_lines, fx_size, fx_rows = sndfx.emit()
    L += [""] + fx_lines + [""]
    for b, lines, size, extra, nbars in banks:
        L += lines
    L += ['.segment "SOUND"', ".endif"]
    if not args.songs:
        os.makedirs(os.path.join(NES, "build"), exist_ok=True)
        open(os.path.join(NES, "build", "music.inc"), "w").write("\n".join(L) + "\n")

    I = ["; generated by tools/mml2nes.py -- sound ids for the game (see src/sound.s)",
         ".ifndef SOUND_IDS_INC", "SOUND_IDS_INC = 1",
         f"BANK_SONGS = {BANK_SONGS}         ; first PRG bank of song data ({len(banks)} used, {MAX_SONG_BANKS} kept free)",
         "; write one of these to snd_song_req", "SONG_STOP = $FF"]
    I += [f"SONG_{so['id']:<10}= {i + 1:<3} ; {so['song'].meta['title']} ({so['file']})"
          + ("" if so["loop"] else ", plays once") for i, so in enumerate(songs)]
    I += ["; the song of each music number of a level section (tools/level.js MUSIC_NAMES):"]
    I += [f";   {i:2} {m}" for i, m in enumerate(LEVEL_MUSIC)]
    I += [".macro LEVEL_SONGS"]
    row = ["SONG_" + ids[m] if m in ids else "SONG_STOP" for m in LEVEL_MUSIC]
    I += ["    .byte " + ", ".join(row[i:i + 8]) for i in range(0, len(row), 8)]
    I += [".endmacro", f"NUM_LEVEL_MUSIC = {len(LEVEL_MUSIC)}"]
    I += ["; write one of these to snd_sfx_req"]
    I += [f"SFX_{n:<10} = {i + 1:<3} ; {src}" for i, (n, src, _) in enumerate(sndfx.SFX)]
    I += [f"NUM_SFX = {len(sndfx.SFX)}", ".endif"]
    if not args.songs:
        open(os.path.join(NES, "src", "sound_ids.inc"), "w").write("\n".join(I) + "\n")

    print("%-11s %-22s %4s %5s  %s" % ("song", "file", "bank", "bytes", "ticks/quarter"))
    for so in songs:
        print("%-11s %-22s %4d %5d  %d" % (so["id"], so["file"], BANK_SONGS + so["bank"], so["size"], so["tpq"]))
    for n, (b, lines, size, extra, nbars) in enumerate(banks):
        print(f"bank {BANK_SONGS + n}: {len(b)} songs, {size} of {BANK_SIZE} bytes ({nbars} shared bars, "
              f"{extra} bytes of bars, instruments and envelopes)")
    print("sound bank: tables %d, sound effects %d bytes (+ the driver)" % (tab_size, fx_size))
    for name, frames, size in fx_rows:
        print("  sfx %-11s %3d frames %4d bytes" % (name, frames, size))

    if args.expect and not args.songs:
        out = {}
        for so in songs:
            out[so["id"]] = dict(file=so["file"], loop=so["loop"], frames_per_tick=so["fpt"], ticks=so["total"],
                                 bank=BANK_SONGS + so["bank"], music=so["music"],
                                 channels={c: [list(x) for x in e] for c, e in so["expect"].items()})
        json.dump(out, open(os.path.join(NES, "build", "music_expect.json"), "w"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--songs", help="comma list of song ids: only print their sizes, write nothing")
    ap.add_argument("--expect", action="store_true", help="write build/music_expect.json for the checker")
    write(ap.parse_args())
