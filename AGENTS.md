# Instructions for agents

## Check the patch before each commit

Before you commit any change to `src/`, `text/`, `tools/` or `build.sh`, run

```sh
python tools/check.py path/to/METALIZE
```

with the folder of an installed Metalizer, and commit only when it ends with "The patch works on this
copy of the game." It builds the patch and tries it on a copy of the game's archives. What it needs is
in [docs/development.md](docs/development.md#checking-the-patch). If there is no copy of the game on the
machine, say so instead of skipping the check silently.

After a change to the pilots, the interface texts, `src/metaleng.c` or `rust-dos/rust-dos.conf`, also run
`python tools/check_game.py path/to/METALIZE path/to/CD1.cue` and look at the pictures that it saves.

After a change to `rust-dos`, `text/installer.txt`, `tools/buttons.py`, `src/metaleng.c` or the installer
steps in `docs/rust-dos.md`, also run `python tools/check_setup.py path/to/METALIZE path/to/CD1.cue`, which
installs the game from its CD, and look at the pictures that it saves: only they show whether the game
started.

## Where validation belongs

- `METALENG.EXE` reads what it needs from the player's game, and validates the game, when the player
  runs it.
- The build (`build.sh`, `tools/build.py`) and the release workflow never read the game, and must work
  without it. Don't commit data extracted from the game to help the build.
- `tools/check.py` is extra safety for whoever changes the patch. When `METALENG.EXE` learns to read or
  check something else, extend the script to cover it.

## Other rules

- Never commit files of the game, or built files (`dist/`, `build/`).
- `README.md` is for players. Building, internals and anything else for people who work on the patch go
  in `docs/`.
