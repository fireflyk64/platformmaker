#!/usr/bin/env bash
# Puts beside the page the files it fetches (and skin.json, for a page that re-skins the cartridge), made from the build: do not edit them by hand.
#   web/game.nes     <- build/game.nes
#   web/level.js     <- tools/level.js
#   web/skin.json    <- build/skin.json: where the pictures and sound are in game.nes (docs/RESKIN.md)
#   web/tables.json  <- { tiles, tilemap, objmap, collision } from build/*.json and tools/tile_collision.json
# usage: make && web/prepare.sh
set -euo pipefail
WEB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NES="$(dirname "$WEB")"
[[ -s "$NES/build/game.nes" && -s "$NES/build/tiles.json" ]] || { echo "no build/game.nes: run make -C $NES first" >&2; exit 1; }
cp "$NES/build/game.nes" "$WEB/game.nes"
cp "$NES/tools/level.js" "$WEB/level.js"
cp "$NES/build/skin.json" "$WEB/skin.json"
node -e '
  const fs = require("fs"), rd = (p) => JSON.parse(fs.readFileSync(p, "utf8"));
  const [nes, out] = process.argv.slice(1);
  fs.writeFileSync(out, JSON.stringify({ tiles: rd(nes + "/build/tiles.json"), tilemap: rd(nes + "/build/tilemap.json"),
    objmap: rd(nes + "/build/objmap.json"), collision: rd(nes + "/tools/tile_collision.json") }));
' "$NES" "$WEB/tables.json"
echo "web: game.nes ($(stat -c %s "$WEB/game.nes") bytes), level.js, tables.json ($(stat -c %s "$WEB/tables.json") bytes)"
