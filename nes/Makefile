# make -> build/game.nes     needs cc65 (ca65, ld65), python3 with Pillow, node
TOOLS ?= $(HOME)/dev/nes-tools
CA65  ?= $(TOOLS)/cc65/bin/ca65
LD65  ?= $(TOOLS)/cc65/bin/ld65
PY    ?= python3
NODE  ?= node
LEVELS ?= levels
SRC   = $(wildcard src/*.s) $(wildcard src/*.inc)

all: build/game.nes build/skin.json
# the pictures: from the PC game's art when it is next door (NOIR_ART), else from the copies kept in art/noir/
ART = build/chr.bin build/backdrops.bin build/tiles.inc build/sprites.inc build/tiles.json build/tilemap.json build/objmap.json build/skin_art.json
$(ART) &: tools/art.py tools/skin.py tools/tiles.py tools/tilemap.json tools/objmap.json tools/terrain_use.json
	@mkdir -p build
	$(PY) tools/art.py
build/levels.bin: tools/mklevels.js tools/level.js build/tiles.json build/tilemap.json FORCE
	$(NODE) tools/mklevels.js build/levels.bin $(LEVELS)
# the tunes: made from the MML sources next door when they are there; src/music.inc is the copy that is kept
MML_DIR ?= $(HOME)/dev/mario_editor/reskin/music
build/music.inc: tools/mml2nes.py tools/sndfx.py
	@mkdir -p build
	@if [ -d "$(MML_DIR)" ]; then MML_DIR="$(MML_DIR)" $(PY) tools/mml2nes.py > build/music.log && cp build/music.inc src/music.inc; \
	 else cp src/music.inc build/music.inc; fi
build/main.o: $(SRC) $(ART) build/levels.bin build/music.inc
	$(CA65) -g $(AFLAGS) -I build -I src --bin-include-dir build -o $@ -l build/main.lst src/main.s
build/game.nes: build/main.o nes.cfg
	$(LD65) -C nes.cfg -o $@ -m build/game.map -Ln build/game.lbl --dbgfile build/game.dbg build/main.o
# where the pictures, colours, tunes and sound effects are in the ROM, for re-skinning it (docs/RESKIN.md)
build/skin.json: build/game.nes tools/mkskin.py build/skin_art.json
	$(PY) tools/mkskin.py
# tests: the game run headless in Mesen's libretro core (tools/emu.py)
test: all
	$(PY) tools/mktestlevels.py build/testlevels
	$(MAKE) -s LEVELS=build/testlevels && cp build/game.nes build/test.nes && cp build/game.lbl build/test.lbl
	$(MAKE) -s
	$(PY) tools/t_feat.py
	$(PY) tools/t_link.py
	$(PY) tools/t_chain.py
	$(PY) tools/t_skin.py
	$(NODE) tools/t_level.js
sunny: all
	rm -f build/sunny.nes
	$(PY) skins/sunny.py
clean:
	rm -rf build
FORCE:
.PHONY: all clean test sunny FORCE
