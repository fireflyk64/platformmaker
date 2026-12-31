#!/usr/bin/env python3
"""Tests of the sound driver in build/sndtest.nes (build it with tools/sndtest.sh first).

Runs the ROM in the headless emulator (tools/emu.py; one machine for the whole run) and checks,
for every song:
  * the notes the driver plays (read from its RAM every frame: note starts, periods) against
    the MML source itself for the tune (pulse 1) and the bass (triangle), in pitch, order and
    time, and against the converter's plan for pulse 2 and the drums; over at least two passes
    of a loop, which must be the same
  * every note is heard (its volume leaves 0), tempo and length against the MML
  * the pitch that really comes out of the emulated APU (FFT of the audio with the other
    channels switched off) for tune and bass
  * it keeps playing (or, a jingle: ends and reports it, then falls silent), audio is not silent
  * the CPU time of snd_update in every frame (from the time left for the test ROM's idle loop)
then every sound effect (it sounds, it ends, the music underneath is exactly where it would
have been without it), pause and stop, and the instruments against the PC patches
(duty, vibrato, bend, release). Writes build/snd_<song>.wav, build/sfx_<effect>.wav and
build/snd_sfx.wav (tools/sndcompare.py compares them with the PC game's own renderings).

    python3 tools/sndcheck.py [SONG ...]        e.g. LAND CAVE; SFX = only the sound effects; default all
"""
import ctypes as C, json, math, os, re, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NES = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import emu
import mml2nes as M
import sndfx

BUILD = os.path.join(NES, "build")
LBL = emu.labels(os.path.join(BUILD, "sndtest.lbl"))
for _src in (os.path.join(NES, "src", "sound.s"), os.path.join(BUILD, "sndtest.s")):
    for _m in re.finditer(r"^(\w+)\s*=\s*\$([0-9A-Fa-f]+)\b", open(_src).read(), re.M):
        LBL.setdefault(_m.group(1), int(_m.group(2), 16))     # RAM names are '=' definitions
ROM = open(os.path.join(BUILD, "sndtest.nes"), "rb").read()
FRAME_HZ = M.FRAME_HZ
CH = ["p1", "p2", "tri", "noise"]
SFX_NAMES = [s[0] for s in sndfx.SFX]
CPU_LIMIT = 3500


def period_of(midi, tri=False):
    return int(round(M.CPU_HZ / (16 * 440.0 * 2 ** ((midi + (12 if tri else 0) - 69) / 12.0)))) - 1


class AvInfo(C.Structure):
    _fields_ = [("bw", C.c_uint), ("bh", C.c_uint), ("mw", C.c_uint), ("mh", C.c_uint), ("aspect", C.c_float),
                ("fps", C.c_double), ("rate", C.c_double)]


class Machine:
    """the test ROM, with the driver's RAM by name and the audio of every frame"""

    def __init__(self):
        self.n = emu.Nes(ROM, name="sndtest.nes")
        self.n.keep_video = False
        av = AvInfo()
        self.n.lib.retro_get_system_av_info(C.byref(av))
        self.rate = av.rate
        self.n.audio = []
        self.frames_audio = []
        for _ in range(8):                   # reset, snd_init, the first song starts
            self.frame()
        self.stop()

    def get(self, name, i=0):
        return self.n.mem[LBL[name] + i]

    def set(self, name, v, i=0):
        self.n.mem[LBL[name] + i] = v

    def idle(self):
        a = LBL["idle"]
        return self.n.mem[a] | self.n.mem[a + 1] << 8 | self.n.mem[a + 2] << 16

    def frame(self, k=1):
        for _ in range(k):
            self.n.audio = []
            self.n.frame()
            self.frames_audio.append(b"".join(self.n.audio))

    def take_audio(self):
        """the audio since the last call (int16 stereo)"""
        b = b"".join(self.frames_audio)
        self.frames_audio = []
        return np.frombuffer(b, dtype="<i2").reshape(-1, 2)

    def stop(self):
        """no music, no effect, not paused; silence"""
        self.set("snd_pause", 0)
        self.set("snd_song_req", 0xFF)
        for c in range(3):
            self.set("sfx_ptr_hi", 0, c)
        self.frame(3)
        for c in range(4):                   # (a drum or a release may still ring)
            self.set("sch_state", 0, c)
        self.frame(3)
        self.take_audio()

    def sfx_busy(self):
        return any(self.get("sfx_ptr_hi", c) for c in range(3))


