#!/usr/bin/env bash
# Render Markdown to PDF via pandoc -> .tex -> xelatex. Fails on any missing glyph.
# Usage: protocol/render.sh [input.md] [output.pdf]   (env: FONT, MONOFONT)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
in="${1:-$here/protocol.md}"
out="${2:-$here/protocol.pdf}"
font="${FONT:-Times New Roman}"
mono="${MONOFONT:-Menlo}"
build="$here/build"
mkdir -p "$build"
name="$(basename "${out%.pdf}")"
extra=()
if [ -f "$here/references.json" ]; then
  extra+=(--citeproc "--bibliography=$here/references.json" "--csl=$here/vancouver.csl")
fi
pandoc "$in" -s --fail-if-warnings -o "$build/$name.tex" "--resource-path=$here" ${extra[@]+"${extra[@]}"} \
  -V "mainfont=$font" -V "monofont=$mono" -V monofontoptions=HyphenChar=None -V geometry:margin=2.4cm -V fontsize=11pt \
  -V colorlinks=true -V linkcolor=blue -V urlcolor=blue -V "header-includes=\\tolerance=2000"
if ! ( cd "$build" && xelatex -interaction=nonstopmode -halt-on-error "$name.tex" >/dev/null \
       && xelatex -interaction=nonstopmode -halt-on-error "$name.tex" >/dev/null ); then
  echo "FAIL: xelatex error, see $build/$name.log"; exit 1
fi
if grep -q "Missing character" "$build/$name.log"; then
  grep "Missing character" "$build/$name.log" | sort -u
  echo "FAIL: glyphs missing in font '$font'"; exit 1
fi
cp "$build/$name.pdf" "$out"
echo "wrote $out"
