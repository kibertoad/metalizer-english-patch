"""Starts the patched game in rust-dos, for a look at it.

    python tools/check_game.py GAME_FOLDER [CD_IMAGE]

GAME_FOLDER is an installed Metalizer, and isn't changed. CD_IMAGE is the .cue,
.ccd or .iso of its (first) CD. METALIZER and METALIZER_CD can name them
instead, and RUST_DOS the rust-dos program, which must be newer than 1.11.0.

It puts a copy of the game, the patch in dist/ and rust-dos/rust-dos.conf
together as the release does, starts that, and saves pictures of the main menu,
the city and a pilot's biography to build/screens/. It fails if the game
doesn't start or stays on one screen. Whether the pictures show the right
screens and texts is for you to see.
"""
import os
import shutil
import sys
import tempfile
import time
from itertools import combinations
from pathlib import Path

from machine import ROOT, RUST_DOS, Machine, pixels, same_screen

SCREENS = ROOT / "build" / "screens"
# The game reads the mouse's movements only. How far a movement takes the
# pointer differs between its menus and its other screens.
MENU, CITY = 2.35, 1.5


def play(machine, made):
    for _ in range(40):
        time.sleep(1)
        if made.exists():
            break
    else:
        sys.exit("FAILED: the patch wrote no ENGLISH.VDF")
    time.sleep(8)
    machine.key("esc")
    time.sleep(3)
    pictures = [machine.picture("1-menu.png")]
    machine.click(470, 118, MENU)  # NEW CAMPAIGN
    time.sleep(3)
    machine.click(470, 183, MENU)  # Easy
    time.sleep(4)
    machine.key("esc")  # the film
    time.sleep(4)
    pictures.append(machine.picture("2-city.png"))
    machine.click(370, 280, CITY)  # Quarters
    time.sleep(3)
    machine.click(225, 342, CITY)  # Vidphone
    time.sleep(3)
    machine.click(610, 308, CITY)  # the pilots
    time.sleep(3)
    machine.click(210, 135, CITY)  # Val Gordon
    time.sleep(3)
    pictures.append(machine.picture("3-biography.png"))
    if any(same_screen(a, b) for a, b in combinations(map(pixels, pictures), 2)):
        sys.exit("FAILED: the game stayed on one screen, see the pictures")


def main():
    if len(sys.argv) > 3:
        sys.exit(__doc__)
    given = sys.argv[1:] + [None, None]
    source, disc = given[0] or os.environ.get("METALIZER"), given[1] or os.environ.get("METALIZER_CD")
    if not source or not (Path(source) / "BATTLE.EXE").is_file():
        sys.exit(f"FAILED: no installed Metalizer in {source or 'METALIZER (not set)'}. Give its folder as the argument.")
    if not disc or not Path(disc).is_file():
        sys.exit(f"FAILED: no CD image {disc or 'in METALIZER_CD (not set)'}. Give it as the second argument.")
    if not shutil.which(RUST_DOS):
        sys.exit(f"FAILED: can't find {RUST_DOS}. Put rust-dos on PATH, or name the program in RUST_DOS.")
    if not (ROOT / "dist" / "METALENG.EXE").is_file():
        sys.exit("FAILED: dist/ has no patch. Run tools/check.py first, which builds it.")

    shutil.rmtree(SCREENS, ignore_errors=True)
    SCREENS.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        folder = Path(folder)
        skip = shutil.ignore_patterns("ENGLISH.VDF", "RDPATCH.TXT")
        shutil.copytree(source, folder / "game" / "METALIZE", ignore=skip)
        shutil.copytree(ROOT / "rust-dos" / "patch", folder / "patch")
        shutil.copytree(ROOT / "dist", folder / "patch", dirs_exist_ok=True)
        config = (ROOT / "rust-dos" / "rust-dos.conf").read_text("ascii")
        assert config.count('"disc/*.cue"') == 1
        config = config.replace('"disc/*.cue"', f'"{Path(disc).resolve().as_posix()}"')
        (folder / "rust-dos.conf").write_text(config, "utf-8")
        machine = Machine(folder, SCREENS)
        try:
            play(machine, folder / "game" / "METALIZE" / "ENGLISH.VDF")
        finally:
            machine.stop()
    print("The game started and showed three screens. Look at the pictures to see that they are the right ones.")


if __name__ == "__main__":
    main()
