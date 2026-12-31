#!/usr/bin/env bash
# Build the ROM and publish it with the browser page to <pages-repo>/platformmaker/.
# Only that subfolder is touched.  The page loads the Mesen emulator from <pages-repo>/fsub/nes/.
#
# usage: ./deploy-web.sh [--no-push] [pages-repo-dir]      (default ../../fireflyk64.github.io, or $PAGES_DIR)
set -euo pipefail
PUSH=1
if [[ "${1:-}" == "--no-push" ]]; then PUSH=0; shift; fi
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PAGES="$(cd "${1:-${PAGES_DIR:-$HERE/../../fireflyk64.github.io}}" && pwd)"
DEST="$PAGES/platformmaker"
[[ -d "$PAGES/.git" ]] || { echo "not a git checkout: $PAGES" >&2; exit 1; }
[[ -f "$PAGES/fsub/nes/mesen.js" ]] || echo "warning: $PAGES/fsub/nes/mesen.js is missing: the page will have no emulator" >&2

echo "== build"
make -C "$HERE" >/dev/null
"$HERE/web/prepare.sh"

echo "== update $DEST"
git -C "$PAGES" pull --rebase -q
mkdir -p "$DEST"
cp "$HERE"/web/*.html "$HERE"/web/*.js "$HERE"/web/*.css "$HERE"/web/*.json "$HERE"/web/game.nes "$DEST"/ 2>/dev/null || true
cd "$PAGES"
git add platformmaker
if git diff --cached --quiet; then echo "nothing changed"; exit 0; fi
git commit -q -m "Update platformmaker ($(git -C "$HERE" rev-parse --short HEAD))"
git --no-pager show --stat --format=%s HEAD | tail -8
if (( PUSH )); then git push; echo "pushed -> https://$(basename "$PAGES")/platformmaker/"; else echo "committed, not pushed (--no-push)"; fi
