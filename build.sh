#!/bin/sh
# Builds dist/ : sh build.sh
# WATCOM names an Open Watcom 2 folder whose binnt64 or binl64 is on PATH.
# PYTHON names the Python 3 to use.
set -e
export INCLUDE="${WATCOM:?name the Open Watcom 2 folder in WATCOM}/h"
cd "$(dirname "$0")"
mkdir -p build dist
"${PYTHON:-python}" tools/build.py
cd build
wcl -q -bt=dos -ml -ox -wx -we -k8192 -fe=METALENG.EXE ../src/metaleng.c
cp METALENG.EXE ../dist/
