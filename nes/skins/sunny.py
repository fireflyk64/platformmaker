#!/usr/bin/env python3
"""Makes build/sunny.nes: the cartridge in the Sunny skin.  python3 skins/sunny.py"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); NES = os.path.join(HERE, ".."); sys.path[:0] = [HERE, os.path.join(NES, "tools")]
from skin import Skin
import cast, world, sky, tunes
if __name__ == "__main__":
    s = Skin(open(os.path.join(NES, "build/game.nes"), "rb").read(), json.load(open(os.path.join(NES, "build/skin.json"))))
    cast.apply(s); world.apply_cells(s)
    world.apply_brushes(s, os.path.join(NES, "build/game.lbl"), json.load(open(os.path.join(NES, "build/tiles.json")))["editor_palette"])
    sky.apply(s); tunes.apply(s)
    print("coins with the wall behind them:", ", ".join("%s $%02X" % (t, c) for t, c in s.see_through().items()))
    out = os.path.join(NES, "build/sunny.nes"); open(out, "wb").write(s.rom)
    subprocess.run([os.environ.get("NODE", "node"), os.path.join(HERE, "critters.js"), out, out], check=True); print("build/sunny.nes")
