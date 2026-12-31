#!/usr/bin/env python3
"""The cartridge's sound next to the PC game's own renderings (nobody can listen in a test,
so this measures what can be measured). Needs ffmpeg, the .wav files tools/sndcheck.py writes
into build/, and mario_editor/reskin/audio/*.ogg.

Songs: the harmony over time. Both recordings are cut into quarter-second frames and each
frame's spectrum is folded into the twelve pitch classes; the two "chromagrams" are compared
frame by frame (1.0 = the same notes at the same time). Next to it the same number with the PC
recording moved by half its length (what an unrelated tune scores) and the time shift at
which the two fit best (0 = in step: same tempo, same loop).

Sound effects: how long each sounds (to 30 dB under its peak), and the pitch it starts and
ends on where it has one.

    python3 tools/sndcompare.py
"""
import os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NES = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mml2nes as M
import sndfx

BUILD = os.path.join(NES, "build")
PC = os.environ.get("PC_AUDIO", os.path.join(os.path.dirname(M.MUSIC_DIR), "audio"))
RATE = 22050
import json
EXP = json.load(open(os.path.join(BUILD, "music_expect.json"))) if os.path.exists(os.path.join(BUILD, "music_expect.json")) else {}


def load(path):
    raw = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(RATE),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0


def chroma(x, win=8192, hop=RATE // 4):
    n = max(0, (len(x) - win) // hop + 1)
    freqs = np.fft.rfftfreq(win, 1.0 / RATE)
    keep = (freqs >= 60) & (freqs <= 2500)
    pc = np.round(12 * np.log2(freqs[keep] / 440.0)).astype(int) % 12
    out = np.zeros((n, 12))
    w = np.hanning(win)
    for i in range(n):
        s = np.abs(np.fft.rfft(x[i * hop:i * hop + win] * w))[keep] ** 2
        np.add.at(out[i], pc, s)
    norm = np.linalg.norm(out, axis=1, keepdims=True)
    return out / np.maximum(norm, 1e-12)


def alike(a, b):
    n = min(len(a), len(b))
    return float(np.mean(np.sum(a[:n] * b[:n], axis=1))) if n else 0.0


def songs():
    rows, poor = [], []
    for sid, music, fname, *_ in M.SONGS:
        nes_path, pc_path = os.path.join(BUILD, f"snd_{sid.lower()}.wav"), os.path.join(PC, fname + ".ogg")
        if not (os.path.exists(nes_path) and os.path.exists(pc_path)):
            print(f"{sid:<11} (no recording)")
            continue
        nes, pc = load(nes_path), load(pc_path)
        if EXP.get(sid, {}).get("loop", True):
            while len(pc) < len(nes):              # the PC file is one pass of a loop
                pc = np.concatenate([pc, pc])
        else:                                      # a jingle: its own length (the PC's reverb tail left out)
            n = int(EXP[sid]["ticks"] * EXP[sid]["frames_per_tick"] / M.FRAME_HZ * RATE)
            nes, pc = nes[:n], pc[:n]
        a, b = chroma(nes), chroma(pc)
        same = alike(a, b)
        half = max(1, int(len(load(pc_path)) / (RATE // 4) / 2))
        other = alike(a, np.roll(b, half, axis=0))
        # the best fit within half a second either way, in 1/16 s steps
        best, lag = -1.0, 0
        for k in range(-8, 9):
            d = k * RATE // 16
            x = nes[d:] if d >= 0 else np.concatenate([np.zeros(-d), nes])
            v = alike(chroma(x), b)
            if v > best:
                best, lag = v, k / 16.0
        rows.append((sid, same, other, lag))
        flag = "" if same >= other + 0.08 or same > 0.8 else "   <-- no better than a shifted copy"
        if flag:
            poor.append(sid)
        print(f"{sid:<11} {fname:<22} same notes at the same time {same:.2f}   shifted by half {other:.2f}   best fit at {lag:+.2f} s{flag}")
    if rows:
        print(f"songs: mean {np.mean([r[1] for r in rows]):.2f} (shifted copies {np.mean([r[2] for r in rows]):.2f}); "
              f"{sum(1 for r in rows if abs(r[3]) <= 0.13)} of {len(rows)} fit best within an eighth of a second of their start")
    return poor


def span(x):
    """seconds from the first to the last moment within 30 dB of the peak"""
    e = np.abs(x)
    k = np.nonzero(e >= e.max() * 10 ** (-30 / 20.0))[0]
    return (k[-1] - k[0]) / float(RATE) if len(k) else 0.0, (k[0] if len(k) else 0)


def pitch(x):
    """the strongest partial of a short stretch (Hz), 0 when it is noise"""
    if len(x) < 256:
        return 0.0
    s = np.abs(np.fft.rfft(x * np.hanning(len(x)), 8192))
    f = np.fft.rfftfreq(8192, 1.0 / RATE)
    s[f < 40] = 0
    k = int(np.argmax(s))
    return float(f[k]) if s[k] > 6 * np.median(s[s > 0]) else 0.0


def effects():
    print("sound effects: seconds it sounds (PC / NES), strongest pitch at the start and at the end (Hz; 0 = noise)")
    for name, src, fn in sndfx.SFX:
        pc_name = src.split()[0]
        nes_path, pc_path = os.path.join(BUILD, f"sfx_{name.lower()}.wav"), os.path.join(PC, pc_name + ".ogg")
        if not (os.path.exists(nes_path) and os.path.exists(pc_path)):
            print(f"  {name:<10} (no recording)")
            continue
        out = []
        for path in (pc_path, nes_path):
            x = load(path)
            d, k0 = span(x)
            body = x[k0:k0 + int(d * RATE) + 1]
            w = int(0.04 * RATE)
            out.append((d, pitch(body[:w]), pitch(body[-w:])))
        (dp, ps, pe), (dn, ns, ne) = out
        print(f"  {name:<10} {pc_name:<15} {dp:5.2f} / {dn:5.2f} s   start {ps:6.0f} / {ns:6.0f}   end {pe:6.0f} / {ne:6.0f}")


if __name__ == "__main__":
    poor = songs()
    effects()
    sys.exit(1 if poor else 0)