def write_wav(path, a, rate):
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(int(round(rate)))
        w.writeframes(a.astype("<i2").tobytes())


def rms(a):
    return float(np.sqrt(np.mean(a.astype(np.float64) ** 2))) if len(a) else 0.0


def snapshot(m):
    """the driver's view of the four music channels this frame: period, volume, age, state"""
    return [(m.get("sch_per_lo", c) | m.get("sch_per_hi", c) << 8, m.get("sch_vol", c), m.get("sch_age", c),
             m.get("sch_state", c)) for c in range(4)]


def note_starts(log, c):
    """[(frame, period)] where channel c starts a note (its age is 1 in that frame only)"""
    return [(f, snap[c][0]) for f, snap in enumerate(log) if snap[c][2] == 1]


def f0_of(x, rate, lo=25.0):
    """fundamental of a steady tone: the lowest spectral peak that is at least a quarter of
    the strongest one"""
    x = x.astype(np.float64)
    x = (x - x.mean()) * np.hanning(len(x))
    n = 1 << 17
    s = np.abs(np.fft.rfft(x, n))
    k0 = int(lo * n / rate)
    s[:k0] = 0
    top = s.max()
    if top <= 0:
        return 0.0
    for k in range(k0 + 1, len(s) - 1):
        if s[k] >= 0.25 * top and s[k] >= s[k - 1] and s[k] >= s[k + 1]:
            a, b, c = s[k - 1], s[k], s[k + 1]
            d = 0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c else 0.0
            return (k + d) * rate / n
    return 0.0


def cents(f, midi):
    return 1200 * np.log2(f / (440.0 * 2 ** ((midi - 69) / 12.0))) if f > 0 else 9999.0


# ------------------------------------------------------------------------------- one song
def mml_notes(mml, spec, song):
    """what the MML says a one-note voice plays: [(seconds, midi)]"""
    track = spec["track"]
    sw = M.patch_swing(song.insts[track], song.meta["swing"])
    out = []
    for tick, dur, pitches, _, _ in song.events[track]:
        if spec["only"] == "mono" and len(pitches) > 1 or spec["only"] == "chord" and len(pitches) == 1:
            continue
        p = pitches[0] if spec["mode"] == "low" else pitches[-1]
        out.append((mml.swing_warp(tick, sw) / mml.PPQ * 60.0 / song.meta["tempo"], p + 12 * spec["oct"]))
    return out


