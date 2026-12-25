# Working on the patch

## Changing the texts

The texts are in [`text`](../text): `interface.txt`, `briefings.txt` and `pilots.txt`. The start of
each file describes its format. The biography screen doesn't show double quotes.

## Building

Building needs Python 3 and [Open Watcom 2](https://github.com/open-watcom/open-watcom-v2). Set
`WATCOM` to Open Watcom's folder and put its `binnt64` (Windows) or `binl64` (Linux) on `PATH`. If
Python isn't called `python`, name it in `PYTHON`.

```sh
sh build.sh
```

This writes `METALENG.EXE` and `METALENG.DAT` to `dist`, which isn't committed. It needs no copy of the
game: `METALENG.EXE` reads what it needs from the player's installation when it runs.

- `tools/build.py` packs the texts into `METALENG.DAT`.
- `src/metaleng.c` is the DOS program.
- `tools/vdf.py` and `tools/lz.py` describe the game's archives and its text compression.

## Checking a build

With an installed game, the build also checks the texts against it (such as the order of the pilots and
the length of their biographies) and makes the archive that the DOS program should write:

```sh
sh build.sh path/to/METALIZE
```

Run `METALENG.EXE` on a copy of the game, and compare its `ENGLISH.VDF` with `build/ENGLISH.VDF`. The
two must be identical. Do this before a release, as the workflow has no game to check with.

Never commit files of the game itself.

## Releasing

Start the [Release workflow](../.github/workflows/release.yml) by hand on GitHub (Actions > Release >
Run workflow), or with:

```sh
gh workflow run release.yml -f version=1.0.0
```

It builds the patch from the chosen branch, tags that commit `v1.0.0`, and publishes a release with
`metalizer-english-patch.zip`. It refuses a version whose tag exists.
