#!/bin/sh
# Builds dist/ : sh build.sh GAME_FOLDER
# WATCOM names an Open Watcom 2 folder whose binnt64 or binl64 is on PATH.
set -e
game=$(cd "${1:?usage: sh build.sh GAME_FOLDER}" && pwd)
cd "$(dirname "$0")"
mkdir -p build dist
python tools/build.py "$game" --vdf build/ENGLISH.VDF
cd build
wcl -q -bt=dos -ml -ox -wx -we -k8192 -fe=METALENG.EXE ../src/metaleng.c
cp METALENG.EXE ../dist/
