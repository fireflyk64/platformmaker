#!/usr/bin/env python3
"""The sound effects: the PC game's recipes (mario_editor/mod/reskin/audio/sfx.py) played on
pulse 2, the triangle and the noise channel of the 2A03.

Each recipe below is the PC recipe written again with the same building blocks (T = a tone
gliding f0 -> f1 Hz, seq, mix, at, rep, echo, the filters), which here do not make samples but
a list of layers: for every frame the pitch, level and pulse width of each tone. render() then
gives every frame of each of the three channels the loudest layer it can play:
    pulse 2    pulse, saw, wavetable and FM tones (two about equally loud ones take turns)
    triangle   triangle and sine tones, when they are the body of the effect (at least as
               loud as its pulse tones; the triangle has no volume: it sounds while the tone
               is above an eighth of its peak)
    noise      noise tones: the shift clock becomes the nearest of the 16 noise periods,
               bits=7 the short "metallic" mode
What the 2A03 can not do is left out or only hinted at: the filters (lp / hp / bp only move the
noise clock and the level), the vowel formants of the voice clips, FM bells (a thin pulse),
echo (repeats, where the channel is free), layers that would need a second pulse or a volume
on the triangle.

Data (read by sound.s), one stream per channel, one record a frame:
    byte     DD h p VVVV   duty, volume (triangle: 0 = off), h = a hold count follows,
                           p = a period follows (2 bytes; noise: 1 byte, the $400E value)
    $FF      end
"""
import math, random

CPU_HZ = 1789773.0
FRAME_HZ = CPU_HZ / (341 * 262 - 0.5) * 3
NOISE_PERIODS = [4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068]
PEAK = 14                       # volume of an effect's loudest moment
rng = random.Random(7)


def midi_hz(n):
    return 440.0 * 2 ** ((n - 69) / 12.0)


class Layer:
    def __init__(self, kind, dur, f, amp, duty=None, short=False):
        self.kind, self.start, self.dur, self.f, self.amp, self.duty, self.short = kind, 0.0, dur, f, amp, duty, short
        self.gain, self.clock_max = 1.0, None

    def copy(self):
        c = Layer(self.kind, self.dur, self.f, self.amp, self.duty, self.short)
        c.start, c.gain, c.clock_max = self.start, self.gain, self.clock_max
        return c


class Sound:
    """layers and a length; x * 0.5 scales the level"""

    def __init__(self, layers, dur):
        self.layers, self.dur = layers, dur

    def __mul__(self, k):
        out = Sound([l.copy() for l in self.layers], self.dur)
        for l in out.layers:
            l.gain *= k
        return out

    def shifted(self, t):
        out = Sound([l.copy() for l in self.layers], self.dur + t)
        for l in out.layers:
            l.start += t
        return out


def tone(kind, dur, f, amp, duty=None, short=False):
    return Sound([Layer(kind, dur, f, amp, duty, short)], dur)


def T(dur, f0, f1=None, osc="pulse", duty=0.5, dutyto=None, vol=1.0, a=0.002, decay=None, release=0.01,
      curve="exp", vib=None, trem=None, bits=15, steps=0, table="organ", ratio=2.0, index=2.0, idecay=0.3):
    """the PC recipe's tone: dur seconds gliding f0 -> f1 Hz (the same curves and envelope)"""
    f1 = f0 if f1 is None else f1

    def f(t):
        x = f0 * (f1 / f0) ** (t / dur) if curve == "exp" else f0 + (f1 - f0) * (t / dur)
        if vib:
            x *= 2 ** (vib[1] * math.sin(2 * math.pi * vib[0] * t) / 12)
        return x

    def amp(t):
        e = min(1.0, t / max(a, 1e-4))
        if decay:
            e *= math.exp(-t * 4.6 / decay)
        if release and dur > release and t > dur - release:
            e *= (dur - t) / release
        if trem:
            e *= 1 - trem[1] * (0.5 + 0.5 * math.sin(2 * math.pi * trem[0] * t))
        if steps:
            e = round(e * steps) / steps
        return e * vol

    if osc == "noise":
        return tone("noise", dur, f, amp, short=bits == 7)
    if osc in ("tri", "sine"):
        return tone("tri", dur, f, amp)
    if osc == "pulse":
        d = (lambda t: duty + (dutyto - duty) * min(1.0, t / dur)) if dutyto is not None else (lambda t: duty)
    elif osc == "fm":
        d = (lambda t: 0.125) if ratio >= 2.5 else (lambda t: 0.25) if ratio > 1.2 else (lambda t: 0.5)
    else:                                   # saw, wave
        d = lambda t: 0.25
    return tone("pulse", dur, f, amp, d)


