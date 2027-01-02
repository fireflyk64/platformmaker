"""Tunes for the Sunny skin, all written for it.  A melody is a line of  note:sixteenths ; the chords give the bass and the second voice."""
CH = {"C": "C E G", "F": "F A C", "G": "G B D", "Am": "A C E", "Dm": "D F A", "Em": "E G B", "D": "D F# A", "A": "A C# E", "Bb": "A# D F", "Eb": "D# G A#", "Gm": "G A# D", "Cm": "C D# G", "E": "E G# B", "B": "B D# F#", "C#m": "C# E G#", "Ab": "G# C D#", "Fm": "F G# C"}
ORDER = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
DRUMS = {"k": (12, [(9, 2), (4, 2), (0, 1)]), "s": (6, [(5, 2), (3, 3), (1, 2), (0, 1)]), "h": (3, [(2, 1), (1, 2), (0, 1)])}
def line(text): return [(n, int(t)) for n, t in (w.split(":") for w in text.split())]
def octave(n, o): return n + str(o)
NOTE = lambda n: ORDER.index(n[:-1]) + 12 * int(n[-1])
NAME = lambda k: ORDER[k % 12] + str(k // 12)
def under(mel, chords, bar):
    """a second voice under the melody: the nearest note of the chord at least a third below it"""
    out = []; at = 0
    for n, t in mel:
        tones = [ORDER.index(x) for x in CH[chords[at // bar]].split()]; at += t
        out.append((n, t) if n == "r" else (NAME(next(k for k in range(NOTE(n) - 3, 0, -1) if k % 12 in tones)), t))
    return out
def tune(bpm, *parts, duty=2, loop=True, bar=16, vol=9):
    """parts: (melody, chords, bass, second voice, drums), played one after the other"""
    mel, b, c, d = [], [], [], []
    for melody, chords, bass, comp, drum in parts:
        part = line(melody); chords = chords.split(); total = sum(t for _, t in part); assert total == bar * len(chords), (total, bar * len(chords), melody)
        mel += part
        if comp == "under": c += under(part, chords, bar)
        for name in chords:
            r, t, f = CH[name].split(); q = bar // 4
            low = lambda n: octave(n, 3 if ORDER.index(n) < 7 else 2)
            hi = lambda n: octave(n, 4)
            if bass == "bounce": b += [(low(r), 2), ("r", 2), (low(f), 2), ("r", 2)] * (bar // 8)
            elif bass == "walk": b += [(low(x), 4) for x in (r, t, f, t)]
            elif bass == "waltz": b += [(low(r), 4), ("r", 4), (low(f), 2), ("r", 2)]
            else: b += [(low(r), 1), ("r", 1)] * (bar // 2)
            if comp == "off": c += [("r", 2), (hi(t), 1), ("r", 1), ("r", 2), (hi(f), 1), ("r", 1)] * (bar // 8)
            elif comp == "roll": c += [(hi(r), 1), (hi(t), 1), (hi(f), 1), (hi(t), 1)] * q
            elif comp == "waltz": c += [("r", 4), (hi(t), 2), ("r", 2), (hi(f), 2), ("r", 2)]
            elif comp == "pad": c += [(hi(t), bar // 2), (hi(f), bar // 2)]
            d += [(ch if ch != "." else "r", 1) for ch in (drum or "." * bar)]
    # the melody is struck and dies away: held loud, a bare square wave grates over the softer voices
    s = dict(bpm=bpm, ticks_per_beat=4, loop=loop, pulse1=dict(duty=duty, volume=vol, envelope=[(11, 2), (9, 4), (7, 8), (5, 12), (4, 1)], release=7, notes=mel),
             pulse2=dict(duty=2, volume=8, envelope=[(10, 2), (7, 5), (4, 1)], release=4, notes=c), triangle=dict(notes=b))
    if any(n != "r" for n, _ in d):
        m = []                                                          # run the rests together
        for n, t in d:
            if n == "r" and m: m[-1] = (m[-1][0], m[-1][1] + t)
            else: m.append((n, t))
        s["noise"] = dict(drums={k: v for k, v in DRUMS.items() if any(n == k for n, _ in m)}, notes=m)
    return s
STEP, RUN, MARCH, DRIP = "k.h.s.h.k.k.s.h.", "k.hhs.h.k.hhs.hh", "k.k.s.k.k.k.s.ss", "h...h...h...h.h."
MORNING = ("G4:3 B4:1 D5:4 B4:2 D5:2 G5:4 E5:3 C5:1 E5:4 D5:8 A4:3 C5:1 E5:4 F#5:2 E5:2 C5:4 B4:3 C5:1 B4:2 A4:2 G4:8 "
           "G4:3 B4:1 D5:4 G5:2 A5:2 B5:4 A5:3 G5:1 E5:4 C5:8 D5:3 E5:1 D5:2 C5:2 A4:4 F#4:4 G4:4 B4:2 D5:2 G5:4 r:4", "G C D G G C D G", "bounce")
MORNING2 = ("E5:4 B4:2 E5:2 G5:4 F#5:2 E5:2 C5:4 E5:2 G5:2 E5:8 D5:4 B4:2 D5:2 G5:4 B5:4 A5:6 F#5:2 D5:8 "
            "E5:4 B4:2 E5:2 G5:4 A5:2 B5:2 C6:4 B5:2 A5:2 G5:4 E5:4 C5:2 E5:2 A5:4 G5:2 E5:2 C5:4 D5:4 F#5:4 A5:4 r:4", "Em C G D Em C Am D", "walk", "roll", STEP)
MEADOW = ("r:2 C5:2 A4:2 C5:2 F5:4 C5:4 r:2 D5:2 A#4:2 D5:2 G5:4 D5:4 r:2 E5:2 G5:2 A#5:2 A5:3 G5:1 E5:4 F5:6 C5:2 A4:4 r:4 "
          "r:2 C5:2 A4:2 C5:2 F5:4 A5:4 G5:3 F5:1 D5:4 A#4:4 D5:4 C5:2 E5:2 G5:2 E5:2 A#5:2 A5:2 G5:2 E5:2 F5:4 r:2 F5:1 F5:1 F5:4 r:4 "
          "A5:6 F5:2 D5:4 A4:4 A#4:3 D5:1 F5:4 D5:8 G5:6 E5:2 C5:4 G4:4 A4:3 C5:1 F5:4 C5:8", "F Bb C F F Bb C F Dm Bb C F", "bounce")
MEADOW2 = ("A#4:4 D5:4 F5:6 D5:2 E5:4 G5:4 C6:6 G5:2 A5:4 E5:4 C5:4 E5:4 F5:6 A5:2 D5:8 "
           "A#5:4 A5:2 G5:2 F5:4 D5:4 G5:4 E5:2 C5:2 E5:4 G5:4 A5:3 G5:1 F5:4 C5:4 A4:4 F5:8 r:8", "Bb C Am Dm Bb C F F", "walk", "roll", STEP)
BOUNCE = ("E5:2 r:2 B4:2 r:2 G#4:2 B4:2 E5:2 G#5:2 A5:2 r:2 E5:2 r:2 C#5:2 E5:2 A5:4 B5:2 A5:2 F#5:2 D5:2 A4:2 D5:2 F#5:4 E5:4 r:4 E5:2 D5:2 B4:4 "
          "E5:2 r:2 B4:2 r:2 G#4:2 B4:2 E5:2 G#5:2 A5:2 r:2 E5:2 r:2 C#5:2 E5:2 A5:4 F#5:2 A5:2 D5:2 F#5:2 A4:2 D5:2 F#4:4 E5:8 r:2 E5:2 E5:4", "E A D E E A D E", "bounce")
BOUNCE2 = ("G#5:4 E5:2 C#5:2 G#5:4 E5:4 A5:4 E5:2 C#5:2 A5:4 E5:4 B5:4 G#5:2 E5:2 B4:4 E5:4 F#5:6 D#5:2 B4:8 "
           "C#5:2 E5:2 G#5:2 C#6:2 B5:4 G#5:4 A5:2 C#6:2 A5:2 E5:2 C#5:4 E5:4 D#5:2 F#5:2 B5:4 A5:2 F#5:2 D#5:4 B4:4 D#5:4 F#5:4 r:4", "C#m A E B C#m A B B", "walk", "under", RUN)
CASTLE = ("A4:2 C5:2 E5:2 C5:2 A5:4 E5:4 G#5:2 F5:2 E5:2 D5:2 B4:8 G#4:2 B4:2 D5:2 B4:2 E5:4 D5:4 C5:2 B4:2 A4:2 B4:2 A4:8 "
          "A4:2 D5:2 F5:2 D5:2 A5:4 F5:4 E5:2 C5:2 A4:2 C5:2 E5:8 E5:2 F5:2 D5:2 B4:2 G#4:4 B4:4 A4:4 E4:4 A4:8", "Am E E Am Dm Am E Am", "pulse")
CASTLE2 = ("A4:4 C5:4 F5:6 E5:2 D5:4 G5:4 B5:6 A5:2 G5:4 E5:4 C5:4 G5:4 A5:6 G5:2 E5:8 "
           "F5:4 A5:2 F5:2 D5:4 F5:4 E5:4 A5:2 E5:2 C5:4 E5:4 G#4:2 B4:2 E5:2 G#5:2 B5:4 G#5:4 E5:12 r:4", "F G C Am Dm Am E E", "walk", "under", MARCH)
GRUMBLE = ("C5:2 C5:2 D#5:2 C5:2 F#5:2 G5:2 F5:4 D#5:2 D5:2 C5:2 A#4:2 C5:8 G#4:2 C5:2 D#5:2 C5:2 G#5:6 F5:2 D5:2 B4:2 G4:2 B4:2 D5:8 "
           "C5:2 C5:2 D#5:2 G5:2 C6:4 A#5:4 G#5:2 G5:2 F5:2 D#5:2 F5:8 G5:2 F5:2 D5:2 B4:2 G5:4 B4:4 C5:4 G4:4 C5:8", "Cm Cm Ab G Cm Fm G Cm", "pulse")
GRUMBLE2 = ("C5:4 G#4:2 C5:2 D#5:4 G#5:4 D5:4 A#4:2 D5:2 F5:4 A#5:4 G5:2 D#5:2 C5:2 D#5:2 G5:4 C6:4 G5:8 r:2 G5:2 G5:4 "
            "F5:2 G#5:2 C6:2 G#5:2 F5:4 C5:4 D#5:2 G5:2 C6:2 G5:2 D#5:4 C5:4 B4:2 D5:2 G5:2 B5:2 D6:4 B5:4 G5:8 G4:4 B4:4", "Ab Bb Cm Cm Fm Cm G G", "walk", "under", "k.hkshk.k.hksss.")
FAIR = ("G5:2 E5:2 C5:2 E5:2 G5:2 A5:2 G5:4 F5:2 D5:2 B4:2 D5:2 F5:2 G5:2 F5:4 E5:2 G5:2 C6:2 G5:2 A5:2 G5:2 E5:2 G5:2 E5:4 D5:4 C5:4 r:4 "
        "C6:4 A5:2 F5:2 A5:4 C6:4 G5:4 E5:2 C5:2 G5:8 A5:2 G5:2 F5:2 E5:2 D5:2 E5:2 F5:2 B4:2 C5:4 G5:4 C6:4 r:4", "C G C C F C G C", "bounce")
FAIR2 = ("A5:2 C6:2 A5:2 F5:2 A5:4 C6:4 B5:2 D6:2 B5:2 G5:2 B5:4 D6:4 G5:2 B5:2 G5:2 E5:2 B4:4 E5:4 C5:2 E5:2 A5:2 E5:2 C5:8 "
         "F5:2 A5:2 C6:2 A5:2 F5:4 A5:4 G5:2 B5:2 D6:2 B5:2 G5:4 F5:4 E5:2 G5:2 C6:2 G5:2 E5:4 G5:4 C6:4 G5:4 C5:4 r:4", "F G Em Am F G C C", "walk", "under", "k.hhs.hhk.hhs.hh")
def aba(bpm, a, b, comp, drum, **k): return tune(bpm, (*a, comp, drum), b, (*a, "under", drum), **k)
TUNES = {
 "morning": aba(132, MORNING, MORNING2, "off", STEP), "meadow": aba(148, MEADOW, MEADOW2, "off", STEP), "bounce": aba(172, BOUNCE, BOUNCE2, "roll", RUN),
 "castle": aba(138, CASTLE, CASTLE2, "roll", MARCH), "grumble": aba(160, GRUMBLE, GRUMBLE2, "roll", "k.hkshk.k.hksss."), "fair": aba(184, FAIR, FAIR2, "off", "k.hhs.hhk.hhs.hh"),
 "cave": tune(104, ("D4:2 r:2 F4:2 r:2 A4:2 r:2 F4:2 r:2 D4:4 r:12 C4:2 r:2 D#4:2 r:2 G4:2 r:2 D#4:2 r:2 D4:4 r:12 D5:2 r:2 A#4:2 r:2 G4:2 r:2 D4:4 D#4:4 G4:4 C5:4 r:4 "
                    "D5:2 r:2 C5:2 r:2 A4:2 r:2 F4:2 r:2 D4:8 r:8", "Dm Dm Cm Dm Gm Cm Dm Dm", "walk", "off", DRIP),
                   ("G4:2 r:2 A#4:2 r:2 D5:4 r:4 G4:2 r:2 C5:2 r:2 A#4:4 r:4 F4:2 r:2 A4:2 r:2 D5:4 r:4 C5:2 r:2 A4:2 r:2 F4:4 r:4 "
                    "D5:2 r:2 F5:2 r:2 D5:4 A#4:4 C5:2 r:2 E5:2 r:2 C5:4 A4:4 F4:2 r:2 D4:2 r:2 A4:4 F4:4 D4:4 r:12", "Gm Gm Dm Dm Bb Am Dm Dm", "bounce", "pad", DRIP)),
 "waves": tune(112, ("E5:8 G5:4 C6:8 B5:4 A5:8 F5:4 G5:12 D5:8 F5:4 B5:8 A5:4 G5:8 E5:4 C5:8 r:4 E5:8 G5:4 C6:8 D6:4 C6:4 A5:4 F5:4 E5:12 D5:4 E5:4 F5:4 A5:4 G5:4 B4:4 C5:12 C5:8 r:4",
                     "C C F C G G C C C C F C Dm G C C", "waltz", "waltz", None),
                    ("A5:8 C6:4 G5:12 F5:8 A5:4 D5:12 E5:4 G5:4 C6:4 C6:8 A5:4 F5:4 D5:4 F5:4 G5:8 r:4", "F C Dm G C Am Dm G", "waltz", "under", None), bar=12),
 "spooks": tune(118, ("E4:4 B4:4 A#4:2 B4:6 G4:4 B4:4 E4:8 C5:4 B4:4 A4:4 C5:4 F#4:8 r:8 E4:4 B4:4 G5:4 E5:4 D5:4 B4:4 G4:8 A4:4 C5:4 E5:4 C5:4 B4:4 G4:4 E4:8", "Em Em Am B Em G Am Em", "walk", "pad", "h.......h...h..."),
                     ("C5:4 E5:4 G5:4 F#5:2 E5:2 D#5:4 F#5:4 B4:8 E5:4 G5:4 B5:4 A5:2 G5:2 F#5:4 D#5:4 B4:8 A4:4 C5:4 E5:8 G4:4 B4:4 E5:8 F#4:4 B4:4 D#5:4 F#5:4 E5:4 r:4 E4:4 r:4",
                      "C B Em B Am Em B Em", "bounce", "roll", "h...h...h...h...")),
 "dazzle": tune(200, ("C5:2 E5:2 G5:2 C6:2 G5:2 E5:2 C5:2 E5:2 A5:2 F5:2 C5:2 F5:2 A5:2 C6:2 A5:2 F5:2 E5:2 A5:2 C6:2 A5:2 E5:2 C5:2 E5:2 A5:2 F5:2 A5:2 C6:2 A5:2 F5:2 C5:2 F5:2 A5:2 "
                      "D5:2 F5:2 A5:2 D6:2 A5:2 F5:2 D5:2 F5:2 G5:2 B5:2 D6:2 B5:2 G5:2 D5:2 G5:2 B5:2 C6:2 G5:2 E5:2 G5:2 C6:4 E5:4 D5:2 G5:2 B5:2 D6:2 B5:4 G5:4", "C F Am F Dm G C G", "pulse", "roll", "k.h.s.h.k.h.s.hh")),
 "oops": tune(150, ("B4:2 F5:2 r:2 F5:2 E5:3 D5:3 B4:2 G4:2 E4:2 r:2 E4:2 C4:8", "G C", "walk", "pad", None), loop=False),
 "hooray": tune(168, ("G4:2 C5:2 E5:2 G5:2 C6:4 G5:4 A5:2 F5:2 A5:2 C6:2 D6:4 C6:4 C6:4 G5:2 E5:2 C6:8", "C F C", "bounce", "roll", "k.h.s.h.k.h.s.s."), loop=False),
 "goodnight": tune(84, ("E5:4 D5:4 C5:4 G4:4 A4:4 F4:4 G4:8 F4:4 E4:4 D4:4 G4:4 C4:12 r:4", "C F G C", "walk", "pad", None), loop=False),
 "toppled": tune(150, ("C5:2 D5:2 E5:2 G5:2 A5:2 G5:2 E5:4 F5:2 G5:2 A5:2 C6:2 B5:4 G5:4 C6:2 G5:2 E5:2 G5:2 C6:8", "C F C", "bounce", "off", "k.h.s.h.k.h.s.s."), loop=False)}
USES = {"morning": "TITLE", "meadow": "LAND GRASS GROUND YOSHI SAFARI BEACH ROAD CHOCO FOREST DESERT", "bounce": "ATHLETIC SKY RAILROAD AIRSHIP GIANT SUBCON CIRCUIT", "cave": "CAVE SUBCONCAVE PIPE DARK SECRET ICE", "castle": "CASTLE FORT TOWER VOLCANO FACTORY",
        "waves": "SWIM WATER MUSICBOX", "spooks": "GHOST WINE", "grumble": "BOSS FINALBOSS SUBCONBOSS HAMMER", "fair": "BONUS BONUSMUSIC BLOCKS", "dazzle": "STAR SWITCH", "oops": "DEAD", "hooray": "FLAG", "goodnight": "GAMEOVER", "toppled": "BOSSCLEAR"}
def apply(s):
    t = s.m["songs"]["tables"]; ids = s.m["songs"]["names"]; done = []
    for name, uses in USES.items():
        first, *rest = uses.split(); s.set_song(first, TUNES[name]); done += [first] + rest
        for u in rest:                                                  # the same tune under its other names
            for k in ("bank", "lo", "hi"): s.rom[t[k] + ids[u] - 1] = s.rom[t[k] + ids[first] - 1]
    assert sorted(done) == sorted(ids), set(ids) ^ set(done)