def check_song(m, idx, sid, cfg, exp, mml, problems):
    def bad(msg):
        problems.append(f"{sid}: {msg}")
    _, music, fname, p1, p2, tri, kit = cfg
    song = mml.parse_file(os.path.join(M.MUSIC_DIR, fname + ".mml"))
    loop = exp["loop"]
    fpt = exp["frames_per_tick"]
    length = exp["ticks"] * fpt                               # frames in one pass
    seconds = song.length / mml.PPQ * 60.0 / song.meta["tempo"]
    if abs(length / FRAME_HZ - seconds) > 0.02:
        bad(f"one pass lasts {length / FRAME_HZ:.3f} s, the MML says {seconds:.3f} s")
    if loop != song.meta["loop"]:
        bad("loop flag differs from the MML")

    # ---- log the driver state, the audio and the CPU time of every frame
    m.stop()
    base = baseline(m)                                          # idle time without snd_update
    m.take_audio()
    m.set("snd_song_req", idx + 1)
    log, nmis = [], m.get("frames")
    meter = Meter(m)
    run = int(min(max(2 * length + 40, 20 * FRAME_HZ), max(75 * FRAME_HZ, length + 40))) if loop else int(length) + 240
    ended = None
    for f in range(run):
        meter.frame()
        log.append(snapshot(m))
        if ended is None and m.get("snd_active") == 0:
            ended = f
    audio = m.take_audio()
    if m.get("snd_bank") != exp["bank"]:
        bad(f"plays from bank {m.get('snd_bank')}, not {exp['bank']}")
    cost = base - meter.used()
    spf = len(audio) / float(run)
    if (m.get("frames") - nmis) & 0xFF != run & 0xFF:
        bad("the NMI stopped running")
    if loop:
        if ended is not None:
            bad(f"a looping song ended at frame {ended}")
        if rms(audio[-int(5 * m.rate):]) < 100:
            bad("silent in the last 5 seconds")
    else:
        if ended is None or abs(ended - length) > 2:
            bad(f"jingle: snd_active went 0 at frame {ended}, expected {length:.0f}")
        if rms(audio[int((length + 180) * spf):]) > 20:
            bad("jingle: not silent three seconds after its end")
    if rms(audio[:int(min(run, length) * spf)]) < 100:
        bad("silent")
    keep = int(min(run, max(length, 15 * FRAME_HZ) + 60, 45 * FRAME_HZ) * spf)
    write_wav(os.path.join(BUILD, f"snd_{sid.lower()}.wav"), audio[:keep], m.rate)

    # ---- notes: pulse 1 and triangle against the MML, all four against the converter's plan
    passes = max(1, int((run - 3) // length)) if loop else 1
    counts = {}
    for c, name in enumerate(CH):
        plan = exp["channels"][name]
        counts[name] = len(plan)
        starts = [s for s in note_starts(log, c) if s[0] < passes * length - 3]
        late = 1 if c >= 2 else 0                      # triangle and noise run a frame behind the pulses
        want = [((k * exp["ticks"] + on) * fpt + late, (k * exp["ticks"] + off) * fpt + late, what) for k in range(passes) for on, off, what in plan]
        if len(starts) != len(want):
            bad(f"{name}: {len(starts)} notes played, {len(want)} planned")
            continue
        worst, unheard = 0.0, 0
        for (f, per), (wf, woff, what) in zip(starts, want):
            if c == 3:
                ok = per == M.DRUMS[what]["reg"]
            else:
                ok = per in [period_of(p, c == 2) for p in what]
            if not ok:
                bad(f"{name}: wrong pitch at frame {f}: period {per}, planned {what}")
                break
            worst = max(worst, abs(f - wf))
            top = max(log[g][c][1] for g in range(f, min(len(log), max(f + 1, int(woff)))))
            if top < (M.TRI_ON if c == 2 else 1):
                unheard += 1
        if worst > 1.51:
            bad(f"{name}: a note is {worst:.1f} frames away from its planned time")
        if unheard:
            bad(f"{name}: {unheard} notes are never heard (volume stays 0)")
        specs = {0: p1, 2: tri}.get(c)
        if specs and len(specs) == 1:
            src = mml_notes(mml, specs[0], song)
            n1 = len(plan)
            got = starts[:n1]
            if [per for _, per in got] != [period_of(p, c == 2) for _, p in src]:
                bad(f"{name}: the notes differ from the MML track '{specs[0]['track']}' "
                    f"({len(got)} played, {len(src)} written)")
            else:
                late = max(abs(f - (c >= 2) - t * FRAME_HZ) for (f, _), (t, _) in zip(got, src))
                if late > 2.0:
                    bad(f"{name}: a note is {late:.1f} frames away from its MML time")
                for k in range(1, passes):               # every later pass must repeat the first one
                    again = starts[k * n1:(k + 1) * n1]
                    if [p for _, p in again] != [p for _, p in got]:
                        bad(f"{name}: pass {k + 1} differs from the first")
                        break
        # a voice must be silent in the middle of a long rest (after its release)
        for (on, off, what), nxt in zip(plan, plan[1:] + [[exp["ticks"], 0, None]]):
            gap = (nxt[0] - off) * fpt
            if c != 3 and gap >= 240:
                f = int(off * fpt + gap - 20)
                if f < len(log) and log[f][c][1] != 0:
                    bad(f"{name}: not silent at the end of the long rest from tick {off}")
                    break

    # ---- the real pitch: tune and bass alone, through the emulated APU
    tuned = {}
    for c, specs in ((0, p1), (2, tri)):
        if not exp["channels"][CH[c]]:
            continue
        m.stop()
        m.set("snd_song_req", idx + 1)
        marks, solo_log = [], []
        n_frames = int(min(length, 20 * FRAME_HZ))
        for f in range(n_frames):
            m.frame()
            solo_log.append(m.get("sch_vol", c))
            for o in range(4):
                if o != c:                               # switch the other voices off
                    m.set("sch_ptr_hi", 0, o)
                    m.set("sch_state", 0, o)
            marks.append(sum(len(b) for b in m.frames_audio) // 4)
        solo = m.take_audio()[:, 0]
        errs = []
        for on, off, what in exp["channels"][CH[c]]:
            if len(what) != 1 or off * fpt >= n_frames - 1:
                continue
            f_on = int(on * fpt) + 5                     # past the attack and the bend, then while it sounds
            f_off = f_on
            while f_off < int(off * fpt) - 1 and f_off - f_on < 40 and solo_log[f_off] >= 4:
                f_off += 1
            if f_off - f_on < 6:
                continue                                 # too short to measure
            err = abs(cents(f0_of(solo[marks[f_on]:marks[f_off]], m.rate), what[0]))
            # a short note can not be measured finely: allow a semitone under 20 frames, two
            # under 8 (an octave or a wrong note still shows)
            errs.append(err / (1.0 if f_off - f_on >= 20 else 2.0 if f_off - f_on >= 8 else 4.0))
        if errs:
            tuned[CH[c]] = (len(errs), max(errs))
            if max(errs) > 70:
                bad(f"{CH[c]}: audio pitch is off by {max(errs):.0f} cents")
    m.stop()
    if float(np.max(cost)) > CPU_LIMIT:
        bad(f"a frame of snd_update takes {np.max(cost):.0f} cycles")
    return dict(id=sid, title=song.meta["title"], seconds=seconds, passes=passes, notes=counts, tuned=tuned,
                cpu_avg=float(np.mean(cost)), cpu_max=float(np.max(cost)), loop=loop, bank=exp["bank"])


class Meter:
    """CPU time of the NMI per frame, from the idle loop's 24-bit counter (the loop says in
    `pend` when a reading catches it between a byte's wrap and the carry into the next)"""

    def __init__(self, m):
        self.m = m
        self.reads = [self.read()]

    def read(self):
        v = self.m.idle()
        if self.m.get("pend") and v & 0xFF == 0:
            v = self.m.get("shadow") << 8 | self.m.get("shadow", 1) << 16
        return v

    def frame(self):
        self.m.frame()
        self.reads.append(self.read())

    def used(self):
        """cycles the idle loop got in each frame"""
        return np.array([cycles(a, b) for a, b in zip(self.reads, self.reads[1:])], dtype=float)


def cycles(i0, i1):
    """CPU cycles the idle loop used between two readings of its 24-bit counter"""
    d = (i1 - i0) & 0xFFFFFF
    c1 = ((i1 >> 8) - (i0 >> 8)) & 0xFFFF
    c2 = ((i1 >> 16) - (i0 >> 16)) & 0xFF
    return 15 * d + 34 * c1 + c2


def baseline(m):
    """cycles a frame the idle loop gets when the NMI does not call snd_update"""
    m.set("skip", 1)
    m.frame(2)
    meter = Meter(m)
    for _ in range(32):
        meter.frame()
    m.set("skip", 0)
    return float(np.median(meter.used()))


# ------------------------------------------------------------------------------- effects
STATE = ["snd_late", "sch_ptr_lo", "sch_ptr_hi", "sch_len", "sch_deflen", "sch_env_lo", "sch_env_hi", "sch_env_cnt", "sch_vol",
         "sch_state", "sch_gate", "sch_chvol", "sch_inst_lo", "sch_inst_hi", "sch_note", "sch_rep", "sch_tr"]


def music_state(m):
    """where the music is"""
    return [m.get(n, c) for n in STATE[1:] for c in range(4)] + [m.get(STATE[0])] + [m.get("snd_clock"), m.get("snd_clock", 1)]


def check_sfx(m, problems):
    report, parts = [], []
    # reference: the first song without any effect
    m.stop()
    m.set("snd_song_req", 1)
    m.frame(400)
    ref_state = music_state(m)
    m.take_audio()
    m.frame(60)
    ref_rms = rms(m.take_audio())
    for i, (name, src, fn) in enumerate(sndfx.SFX):
        plan = sndfx.render(fn())
        want = max(len(c) for c in plan.values())
        # alone
        m.stop()
        base = baseline(m)
        m.take_audio()
        m.set("snd_sfx_req", i + 1)
        frames = 0
        meter = Meter(m)
        used = [False, False, False]
        while frames < 400:
            meter.frame()
            frames += 1
            for c in range(3):
                used[c] = used[c] or m.get("sfx_ptr_hi", c) != 0
            if not m.sfx_busy():
                break
        a = m.take_audio()
        m.frame(20)
        tail = m.take_audio()
        if frames >= 400:
            problems.append(f"sfx {name}: does not end")
        if abs(frames - (want + 1)) > 1:
            problems.append(f"sfx {name}: lasts {frames} frames, the recipe makes {want}")
        if used != [bool(plan[k]) for k in ("pulse", "tri", "noise")]:
            problems.append(f"sfx {name}: channels used {used}")
        if rms(a) < 150:
            problems.append(f"sfx {name}: silent (rms {rms(a):.0f})")
        if rms(tail[len(tail) // 2:]) > 20:
            problems.append(f"sfx {name}: sound goes on after its end")
        parts += [a, tail, np.zeros((int(m.rate * 0.25), 2), dtype="<i2")]
        write_wav(os.path.join(BUILD, f"sfx_{name.lower()}.wav"), np.concatenate([a, tail]), m.rate)
        cost = float(np.max(base - meter.used()))
        # over the music: afterwards the music must be exactly where the reference is
        m.stop()
        m.set("snd_song_req", 1)
        m.frame(150)
        m.set("snd_sfx_req", i + 1)
        m.frame(250)
        if m.sfx_busy() and want < 245:
            problems.append(f"sfx {name}: still playing after 250 frames of music")
        if music_state(m) != ref_state:
            problems.append(f"sfx {name}: the music is not where it would be without the effect")
        m.frame(5)
        if m.get("snd_hi_sent", 1) != m.get("sch_per_hi", 1) and m.get("sch_vol", 1):
            problems.append(f"sfx {name}: pulse 2 period was not sent again")
        m.take_audio()
        m.frame(55)
        r = rms(m.take_audio())
        if abs(r - ref_rms) > 0.25 * ref_rms:
            problems.append(f"sfx {name}: music level after the effect {r:.0f}, without {ref_rms:.0f}")
        report.append((name, src, frames, rms(a), cost, "".join(k[0] for k in ("pulse", "tri", "noise") if plan[k])))
    write_wav(os.path.join(BUILD, "snd_sfx.wav"), np.concatenate(parts), m.rate)
    return report


def check_pause_stop(m, problems):
    m.stop()
    m.set("snd_song_req", 1)
    m.frame(200)
    before = music_state(m)
    m.set("snd_pause", 1)
    m.frame(30)
    m.take_audio()
    m.frame(60)
    if rms(m.take_audio()) > 20:
        problems.append("pause: the music is not silent")
    if music_state(m) != before:
        problems.append("pause: the music moved while paused")
    m.set("snd_sfx_req", SFX_NAMES.index("COIN") + 1)
    m.frame(20)
    if rms(m.take_audio()) < 150:
        problems.append("pause: a sound effect is not heard while paused")
    m.frame(60)
    m.set("snd_pause", 0)
    m.take_audio()
    m.frame(120)
    if rms(m.take_audio()) < 100 or music_state(m) == before:
        problems.append("pause: the music does not go on afterwards")
    m.set("snd_song_req", 0xFF)
    m.frame(240)
    m.take_audio()
    m.frame(60)
    if rms(m.take_audio()) > 20 or m.get("snd_active") != 0:
        problems.append("stop: the music is not silent / snd_active is not 0")
    # a new song replaces the old one, also one from another bank; a number that is no song stops
    for a, b in ((2, 3), (1, len(M.SONGS))):
        m.set("snd_song_req", a)
        m.frame(100)
        m.set("snd_song_req", b)
        m.frame(100)
        if m.get("snd_active") == 0:
            problems.append("changing songs: nothing plays")
    m.set("snd_song_req", len(M.SONGS) + 1)
    m.frame(5)
    if m.get("snd_active") != 0:
        problems.append("a song number past the last does not stop the music")
    m.set("snd_sfx_req", len(sndfx.SFX) + 1)
    m.frame(3)
    if m.sfx_busy():
        problems.append("a sound effect number past the last plays something")


def check_controller(m, problems):
    """the test ROM's buttons"""
    m.n.frame(p1=emu.A, n=2)                 # A: next song
    m.n.frame(n=3)
    if m.get("song") != 1 or m.get("snd_active") == 0:
        problems.append("controller: A does not start the next song")
    m.n.frame(p1=emu.RIGHT, n=2)             # RIGHT: next effect, DOWN: play it
    m.n.frame(n=2)
    m.n.frame(p1=emu.DOWN, n=2)
    if m.get("sfx") != 1 or not m.sfx_busy():
        problems.append("controller: RIGHT + DOWN do not play the second effect")
    m.n.frame(n=2)
    m.n.frame(p1=emu.START, n=2)             # START: pause
    if m.get("snd_pause") != 1:
        problems.append("controller: START does not pause")
    m.n.frame(n=2)
    m.n.frame(p1=emu.SELECT, n=3)            # SELECT: stop
    if m.get("snd_active") != 0:
        problems.append("controller: SELECT does not stop the music")
    m.stop()


def check_patches(mml, problems):
    """the instruments against the PC patches: what make_inst is to carry over"""
    rows = 0
    for sid, music, fname, p1, p2, tri, kit in M.SONGS:
        song = mml.parse_file(os.path.join(M.MUSIC_DIR, fname + ".mml"))
        insts = M.song_insts(song, p1, p2, tri)
        for (kind, track), v in insts.items():
            p, i = v["patch"], v["inst"]
            rows += 1
            where = f"{sid} {track}"
            if p["osc"] == "pulse":
                d = (i["ctl0"] >> 6, i["ctl1"] >> 6)
                want = (M.duty_class(p["duty"]), M.duty_class(p["dutyto"] if p["dutyto"] is not None else p["duty"]))
                if d != want and kind == "pulse":
                    problems.append(f"{where}: duty {d}, the patch has {p['duty']} -> {p['dutyto']}")
            if p["vib"] and p["vib"][2] > 0:
                rate = i["vibinc"] * FRAME_HZ / 256
                depth = i["vibd"] / 16.0
                if abs(rate - p["vib"][1]) > 0.25 or abs(depth - p["vib"][2]) > 0.04 and p["vib"][2] < 0.45:
                    problems.append(f"{where}: vibrato {rate:.1f} Hz {depth:.2f} semitones, the patch has {p['vib']}")
            elif i["vibd"]:
                problems.append(f"{where}: vibrato on a patch without")
            if bool(p["bend"]) != bool(i["bend"]) and abs(p["bend"]) >= 0.5:
                problems.append(f"{where}: bend {i['bend']}, the patch has {p['bend']}")
            if bool(i["slide"] & 0x80) != bool(p["mono"] and p["glide"] > 0):
                problems.append(f"{where}: glide flag")
            peak = max(vol for vol, _ in i["env"])
            if not v["level"] - 2 <= peak <= v["level"]:
                problems.append(f"{where}: envelope peaks at {peak}, its level is {v['level']}")
            if p["s"] > 0 and i["env"][-1][0] == 0:
                problems.append(f"{where}: a held patch dies away")
            if p["s"] == 0 and i["env"][-1][0] != 0:
                problems.append(f"{where}: a plucked patch is held")
    return rows


def main():
    only = sys.argv[1:]
    fx_only = only == ["SFX"]                # just the sound effects, pause / stop and the patches
    mml = M.load_mml()
    exp = json.load(open(os.path.join(BUILD, "music_expect.json")))
    problems, rows = [], []
    m = Machine()
    check_controller(m, problems)
    for idx, cfg in enumerate(M.SONGS):
        sid = cfg[0]
        if only and sid not in only:
            continue
        r = check_song(m, idx, sid, cfg, exp[sid], mml, problems)
        rows.append(r)
        tuned = " ".join(f"{k}: {n} heard, worst {e:.0f}c" for k, (n, e) in r["tuned"].items())
        print(f"{sid:<11} bank {r['bank']} {r['seconds']:5.1f} s x{r['passes']:<2} {'loop' if r['loop'] else 'once'} notes/pass p1 {r['notes']['p1']:<3} "
              f"p2 {r['notes']['p2']:<3} tri {r['notes']['tri']:<3} noise {r['notes']['noise']:<3} | cpu avg {r['cpu_avg']:4.0f} max {r['cpu_max']:4.0f} | {tuned}",
              flush=True)
    if not only or fx_only:
        print("sound effects (PC recipe, channels, frames, level, worst frame's cycles with no music):")
        for name, src, frames, lvl, cost, chans in check_sfx(m, problems):
            print(f"  {name:<10} {src:<34} {chans:<3} {frames:3d} frames  rms {lvl:5.0f}  cpu max {cost:4.0f}")
        check_pause_stop(m, problems)
        n = check_patches(mml, problems)
        print(f"{n} instruments compared with their PC patches")
    if rows:
        print(f"snd_update cost over all songs: average {np.mean([r['cpu_avg'] for r in rows]):.0f} cycles a frame, "
              f"worst frame {max(r['cpu_max'] for r in rows):.0f}")
    print("\n".join("PROBLEM " + p for p in problems) if problems else "all checks passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