def S(dur):
    return Sound([], dur)


def seq(*xs):
    out, t = [], 0.0
    for x in xs:
        out += x.shifted(t).layers
        t += x.dur
    return Sound(out, t)


def mix(*xs):
    return Sound([l for x in xs for l in x.layers], max(x.dur for x in xs))


def at(x, t):
    return x.shifted(t)


def rep(x, n, gap, decay=1.0):
    return mix(*[at(x * decay ** k, k * gap) for k in range(n)])


def echo(x, delay, fb=0.35, n=4):
    return rep(x, n + 1, delay, fb)


def _filtered(x, clock_max, gain):
    out = Sound([l.copy() for l in x.layers], x.dur)
    for l in out.layers:
        if l.kind == "noise":
            l.gain *= gain
            if clock_max:
                l.clock_max = min(clock_max, l.clock_max or 1e9)
    return out


def lp(x, hz, order=2):         # a darker noise: a slower clock
    return _filtered(x, 2.5 * hz, 0.85)


def hp(x, hz, order=2):
    return _filtered(x, None, 0.8)


def bp(x, lo, hi, order=2):
    return _filtered(x, 2.0 * hi, 0.8)


def vowel(x, v, mix_dry=0.15):  # (formants: not on a 2A03)
    return x


def fade_out(x, sec=0.02):
    return x


def notes(names):
    base = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
    out = []
    for nm in names.split():
        k, i = base[nm[0]], 1
        while i < len(nm) and nm[i] in "#+-":
            k += 1 if nm[i] in "#+" else -1
            i += 1
        out.append(midi_hz(12 * (int(nm[i:]) + 1) + k))
    return out


def arp(names, step, osc="pulse", duty=0.25, last=None, vol=1.0, decay=None, vib=None, **kw):
    fs = notes(names)
    parts = []
    for i, f in enumerate(fs):
        d = (last or step) if i == len(fs) - 1 else step
        parts.append(T(d, f, osc=osc, duty=duty, vol=vol, decay=decay or (d if i == len(fs) - 1 else None),
                       vib=vib if i == len(fs) - 1 else None, **kw))
    return seq(*parts)


# ------------------------------------------------------------------------------- the recipes
# (the PC recipe of the same name, line for line where the blocks allow)
def snd_jump():        # thin quick rise (the triangle body is BIGJUMP's)
    return T(0.2, 240, 720, osc="pulse", duty=0.125, dutyto=0.25, decay=0.2)

def snd_jump_body():   # the same with its triangle body, at full weight (the PC mixes it in at half)
    return mix(T(0.2, 240, 720, osc="pulse", duty=0.125, dutyto=0.25, decay=0.2), T(0.14, 180, 420, osc="tri", decay=0.12))

def snd_coin():        # short tick, then a bright fifth that rings
    return seq(T(0.035, 1175, osc="pulse", duty=0.25, decay=0.05), T(0.24, 1760, osc="pulse", duty=0.25, decay=0.18)) * 0.8

def snd_bump():        # head hits a solid block
    return mix(T(0.12, 170, 90, osc="tri", decay=0.1), T(0.02, 5000, osc="noise", decay=0.015) * 0.4)

def snd_break():       # brick bursts, rubble rattles down
    burst = mix(T(0.12, 9000, 2000, osc="noise", decay=0.1), T(0.1, 140, 60, osc="tri", decay=0.08) * 0.6)
    bits = mix(*[at(hp(T(0.04, rng.uniform(4000, 12000), osc="noise", bits=7, decay=0.03), 800) * (0.5 - 0.06 * i),
                    0.1 + i * rng.uniform(0.045, 0.07)) for i in range(7)])
    return mix(burst, bits)

