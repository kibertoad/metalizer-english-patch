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
- `tools/check.py` checks the patch against a copy of the game (see below).
- `tools/vdf.py` and `tools/lz.py` describe the game's archives and its text compression.

## Checking the patch

`METALENG.EXE` checks the player's game when it runs. The build and the release workflow never read the
game.

As extra safety, check every change of the patch against your own installed copy before you commit it:

```sh
python tools/check.py path/to/METALIZE
```

It needs what the build needs, and [rust-dos](https://github.com/dividebysandwich/rust-dos) on `PATH`
or named in `RUST_DOS`. The environment variable `METALIZER` can name the game's folder instead.

The script fails before it builds anything if the folder has no `METAL.VDF` or `METAL1.VDF`, or if
rust-dos or Open Watcom is missing, and says which. Otherwise it builds the patch, and then checks that:

- the texts fit the game: every entry that needs a translation has one, the pilots are in the game's
  order, and no biography is too long
- `METALENG.EXE` patches a copy of the game's archives, and writes the archive that the script expects
- `/U` takes the patch away
- the game is refused if a text table, the pilot file or a menu picture is damaged

Never commit files of the game itself.

## Releasing

Start the [Release workflow](../.github/workflows/release.yml) by hand on GitHub (Actions > Release >
Run workflow), or with:

```sh
gh workflow run release.yml -f version=1.0.0
```

It builds the patch from the chosen branch, tags that commit `v1.0.0`, and publishes a release with
`metalizer-english-patch.zip`. It refuses a version whose tag exists.
