"""Checks the patch against a local copy of the game. Run it before a commit.

    python tools/check.py [GAME_FOLDER]

GAME_FOLDER is an installed Metalizer (the folder with METAL.VDF), and isn't
changed. Without it, the environment variable METALIZER names the folder.
RUST_DOS names the rust-dos program to use, if it isn't on PATH.

It builds the patch as build.sh does, runs METALENG.EXE in rust-dos on a copy
of the game's archives, and compares the ENGLISH.VDF with one made here in
Python. Then it takes the patch away again, and damages each part of the game
that METALENG.EXE has to check, which it must refuse.
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import lz
import vdf
from build import ENTRIES, LABELS, MAX_PILOT, NEEDED, PREFIX, ROOT, briefings, interface, pilots

ENGLISH = 1022  # the English table matches the German one up to here
INDEX = 64002  # where the table's offsets start
MENU = ("CAMP", "LOAD", "MPG", "QUIT", "SOUND", "SPG")
ARCHIVES = ("METAL.VDF", "METAL1.VDF")
# The parts of the game that METALENG.EXE checks before it writes anything.
CHECKED = (("METAL.VDF", "DAT", "TEXT_D.DAT"), ("METAL1.VDF", "DAT", "TEXT_E.DAT"), ("METAL1.VDF", "WARRIOR", "E_PILOT.MPS"))


def table(data, count):
    w = struct.unpack_from("<2019H", data, INDEX)
    return [data[w[i] : w[i + 1]] for i in range(count)]


def pilot_entries(mps):
    """The parts of a pilot file: each entry's bytes before its biography,
    and the biography."""
    end = struct.unpack_from("<I", mps, 0x104)[0]
    starts = list(struct.unpack_from("<50I", mps, 0x10A)) + [end]
    out = []
    for a, b in zip(starts, starts[1:]):
        entry = mps[a:b]
        found = []
        for at in range(max(0, len(entry) - 2000), len(entry) - 20):
            if struct.unpack_from("<H", entry, at)[0] == len(entry) - at - 2:
                try:
                    text, used = lz.expand(entry, at + 2)
                except ValueError:
                    continue
                if used >= len(entry) - 1 and text.startswith(b"\x05Callsign:"):
                    found.append((entry[:at], text))
        assert len(found) == 1
        out.append(found[0])
    return out


def expected(folder):
    """The ENGLISH.VDF for the game in the folder."""
    texts, missions, bios = interface(), briefings(), pilots()
    update, base = vdf.read(folder / "METAL.VDF"), vdf.read(folder / "METAL1.VDF")
    german, english = update["DAT", "TEXT_D.DAT"], base["DAT", "TEXT_E.DAT"]
    mps = base["WARRIOR", "E_PILOT.MPS"]
    old, final = table(german, ENTRIES), table(english, ENGLISH)

    needed = {i for i, x in enumerate(final) if b"'" in x and x != old[i]}
    needed |= {i for i in range(ENGLISH, 1033) if old[i].strip()}
    assert needed == NEEDED, ("NEEDED should be", sorted(needed))

    final += old[ENGLISH:]
    final[PREFIX] = b"D_"
    for i, x in enumerate(old):
        for label, translation in LABELS.items():
            if x.startswith(label.encode() + b"\x03"):
                assert i not in texts, i
                final[i] = translation.encode() + x[len(label) :]
    for i, text in texts.items():
        final[i] = old[i][: len(old[i]) - len(old[i].lstrip(b" "))] + text
    words = list(struct.unpack_from("<2019H", german, INDEX))
    body = b""
    for i, text in enumerate(final):
        words[i] = len(body)
        body += text
    words[ENTRIES] = len(body)
    # 16 empty lines of 80 characters after the texts, which the game fills.
    for i in range(16):
        words[1999 + i] = len(body) + 80 * i
    new_table = body.ljust(INDEX, b"\0") + struct.pack("<2019H", *words)

    out, starts = bytearray(mps[:0x10A] + bytes(200)), []
    for (before, was), (name, text) in zip(pilot_entries(mps), bios):
        assert name == before[1 : 1 + before[0]].decode("cp437"), name
        head = re.match(rb"(?s).*?\r\nAge.*?\r\nKills[^\r]*(\r\n)+", was).group()
        assert len(head + text) <= MAX_PILOT, (name, len(head + text))
        # The head is the first 8 items: a run of all but 7 bytes, and these.
        data = b"\x80" + struct.pack("<H", len(head) - 7 - 16 << 4) + head + lz.compress(text)
        assert lz.expand(data) == (head + text, len(data))
        starts.append(len(out))
        out += before + struct.pack("<H", len(data)) + data
    struct.pack_into("<50I", out, 0x10A, *starts)
    struct.pack_into("<I", out, 0x104, len(out))

    files = {("DAT", "TEXT_D.DAT"): new_table}
    for name in MENU:
        files["ICONS", f"D_{name}.PUT"] = base["ICONS", f"E_{name}.PUT"]
    for name, data in missions.items():
        files["MISSION", name] = data
    files["WARRIOR", "D_PILOT.MPS"] = bytes(out) + mps[-4:]
    return vdf.write(files)


def patch(folder, *args):
    """Runs METALENG.EXE on folder/METALIZE: its exit code and what it says."""
    command = [os.environ.get("RUST_DOS", "rust-dos"), "run", "-d", str(folder)]
    command += ["C:\\METALIZE\\METALENG.EXE", "C:\\METALIZE", *args]
    done = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    return done.returncode, (done.stdout + done.stderr).decode("cp437")


def check(ok, what, said=""):
    if not ok:
        sys.exit(f"FAILED: {what}\n{said}")
    print(f"ok: {what}")


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("METALIZER")
    if len(sys.argv) > 2 or not source:
        sys.exit(__doc__)
    source = Path(source)
    subprocess.run(["sh", "build.sh"], cwd=ROOT, check=True, env={**os.environ, "PYTHON": sys.executable})
    wanted = expected(source)
    check(True, "the texts fit the game")

    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        game = Path(folder) / "METALIZE"
        game.mkdir()
        for name in ARCHIVES:
            shutil.copyfile(source / name, game / name)
        for name in ("METALENG.EXE", "METALENG.DAT"):
            shutil.copyfile(ROOT / "dist" / name, game / name)
        before = sorted(x.name for x in game.iterdir())
        made = game / "ENGLISH.VDF"

        code, said = patch(folder)
        check(code == 0 and made.exists(), "METALENG.EXE patches the game", said)
        check(made.read_bytes() == wanted, "its ENGLISH.VDF is the expected one")
        for name in ARCHIVES:
            check((game / name).read_bytes() == (source / name).read_bytes(), f"{name} is unchanged")
        code, said = patch(folder, "/U")
        check(code == 0 and sorted(x.name for x in game.iterdir()) == before, "/U takes the patch away", said)

        for archive, *entry in CHECKED:
            whole = (source / archive).read_bytes()
            part = vdf.read(source / archive)[tuple(entry)]
            damaged = bytearray(whole)
            damaged[whole.index(part) + len(part) // 2] ^= 1
            (game / archive).write_bytes(damaged)
            code, said = patch(folder)
            refused = code == 1 and "another version of the game" in said
            check(refused and sorted(x.name for x in game.iterdir()) == before, f"a damaged {entry[1]} is refused", said)
            (game / archive).write_bytes(whole)
    print("The patch works on this copy of the game.")


if __name__ == "__main__":
    main()