def snd_stomp():       # squash
    return mix(T(0.16, 260, 70, osc="tri", decay=0.14), T(0.03, 9000, osc="noise", decay=0.02) * 0.4,
               at(T(0.12, 520, 300, osc="pulse", duty=0.25, decay=0.1) * 0.4, 0.02))

def snd_stomp2():      # bouncy squash
    return mix(T(0.25, 330, 120, osc="pulse", duty=0.5, decay=0.22, vib=(18, 1.0)), T(0.06, 140, 60, osc="sine", decay=0.05))

def kick(k):
    def make():
        f = 180 * 2 ** ((k - 1) * 2 / 12)
        return mix(T(0.09, f * 2, f, osc="pulse", duty=0.5, decay=0.07),
                   hp(T(0.04, 22000, osc="noise", decay=0.03), 1500) * 0.5,
                   T(0.09, 120, 60, osc="sine", decay=0.07) * 0.6)
    return make

def snd_powerup():     # whole-tone climb, shimmering top
    a = arp("c5 d5 e5 f#5 g#5 a#5 c6 d6 e6", 0.05, duty=0.125, last=0.35, vib=(9, 0.3))
    return mix(a, T(0.85, 65.4, 130.8, osc="tri", decay=0.8) * 0.4)

def snd_sprout():      # an item rises out of the block
    return T(0.48, 260, 780, osc="pulse", duty=0.25, a=0.02, decay=0.5, trem=(24, 0.5))

def snd_hurt():        # buzzy drop + crunch
    return mix(T(0.3, 700, 140, osc="pulse", duty=0.5, decay=0.3, vib=(30, 0.5)), T(0.08, 6000, 800, osc="noise", decay=0.07) * 0.6)

def snd_fireball():
    return mix(T(0.13, 1200, 300, osc="pulse", duty=0.25, decay=0.1) * 0.6, T(0.13, 16000, 3000, osc="noise", decay=0.1) * 0.6)

def snd_1up():         # the game's minor-major motif, quick
    return arp("d5 f5 a5 c#6 d6", 0.06, duty=0.25, last=0.2)

def snd_3up():
    return seq(arp("d5 f5 a5 c#6 d6", 0.05, duty=0.25, last=0.1), S(0.05), arp("f5 a5 c6 e6 f6", 0.05, duty=0.25, last=0.1),
               S(0.05), arp("a5 c#6 e6 g#6 a6", 0.05, duty=0.25, last=0.5, vib=(6, 0.15)))

def snd_warp():        # down the pipe: three falling wobbles
    w = T(0.2, 520, 260, osc="pulse", duty=0.25, decay=0.2)
    return seq(w, T(0.2, 390, 195, osc="pulse", duty=0.25, decay=0.2), T(0.3, 290, 130, osc="pulse", duty=0.25, decay=0.3))

def snd_flagpole():    # sliding down the goal pole: falling stepped arpeggio
    steps = [1400 * (280 / 1400.0) ** (i / 23.0) for i in range(24)]
    return tone("pulse", 1.2, lambda t: steps[min(23, int(t / 0.05))], lambda t: math.exp(-t * 1.2) * 0.8, lambda t: 0.25)

def snd_pause():       # two stepped notes down a fourth
    return seq(T(0.09, 1175, osc="pulse", duty=0.5, steps=8, decay=0.25), T(0.4, 880, osc="pulse", duty=0.5, steps=8, decay=0.3))

def snd_move():        # cursor tick
    return T(0.05, 1318, osc="pulse", duty=0.5, decay=0.04)

def snd_pickup():
    return seq(T(0.06, 520, 700, osc="pulse", duty=0.5, decay=0.08), T(0.18, 780, 1040, osc="pulse", duty=0.5, decay=0.14))

def snd_pop():         # plop
    return T(0.2, 900, 180, osc="sine", decay=0.15)

def snd_correct():     # two bright steps up a fifth
    return seq(T(0.07, 1046, osc="pulse", duty=0.25, decay=0.2), T(0.3, 1568, osc="pulse", duty=0.25, decay=0.22))

