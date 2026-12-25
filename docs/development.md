# Working on the patch

## Changing the texts

The texts are in [`text`](../text): `interface.txt`, `briefings.txt`, `pilots.txt` and
`installer.txt`. The start of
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
- `tools/buttons.py` draws the two buttons of the installer that the disc has in German only.
- `src/metaleng.c` is the DOS program.
- `tools/check.py` checks the patch against a copy of the game (see below).
- `tools/check_game.py` starts the patched game, for a look at it (see below).
- `tools/check_setup.py` installs the game from its CD with the patch (see below).
- `tools/machine.py` runs rust-dos for these two.
- `rust-dos` has the configuration and the folders for players who use rust-dos.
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
- `/I` makes the expected copy of the installer, and refuses damaged files and a folder that is there
  already
- `/C` deletes that copy, and only a folder that `/I` made

The last two need the installer's files as they are on the CD. An installation that was made in English has
changed ones, so the script says that it skips these checks. Use one that was made with the German installer.

### In the game

`tools/check_game.py` puts a copy of the game together with `dist` and `rust-dos/rust-dos.conf`, as the
release does. It starts that in rust-dos, and saves pictures of the main menu, the city and a pilot's
biography to `build/screens`:

```sh
python tools/check_game.py path/to/METALIZE path/to/CD1.cue
```

It takes about a minute, and needs a rust-dos newer than 1.11.0. `METALIZER_CD` can name the CD image
instead. The script fails if the game doesn't start or stays on one screen. Look at the pictures to see
whether the screens and texts are right. Run it when you change the pilots, the interface texts,
`src/metaleng.c` or `rust-dos/rust-dos.conf`.

### The installation

`tools/check_setup.py` installs the game from its CD, with the patch, as a player does:

```sh
python tools/check_setup.py path/to/METALIZE path/to/CD1.cue
```

It starts `rust-dos/rust-dos.conf` with an empty drive C:, clicks through the English installer, and lets the
patch and the game start. It fails if the game's files differ from the ones in `path/to/METALIZE` (the
installer's largest size), if the sound isn't set up, or if the patch didn't run. It saves pictures to
`build/setup`. Look at the last one to see that the game started. It takes about two minutes and needs what
`tools/check_game.py` needs. Run it when you change `rust-dos`, `text/installer.txt`, `tools/buttons.py`,
`src/metaleng.c` or the steps in [rust-dos.md](rust-dos.md#the-games-installer).

Never commit files of the game itself, or pictures of it from these checks.

## Releasing

Start the [Release workflow](../.github/workflows/release.yml) by hand on GitHub (Actions > Release >
Run workflow), or with:

```sh
gh workflow run release.yml -f version=1.0.0
```

It builds the patch from the chosen branch, tags that commit `v1.0.0`, and publishes a release with
`metalizer-english-patch.zip` (the patch) and `metalizer-english-rust-dos.zip` (the patch with the folder
`rust-dos`). It refuses a version whose tag exists.
