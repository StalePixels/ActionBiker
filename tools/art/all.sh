#!/bin/sh
# Paints every picture again and makes its mask. It needs Pillow and original/.
# PYTHON is the Python to use.
set -e
cd "$(dirname "$0")/../.."
: "${PYTHON:=python3}"
$PYTHON -B tools/art/palette.py
for p in tiles sprites things screens; do
    $PYTHON -B tools/art/$p.py &
done
wait
$PYTHON -B tools/masks.py palette common art/small/a.png
$PYTHON -B tools/masks.py palette sprites art/bike/solo_left.png
$PYTHON -B tools/masks.py palette loading art/loading/screen.png
$PYTHON -B tools/masks.py palette advert art/advert/screen.png
$PYTHON -B tools/masks.py make
$PYTHON -B tools/masks.py check