def snd_wrong():       # buzzer
    return mix(T(0.26, 110, osc="pulse", duty=0.5, release=0.03), T(0.26, 116.5, osc="pulse", duty=0.25, release=0.03)) * 0.6

def snd_spring():      # boing
    return tone("tri", 0.65, lambda t: 220 * 2 ** (0.9 * math.sin(2 * math.pi * 9 * t) * math.exp(-t * 5) + t),
                lambda t: math.exp(-t * 5))

def snd_door():        # old door creaks, latch clicks
    creak = tone("pulse", 0.85, lambda t: 210 + 45 * math.sin(2 * math.pi * 1.3 * t) + 25 * math.sin(2 * math.pi * 7.1 * t),
                 lambda t: min(1.0, t / 0.1) * min(1.0, (0.85 - t) / 0.15) * (0.6 + 0.4 * (math.sin(2 * math.pi * 11 * t) > 0)),
                 lambda t: 0.125)
    latch = mix(T(0.03, 2400, 1200, osc="pulse", duty=0.25, decay=0.02), T(0.05, 160, 80, osc="tri", decay=0.04))
    return seq(creak * 0.7, S(0.05), latch)

def snd_swim():        # stroke: bubbly bloop
    return mix(lp(T(0.25, 3000, 800, osc="noise", a=0.03, decay=0.2), 1800) * 0.5, T(0.2, 300, 650, osc="sine", decay=0.18, vib=(25, 1.5)) * 0.6)

def snd_thwomp():      # heavy idol slams down
    return mix(T(0.4, 110, 38, osc="sine", decay=0.35), lp(T(0.35, 5000, 800, osc="noise", decay=0.25), 3000) * 0.8,
               T(0.15, 75, 40, osc="tri", decay=0.12) * 0.6)

def snd_explode():
    return mix(T(0.75, 7000, 500, osc="noise", decay=0.6), T(0.5, 110, 35, osc="sine", decay=0.4) * 0.9)

def snd_flames():      # fire breath roar
    return lp(T(0.85, 9000, 2500, osc="noise", a=0.06, decay=0.8, trem=(17, 0.2)), 3500)

def snd_skid():
    return bp(T(0.11, 40000, osc="noise", decay=0.1, trem=(60, 0.6)), 2500, 7000)

def snd_crumble():     # platform crumbles: falling grit
    return mix(*[at(T(0.05, 7000 - 600 * i, osc="noise", decay=0.04) * (1 - 0.08 * i), i * 0.035) for i in range(9)])

def snd_throw():
    return bp(T(0.25, 6000, 26000, osc="noise", a=0.05, decay=0.2), 1200, 8000)

def snd_enterstage():  # minor arpeggio up into a held minor-major note
    a = arp("d4 f4 a4 d5 c#6", 0.075, duty=0.125, last=0.65, vib=(5.5, 0.15))
    return mix(echo(a, 0.16, 0.3, 3) * 0.8, at(T(0.6, 73.4, osc="tri", decay=0.5), 0.3) * 0.5)

def snd_bowserfall():  # the great one falls: long dive, rumble (the gong is the noise channel's too)
    dive = T(1.6, 900, 70, osc="pulse", duty=0.5, decay=1.6, vib=(7, 0.6)) * 0.7
    rumble = at(lp(T(1.6, 2000, 300, osc="noise", a=0.05, decay=1.4), 900) * 0.9, 1.4)
    return mix(dive, rumble)

def snd_podoboo():     # lava bubble pops up
    return T(0.2, 180, 520, osc="sine", decay=0.18, vib=(30, 0.6))

def snd_boo():         # ghostly woo
    return T(0.42, 520, 390, osc="wave", table="eerie", a=0.08, decay=0.4, vib=(4.5, 0.9))

def snd_acecoin():     # large coin: double bell
    b = lambda f: T(0.35, f, osc="fm", ratio=3.5, index=2.0, idecay=0.08, decay=0.3)
    return mix(b(1760), at(b(2637), 0.08)) * 0.6

def snd_message():     # typewriter key + carriage bell
    key = mix(T(0.02, 1800, 900, osc="pulse", duty=0.5, decay=0.015), hp(T(0.03, 30000, osc="noise", decay=0.02), 2000) * 0.6)
    bell = T(0.6, 2093, osc="fm", ratio=2.76, index=1.4, idecay=0.15, decay=0.5) * 0.5
    return mix(key, at(key * 0.7, 0.07), at(bell, 0.14))


