#!/bin/sh
# Builds dist/ : sh build.sh [GAME_FOLDER]
# With an installed game, also makes build/ENGLISH.VDF to compare with the
# patch program's. WATCOM names an Open Watcom 2 folder whose binnt64 or binl64
# is on PATH. PYTHON names the Python 3 to use.
set -e
export INCLUDE="${WATCOM:?name the Open Watcom 2 folder in WATCOM}/h"
game=${1:+$(cd "$1" && pwd)}
cd "$(dirname "$0")"
mkdir -p build dist
if [ -n "$game" ]; then
    "${PYTHON:-python}" tools/build.py --game "$game" --vdf build/ENGLISH.VDF
else
    "${PYTHON:-python}" tools/build.py
fi
cd build
wcl -q -bt=dos -ml -ox -wx -we -k8192 -fe=METALENG.EXE ../src/metaleng.c
cp METALENG.EXE ../dist/
