#!/usr/bin/env python3
"""Makes build/sunny.nes: the cartridge in the Sunny skin.  python3 skins/sunny.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); NES = os.path.join(HERE, ".."); sys.path[:0] = [HERE, os.path.join(NES, "tools")]
from skin import Skin
import cast, world, sky, tunes
s = Skin(open(os.path.join(NES, "build/game.nes"), "rb").read(), json.load(open(os.path.join(NES, "build/skin.json"))))
cast.apply(s); world.apply_cells(s)
world.apply_brushes(s, os.path.join(NES, "build/game.lbl"), json.load(open(os.path.join(NES, "build/tiles.json")))["editor_palette"])
sky.apply(s); tunes.apply(s)
open(os.path.join(NES, "build/sunny.nes"), "wb").write(s.rom); print("build/sunny.nes")
