"""Installs the game from its CD in rust-dos, with the patch, as a player does.

    python tools/check_setup.py GAME_FOLDER CD_IMAGE

GAME_FOLDER is an installed Metalizer to compare with, and isn't changed.
CD_IMAGE is the .cue, .ccd or .iso of the (first) CD. METALIZER and
METALIZER_CD can name them instead, and RUST_DOS the rust-dos program, which
must be newer than 1.11.0.

It starts rust-dos/rust-dos.conf with the patch in dist/ and an empty drive C:,
and clicks through the game's installer as docs/rust-dos.md says. Then it checks
that the game's files are the ones of GAME_FOLDER, that the sound is set up, and
that the patch ran after it. Pictures go to build/setup/.
"""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from machine import ROOT, RUST_DOS, Machine

SCREENS = ROOT / "build" / "setup"
SETUP = 8  # how far the installer moves the pointer: a pixel for 8 steps
# Files of the largest installation that are the same in both releases. The two
# have different versions of BATTLE.EXE.
FILES = ("METAL.VDF", "METAL1.VDF", "METAL2.VDF", "METAL3.VDF", "RTM.EXE", "DPMI16BI.OVL", "VID_640.VDR")
# Sound Blaster pro / 16 / AWE, port 220, IRQ 7, DMA 1.
SOUND = bytes.fromhex("0300 0400 2002 0700 0100 007d 0600 0000")


def install(machine, game):
    def click(x, y, wait):
        machine.click(x, y, SETUP)
        time.sleep(wait)

    # The installer in English writes this file into its folder as it starts.
    started = game.parent / "METSETUP" / "VDFSI.DMP"
    for _ in range(60):
        time.sleep(1)
        if started.exists():
            break
    else:
        sys.exit("FAILED: the installer in English didn't start")
    time.sleep(8)
    machine.picture("1-sound.png")
    click(485, 341, 6)  # Sound Blaster pro / 16 / AWE
    for x, y in (371, 207), (467, 277), (439, 347):  # 220, 7, 1
        click(x, y, 4)
    machine.picture("2-card.png")
    click(459, 456, 8)  # OK
    click(357, 456, 14)  # TEST, after which OK comes back
    click(519, 456, 8)  # OK
    machine.picture("3-size.png")
    click(400, 309, 8)  # the largest
    click(500, 139, 7)  # C:
    machine.picture("4-folder.png")
    machine.key("enter")
    # BATTLE.EXE is there early, and the installer can pause between files. So
    # it is done when all files are there and nothing has grown for 6 seconds.
    size = same = 0
    for _ in range(60):
        time.sleep(2)
        now = sum((game / x).stat().st_size for x in FILES if (game / x).is_file())
        same = same + 1 if now == size else 0
        size = now
        if same == 3 and all((game / x).is_file() for x in FILES):
            break
    else:
        machine.picture("5-readme.png")
        sys.exit(f"FAILED: the installer didn't finish in 2 minutes. See the pictures in {SCREENS}")
    time.sleep(4)
    machine.picture("5-readme.png")
    click(290, 456, 4)  # QUIT
    for _ in range(20):
        time.sleep(1)
        if (game / "ENGLISH.VDF").exists():
            break
    time.sleep(8)
    machine.key("esc")
    time.sleep(3)
    machine.picture("6-game.png")


def main():
    if len(sys.argv) > 3:
        sys.exit(__doc__)
    given = sys.argv[1:] + [None, None]
    source, disc = given[0] or os.environ.get("METALIZER"), given[1] or os.environ.get("METALIZER_CD")
    if not source or not all((Path(source) / name).is_file() for name in FILES):
        sys.exit(f"FAILED: no full installation of Metalizer in {source or 'METALIZER (not set)'}. Give its folder as the argument.")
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
        (folder / "game").mkdir()
        shutil.copytree(ROOT / "rust-dos" / "patch", folder / "patch")
        shutil.copytree(ROOT / "dist", folder / "patch", dirs_exist_ok=True)
        config = (ROOT / "rust-dos" / "rust-dos.conf").read_text("ascii")
        assert config.count('"disc/*.cue"') == 1
        config = config.replace('"disc/*.cue"', f'"{Path(disc).resolve().as_posix()}"')
        (folder / "rust-dos.conf").write_text(config, "utf-8")
        game = folder / "game" / "METALIZE"
        machine = Machine(folder, SCREENS)
        try:
            install(machine, game)
        finally:
            machine.stop()
        wrong = [x for x in FILES if not (game / x).is_file() or (game / x).read_bytes() != (Path(source) / x).read_bytes()]
        if wrong:
            sys.exit(f"FAILED: missing or different after the installation: {', '.join(wrong)}. See the pictures in {SCREENS}")
        if not (game / "BATTLE.EXE").is_file():
            sys.exit("FAILED: the installer left no BATTLE.EXE")
        if not (game / "SOUND.CFG").is_file() or (game / "SOUND.CFG").read_bytes() != SOUND:
            sys.exit("FAILED: the sound isn't set up")
        if not (game / "ENGLISH.VDF").is_file():
            sys.exit("FAILED: the patch didn't run after the installer")
        if (folder / "game" / "METSETUP").exists():
            sys.exit("FAILED: the copy of the installer is still there")
    print("The installer and the patch ran. Look at the pictures to see that the game started.")


if __name__ == "__main__":
    main()
