#!/usr/bin/env python3
"""Tests re-skinning (tools/skin.py, tools/skin.ts, examples/, docs/RESKIN.md):
  - examples/reskin.py makes a ROM; with TSC=<path of tsc> examples/reskin.ts is compiled, run, and must make the same bytes
  - the re-skinned ROM runs: the title tune and the level tune sound (and are not the old ones), the picture
    has the new hero's colours, no frame is late
  - a PNG goes in through quantize()
  - the scripts printed in docs/RESKIN.md are the files in examples/
"""
import array, hashlib, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); NES = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
from skin import Skin
def loud(b): a = array.array("h", b); return max(abs(v) for v in a) if a else 0
def is_orange(p): return p[0] > 170 and 90 < p[1] < 170 and p[2] < 90          # console colour $27, the robot's second colour
def play(rom):
    from emu import Nes, labels, A, RIGHT, START
    n = Nes(rom); n.audio = []; m = n.mem; lb = labels()
    n.frame(0, 0, 150); t_audio = b"".join(n.audio); n.audio = []
    n.frame(START, 0, 2); n.frame(0, 0, 100); n.frame(RIGHT, 0, 30); n.frame(RIGHT | A, 0, 14); n.frame(RIGHT, 0, 60)
    g_audio = b"".join(n.audio); im = n.image()
    return dict(title_audio=hashlib.sha1(t_audio).hexdigest(), game_audio=hashlib.sha1(g_audio).hexdigest(), loud=min(loud(t_audio), loud(g_audio)),
                orange=sum(1 for y in range(im.height) for x in range(im.width) if is_orange(im.getpixel((x, y)))),
                late=m[lb["nmi_late"]], alive=m[lb["a_state"]], active=m[0x0103], bank=m[0x0188])
if len(sys.argv) > 2 and sys.argv[1] == "--play":
    print(json.dumps(play(open(sys.argv[2], "rb").read()))); sys.exit(0)
B = os.path.join(NES, "build")
ok = True
def check(what, good, more=""):
    global ok; ok &= bool(good); print("%-58s %s %s" % (what, "ok" if good else "FAILED", more))

subprocess.run([sys.executable, os.path.join(NES, "examples", "reskin.py")], check=True, stdout=subprocess.DEVNULL)
new = open(os.path.join(B, "reskin_py.nes"), "rb").read(); old = open(os.path.join(B, "game.nes"), "rb").read()
check("examples/reskin.py changes the ROM, not its size", new != old and len(new) == len(old))
tsc = os.environ.get("TSC")
if tsc:
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([tsc, "--strict", "--target", "es2022", "--module", "nodenext", "--rewriteRelativeImportExtensions", "--types", "node",
                        "--typeRoots", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(tsc)))), "node_modules", "@types"),
                        "--rootDir", os.path.abspath(NES), "--outDir", d, os.path.join(NES, "examples", "reskin.ts")], check=True)
        subprocess.run(["node", os.path.join(d, "examples", "reskin.js")], check=True, cwd=NES, stdout=subprocess.DEVNULL)
    check("examples/reskin.ts makes the same bytes", open(os.path.join(B, "reskin_ts.nes"), "rb").read() == new)
else: print("(TSC not set: the TypeScript example was not run)")

doc = open(os.path.join(NES, "docs", "RESKIN.md")).read()
for f in ("reskin.py", "reskin.ts"):
    check("docs/RESKIN.md prints examples/" + f, open(os.path.join(NES, "examples", f)).read().strip() in doc)

# a PNG through quantize(): the PC game's ghost becomes the walker, in the red and gold palette
from PIL import Image
s = Skin(old, json.load(open(os.path.join(B, "skin.json"))))
im = Image.open(os.path.join(NES, "art", "noir", "gen", "spr_boo_0.png")).convert("RGBA").resize((16, 16), Image.NEAREST)
pic = s.quantize([[im.getpixel((x, y)) for x in range(16)] for y in range(16)], [0x16, 0x28, 0x0F])
s.set_sprite("GOOMBA1", pic, palette=3)
check("a PNG through quantize() and set_sprite()", s.rom != bytearray(old) and any(v for r in pic for v in r))
try:
    s.set_cell("BRICK", ["0123" * 4] * 15); check("a picture of the wrong size is refused", False)
except ValueError: check("a picture of the wrong size is refused", True)

# a hero with only some of the poses: the others borrow from his, in both players' pages, and never show the old hero
s = Skin(old, json.load(open(os.path.join(B, "skin.json")))); h = s.m["sprites"]["hero"]; F = h["frames"]
for i, f in enumerate(("STAND", "WALK1", "WALK2", "WALK3", "JUMP")): s.set_hero(f, [[1 + i % 3] * 16] * 32, [[1 + i % 3] * 16] * 16)
for k, size in enumerate(("small", "big")):
    show = {f: F[s.rom[h["show"] + len(F) * k + i]] for i, f in enumerate(F)}; steps = list(s.rom[h["steps"] + 3 * k:h["steps"] + 3 * k + 3])
    check("missing poses borrow (%s hero)" % size, set(show.values()) == {"STAND", "WALK1", "WALK2", "WALK3", "JUMP"} and steps == [3, 3, 1]
          and (show["FALL"], show["RUN3"], show["SWIM1"], show["WIN"]) == ("JUMP", "WALK3", "JUMP", "STAND"))
    check("both players have the same pictures (%s hero)" % size, all(s.rom[a:a + 64 * (k + 1)] == s.rom[b:b + 64 * (k + 1)] for a, b in h[size]))
s.set_small("BALL", ["3" * 8] * 8); c = next(c for c in s.m["sprites"]["copies"] if c["first"] <= s.m["sprites"]["small"]["BALL"] <= c["last"])
t = 16 * (s.m["sprites"]["small"]["BALL"] - c["first"])
check("a small sprite is in all of the hero's pages", len(c["offsets"]) > 1 and all(s.rom[o + t:o + t + 16] == b"\xff" * 16 for o in c["offsets"]))

# (one emulator per process: each ROM is played in a process of its own)
a, b = (json.loads(subprocess.run([sys.executable, os.path.abspath(__file__), "--play", os.path.join(B, f)], check=True, capture_output=True, text=True).stdout)
        for f in ("game.nes", "reskin_py.nes"))
check("the re-skinned game starts and plays a level", b["alive"] == 1 and a["alive"] == 1 and b["late"] == 0)
check("its tunes sound, and are new", b["loud"] > 500 and b["title_audio"] != a["title_audio"] and b["game_audio"] != a["game_audio"]
      and b["active"] == 4, "four voices, bank %d" % b["bank"])
check("the new hero's colour is on the screen", b["orange"] > 20 and a["orange"] == 0, "%d pixels" % b["orange"])
print("SKIN ok" if ok else "SKIN FAILED"); sys.exit(0 if ok else 1)
