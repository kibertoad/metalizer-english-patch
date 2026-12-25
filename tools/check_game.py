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
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import zlib
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCREENS = ROOT / "build" / "screens"
RUST_DOS = os.environ.get("RUST_DOS") or "rust-dos"
# The game reads the mouse's movements only. How far a movement takes the
# pointer differs between its menus and its other screens.
MENU, CITY = 2.35, 1.5
# Two pictures of one screen differ too, by the mouse pointer and animations.
# Different screens differ in more than this part of their pixels.
SAME = 0.25


def pixels(png):
    """The size of a picture from rust-dos (8-bit RGBA), and its pixels."""
    width, height, *kind = struct.unpack_from(">IIBBBBB", png, 16)
    assert kind == [8, 6, 0, 0, 0], kind
    at, packed = 8, b""
    while at < len(png):
        size, name = struct.unpack_from(">I4s", png, at)
        if name == b"IDAT":
            packed += png[at + 8 : at + 8 + size]
        at += size + 12
    data, row, out = zlib.decompress(packed), width * 4, bytearray()
    above = bytes(row)
    for start in range(0, height * (row + 1), row + 1):
        how, line = data[start], bytearray(data[start + 1 : start + 1 + row])
        for i in range(row):
            a, b, c = (line[i - 4], above[i], above[i - 4]) if i > 3 else (0, above[i], 0)
            nearest = min((a, b, c), key=lambda x: abs(a + b - c - x))
            line[i] = (line[i] + (0, a, b, (a + b) // 2, nearest)[how]) & 255
        out += line
        above = line
    return (width, height), [x for x, in struct.iter_unpack("4s", out)]


def same_screen(one, other):
    (size, a), (other_size, b) = one, other
    return size == other_size and sum(x != y for x, y in zip(a, b)) <= SAME * len(a)


class Machine:
    def __init__(self, folder):
        self.log = open(folder / "out.txt", "w+")
        command = [RUST_DOS, "--config", "rust-dos.conf", "--log", "emulator.log", "--hidden", "--mute"]
        self.process = subprocess.Popen(command + ["--debug-server", "127.0.0.1:0"], cwd=folder, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(100):
            found = re.search(r"127\.0\.0\.1:\d+", (folder / "out.txt").read_text(errors="replace"))
            if found or self.process.poll() is not None:
                break
            time.sleep(0.2)
        if not found:
            self.stop()
            sys.exit("FAILED: rust-dos didn't start:\n" + (folder / "out.txt").read_text(errors="replace"))
        self.host = f"http://{found.group()}"

    def ask(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.host + path, data=data, headers={"content-type": "application/json"})
        return urllib.request.urlopen(request, timeout=60).read()

    def send(self, events):
        self.ask("/api/input/batch", events)

    def key(self, name):
        self.send([{"type": "key", "key": name, "hold_ms": 120}])

    def click(self, x, y, scale):
        """From the top left corner to (x, y) in small steps, and a click."""
        events = [{"type": "mouse", "action": "move", "dx": -120, "dy": -120}, {"type": "wait", "ms": 20}] * 50
        steps = max(x, y) // 15 + 1
        at = [(round(scale * x * i / steps), round(scale * y * i / steps)) for i in range(steps + 1)]
        for (a, b), (c, d) in zip(at, at[1:]):
            events += [{"type": "mouse", "action": "move", "dx": c - a, "dy": d - b}, {"type": "wait", "ms": 25}]
        for action in "down", "up":
            events += [{"type": "wait", "ms": 200}, {"type": "mouse", "action": action, "button": "left"}]
        self.send(events)

    def picture(self, name):
        data = self.ask("/api/screenshot")
        (SCREENS / name).write_bytes(data)
        print(f"saved {SCREENS / name}")
        return data

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.log.close()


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
        shutil.copytree(ROOT / "dist", folder / "patch")
        config = (ROOT / "rust-dos" / "rust-dos.conf").read_text("ascii")
        assert config.count('"disc/*.cue"') == 1
        config = config.replace('"disc/*.cue"', f'"{Path(disc).resolve().as_posix()}"')
        (folder / "rust-dos.conf").write_text(config, "utf-8")
        machine = Machine(folder)
        try:
            play(machine, folder / "game" / "METALIZE" / "ENGLISH.VDF")
        finally:
            machine.stop()
    print("The game started and showed three screens. Look at the pictures to see that they are the right ones.")


if __name__ == "__main__":
    main()
