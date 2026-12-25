"""Builds dist/METALENG.DAT from the texts in text/.

    python tools/build.py [--game GAME_FOLDER --vdf OUT]

What the texts need of the game, METALENG.EXE reads from the player's
installation, so the build needs no copy of it.

--vdf also writes the ENGLISH.VDF that METALENG.EXE should make, so that the two
can be compared, and checks the texts against the game. It needs an installed
Metalizer (the folder with METAL.VDF), which isn't changed.
"""
import argparse
import re
import struct
import zlib
from pathlib import Path

import lz
import vdf

ROOT = Path(__file__).resolve().parent.parent
ENTRIES = 1044  # in the updated German text table (METAL.VDF)
ENGLISH = 1022  # the English table matches it up to here
INDEX = 64002  # where the table's offsets start
PREFIX = 904  # "D_": which language's files the game opens
MENU = ("CAMP", "LOAD", "MPG", "QUIT", "SOUND", "SPG")
# The longest texts of the German game. Nothing says what the game has room for.
MAX_BRIEFING, MAX_PILOT = 1181, 1658
# Labels of the weapon data, which are followed by a tab position and a number.
LABELS = {"Schadensklasse": "Damage class", "Gewicht": "Weight", "Standard-Reichweite": "Standard range"}
# Entries that interface.txt must have: the disc's English ones with an
# apostrophe, which the larger fonts lack, and those that only the German
# update has. --game checks this list.
NEEDED = {107, 417, 437, *range(1022, 1025), *range(1028, 1033)}


def sections(name):
    """The "## " sections of a text file: (heading, lines)."""
    out = []
    for line in (ROOT / "text" / name).read_text("utf-8").splitlines():
        if line.startswith("## "):
            out.append((line[3:], []))
        elif out:
            out[-1][1].append(line)
    return out


def game_text(lines):
    while lines and not lines[-1]:
        lines = lines[:-1]
    return "\r\n".join(lines + [""]).encode("ascii")


def interface():
    """The entries that replace the disc's English ones, by number. The game's
    indent isn't in them."""
    out = {}
    for line in (ROOT / "text" / "interface.txt").read_text("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        number, text = line.split("|", 1)
        i = int(number)
        assert i not in out and i != PREFIX and i < ENTRIES, line
        assert "'" not in text, ("the larger fonts have no apostrophe", line)
        out[i] = text.replace("~", " " * 30).encode("ascii")
        assert len(out[i]) < 256, line
    assert NEEDED <= set(out), ("interface.txt lacks", sorted(NEEDED - set(out)))
    return out


def briefings():
    out = {}
    for number, lines in sections("briefings.txt"):
        head = b""
        for text in lines[:5]:
            assert text and len(text) <= 50, (number, text)
            head += bytes([len(text)]) + text.encode("ascii").ljust(50, b"\x1a")
        text = game_text(lines[5:])
        assert len(text) <= MAX_BRIEFING, (number, len(text))
        out[f"D_MI{number}.MMT"] = head + lz.compress(text)
    return out


def pilots():
    """The biographies: (pilot's name, text after the callsign, age and kills)."""
    out = []
    for n, (heading, lines) in enumerate(sections("pilots.txt")):
        number, name = heading.split(" ", 1)
        assert int(number) == n, heading
        # A blank line between the paragraphs, as in the German game.
        out.append((name, game_text([x for line in lines for x in (line, "")])))
    assert len(out) == 50
    return out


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


def expected(folder, texts, missions, bios):
    """The ENGLISH.VDF for the game in the folder."""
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", type=Path)
    ap.add_argument("--vdf", type=Path)
    args = ap.parse_args()
    if bool(args.game) != bool(args.vdf):
        ap.error("--game and --vdf go together")
    texts, missions, bios = interface(), briefings(), pilots()

    dat = struct.pack("<HB", len(missions), len(LABELS))
    for pair in LABELS.items():
        for label in pair:
            assert len(label) < 32, label
            dat += label.encode("ascii").ljust(32, b"\0")
    dat += struct.pack("<H", len(texts))
    for i, text in sorted(texts.items()):
        dat += struct.pack("<HB", i, len(text)) + text
    for name, data in sorted(missions.items()):
        dat += name.encode().ljust(12) + struct.pack("<H", len(data)) + data
    dat += struct.pack("<H", len(bios))
    for _, text in bios:
        data = lz.compress(text)
        dat += struct.pack("<H", len(data)) + data
    dat = b"METALENG3\0" + struct.pack("<I", zlib.crc32(dat)) + dat
    (ROOT / "dist").mkdir(exist_ok=True)
    (ROOT / "dist" / "METALENG.DAT").write_bytes(dat)
    print(f"METALENG.DAT: {len(texts)} entries, {len(missions)} briefings, {len(bios)} biographies, {len(dat)} bytes")

    if args.vdf:
        args.vdf.write_bytes(expected(args.game, texts, missions, bios))


if __name__ == "__main__":
    main()