# name, the PC sound it is, recipe.  Order = SFX_ numbers (1-18 are what the game always had).
SFX = [
    ("JUMP", "snd_jump (pulse layer)", snd_jump),
    ("BIGJUMP", "snd_jump (with its triangle body)", snd_jump_body),
    ("COIN", "snd_coin", snd_coin),
    ("BUMP", "snd_bump", snd_bump),
    ("BREAK", "snd_break", snd_break),
    ("STOMP", "snd_stomp", snd_stomp),
    ("KICK", "snd_kick", kick(1)),
    ("POWERUP", "snd_powerup", snd_powerup),
    ("APPEAR", "snd_sprout", snd_sprout),
    ("HURT", "snd_hurt", snd_hurt),
    ("FIREBALL", "snd_fireball", snd_fireball),
    ("ONEUP", "snd_1up", snd_1up),
    ("PIPE", "snd_warp", snd_warp),
    ("FLAG", "snd_flagpole", snd_flagpole),
    ("PAUSE", "snd_pause", snd_pause),
    ("CURSOR", "snd_move", snd_move),
    ("PLACE", "snd_pickup", snd_pickup),
    ("ERASE", "snd_pop", snd_pop),
    # new
    ("SPRING", "snd_spring", snd_spring),
    ("DOOR", "snd_door", snd_door),
    ("SWIM", "snd_swim", snd_swim),
    ("CHECKPOINT", "snd_correct", snd_correct),
    ("WRONG", "snd_wrong", snd_wrong),
    ("KICK2", "snd_kick2", kick(2)),
    ("KICK3", "snd_kick3", kick(3)),
    ("KICK4", "snd_kick4", kick(4)),
    ("THWOMP", "snd_thwomp", snd_thwomp),
    ("BOSSHIT", "snd_stomp2", snd_stomp2),
    ("BOSSFALL", "snd_bowserfall", snd_bowserfall),
    ("EXPLODE", "snd_explode", snd_explode),
    ("FLAMES", "snd_flames", snd_flames),
    ("SKID", "snd_skid", snd_skid),
    ("CRUMBLE", "snd_crumble", snd_crumble),
    ("THROW", "snd_throw", snd_throw),
    ("ENTER", "snd_enterstage", snd_enterstage),
    ("THREEUP", "snd_3up", snd_3up),
    ("PODOBOO", "snd_podoboo", snd_podoboo),
    ("BOO", "snd_boo", snd_boo),
    ("BIGCOIN", "snd_acecoin", snd_acecoin),
    ("MESSAGE", "snd_message", snd_message),
]


# ------------------------------------------------------------------------------- frames
SUB = 4                          # samples a frame


def level(x):
    """volume 0-15; the tail of a sound that dies away keeps volume 1 a little longer (four
    bits end at -23 dB, the ear does not)"""
    return min(15, int(round(x))) if x >= 0.5 else 1 if x >= 0.2 else 0


def render(sound):
    """-> {'pulse': [(ctl, period) a frame], 'tri': ..., 'noise': ...} (a channel that is not
    used: [])"""
    frames = int(math.ceil(sound.dur * FRAME_HZ))
    peak = {}
    for l in sound.layers:
        n = max(2, int(l.dur * FRAME_HZ * SUB))
        peak[l] = max(abs(l.amp(l.dur * (i + 0.5) / n)) for i in range(n)) * l.gain
    pulse_top = max([peak[l] for l in sound.layers if l.kind == "pulse"] or [0.0])
    tri_top = max([peak[l] for l in sound.layers if l.kind == "tri"] or [0.0])
    use_tri = tri_top > 0 and tri_top >= 0.9 * pulse_top
    # who sounds on each channel in each frame: (level, layer, time in the layer)
    chosen = dict(pulse=[], tri=[], noise=[])
    for i in range(frames):
        cands = dict(pulse=[], tri=[], noise=[])
        for l in sound.layers:
            ts = [(i + (k + 0.5) / SUB) / FRAME_HZ - l.start for k in range(SUB)]
            ts = [t for t in ts if 0 <= t < l.dur]
            if not ts:
                continue
            a = sum(abs(l.amp(t)) for t in ts) / SUB * l.gain
            cands[l.kind].append((a, l, ts[len(ts) // 2]))
        for kind in chosen:
            c = sorted(cands[kind], key=lambda x: -x[0])
            if kind == "pulse" and len(c) > 1 and c[1][0] >= 0.7 * c[0][0] and i % 2:
                c = c[1:]                                   # two about as loud: they take turns
            chosen[kind].append(c[0] if c and (kind != "tri" or use_tri) else None)
    # the loudest frame of the effect gets volume PEAK
    # (the triangle has its one level: what sounds with it is measured against its peak)
    loud = [c[0] for kind in ("pulse", "noise") for c in chosen[kind] if c] + ([tri_top] if use_tri else [])
    scale = PEAK / max(loud) if loud and max(loud) > 0 else 0.0
    out = dict(pulse=[], tri=[], noise=[])
    for i in range(frames):
        for kind in out:
            if chosen[kind][i] is None:
                out[kind].append((0, None))
                continue
            a, l, t = chosen[kind][i]
            f = max(1.0, l.f(t))
            if kind == "pulse":
                v = level(a * scale)
                d = l.duty(t)
                duty = min((0, 1, 2), key=lambda k: abs((0.125, 0.25, 0.5)[k] - d))
                per = max(8, min(2047, int(round(CPU_HZ / (16 * f))) - 1))
                out[kind].append((duty << 6 | v, per) if v else (0, None))
            elif kind == "tri":
                on = a >= 0.125 * peak[l]
                per = max(2, min(2047, int(round(CPU_HZ / (32 * f))) - 1))
                out[kind].append((15, per) if on else (0, None))
            else:
                v = level(a * scale)
                if l.clock_max:
                    f = min(f, l.clock_max)
                idx = min(range(16), key=lambda k: abs(math.log(CPU_HZ / NOISE_PERIODS[k] / f)))
                out[kind].append((v, (0x80 if l.short else 0) | idx) if v else (0, None))
    for kind in out:
        while out[kind] and out[kind][-1][0] == 0:
            out[kind].pop()
    return out


def encode(frames, noise):
    """one channel's frames -> bytes"""
    b, per, i = bytearray(), None, 0
    while i < len(frames):
        ctl, p = frames[i]
        if p is None:
            p = per if per is not None else (0 if noise else 0x3FF)
        n = 1
        while i + n < len(frames) and n < 256 and frames[i + n][0] == ctl and (frames[i + n][1] in (p, None) or ctl & 15 == 0):
            n += 1
        head = ctl | (0x10 if p != per else 0) | (0x20 if n > 1 else 0)
        assert head != 0xFF
        b.append(head)
        if p != per:
            b += bytes([p]) if noise else bytes([p & 255, p >> 8])
            per = p
        if n > 1:
            b.append(n - 1)
        i += n
    b.append(0xFF)
    return bytes(b)


def emit():
    """-> (lines for music.inc, bytes, [(name, frames, bytes)])"""
    global rng
    rng = random.Random(7)
    lines, total, rows, table = ["; ---- sound effects (tools/sndfx.py): pulse 2, triangle, noise streams"], 0, [], []
    for name, src, fn in SFX:
        chans = render(fn())
        labs, size = [], 0
        for kind in ("pulse", "tri", "noise"):
            if not chans[kind]:
                labs.append("0")
                continue
            data = encode(chans[kind], kind == "noise")
            lab = f"sfx_{name.lower()}_{kind[0]}"
            lines.append(f"{lab}: .byte " + ",".join("$%02X" % x for x in data))
            labs.append(lab)
            size += len(data)
        table.append(f"    .addr {', '.join(labs)}    ; SFX_{name}: {src}")
        rows.append((name, max(len(c) for c in chans.values()), size + 6))
        total += size + 6
    lines += ["sfx_table:"] + table
    return lines, total, rows


if __name__ == "__main__":
    for name, frames, size in emit()[2]:
        print("%-11s %3d frames %4d bytes" % (name, frames, size))
