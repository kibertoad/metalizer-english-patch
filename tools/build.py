"""Builds dist/METALENG.DAT from the texts in text/.

    python tools/build.py GAME_FOLDER [--vdf OUT]

GAME_FOLDER is an installed Metalizer (the folder with METAL.VDF), which isn't
changed. The build reads the entries' control codes and the head of each
biography (callsign, age, kills) from it.

--vdf also writes the ENGLISH.VDF that METALENG.EXE makes, so that the two can
be compared.
"""
import argparse
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402
import vdf  # noqa: E402

ENTRIES = 1044  # in the updated German text table (METAL.VDF)
ENGLISH = 1022  # the English table matches it up to here
PREFIX = 904  # "D_": which language's files the game opens
INDEX = 64002  # where the table's offsets start
MENU = ("CAMP", "LOAD", "MPG", "QUIT", "SOUND", "SPG")
# Labels of the weapon data, which are followed by a tab position and a number.
LABELS = {"Schadensklasse": "Damage class", "Gewicht": "Weight", "Standard-Reichweite": "Standard range"}
# The longest texts of the German game. Nothing says what the game has room for.
MAX_BRIEFING, MAX_PILOT = 1181, 1658


def table(data, count):
    w = struct.unpack_from("<2019H", data, INDEX)
    return [data[w[i] : w[i + 1]] for i in range(count)]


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


def interface(german):
    """The entries that replace the disc's English ones, by number."""
    out = {}
    for i, old in enumerate(german):
        for label, english in LABELS.items():
            if old.startswith(label.encode() + b"\x03"):
                out[i] = english.encode() + old[len(label) :]
    for line in (ROOT / "text" / "interface.txt").read_text("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        number, text = line.split("|", 1)
        i = int(number)
        assert i not in out and i != PREFIX and i < ENTRIES, line
        old = german[i]
        out[i] = old[: len(old) - len(old.lstrip(b" "))] + text.replace("~", " " * 30).encode("ascii")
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


def pilots(mps):
    entries, texts = pilot_entries(mps), sections("pilots.txt")
    assert len(texts) == 50
    out = []
    for n, ((before, old), (heading, lines)) in enumerate(zip(entries, texts)):
        name = before[1 : 1 + before[0]].decode("cp437")
        assert heading == f"{n} {name}", (heading, name)
        head = re.match(rb"(?s).*?\r\nAge.*?\r\nKills[^\r]*(\r\n)+", old).group()
        # A blank line between the paragraphs, as in the German game.
        text = head + game_text([x for line in lines for x in (line, "")])
        assert len(text) <= MAX_PILOT, (heading, len(text))
        out.append((len(before), lz.compress(text)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game", type=Path)
    ap.add_argument("--vdf", type=Path)
    args = ap.parse_args()
    update, base = vdf.read(args.game / "METAL.VDF"), vdf.read(args.game / "METAL1.VDF")
    german, english = update["DAT", "TEXT_D.DAT"], base["DAT", "TEXT_E.DAT"]
    mps = base["WARRIOR", "E_PILOT.MPS"]

    texts, missions, bios = interface(table(german, ENTRIES)), briefings(), pilots(mps)
    final = [texts.get(i, x) for i, x in enumerate(table(english, ENGLISH))] + [texts.get(i, b"") for i in range(ENGLISH, ENTRIES)]
    quoted = [i for i, x in enumerate(final) if b"'" in x and x != table(german, ENTRIES)[i]]
    assert not quoted, ("the larger fonts have no apostrophe", quoted)
    left = [i for i in range(ENGLISH, 1033) if table(german, ENTRIES)[i].strip() and i not in texts]
    assert not left, left

    dat = struct.pack("<3I", *(zlib.crc32(x) for x in (german, english, mps)))
    dat += struct.pack("<H", len(texts))
    for i, text in sorted(texts.items()):
        dat += struct.pack("<HB", i, len(text)) + text
    dat += struct.pack("<H", len(missions))
    for name, data in sorted(missions.items()):
        dat += name.encode().ljust(12) + struct.pack("<H", len(data)) + data
    dat += struct.pack("<H", len(bios))
    for before, data in bios:
        dat += struct.pack("<IH", before, len(data)) + data
    dat = b"METALENG2\0" + struct.pack("<I", zlib.crc32(dat)) + dat
    (ROOT / "dist").mkdir(exist_ok=True)
    (ROOT / "dist" / "METALENG.DAT").write_bytes(dat)
    print(f"METALENG.DAT: {len(texts)} entries, {len(missions)} briefings, {len(bios)} biographies, {len(dat)} bytes")

    if args.vdf:
        all_texts = table(english, ENGLISH) + table(german, ENTRIES)[ENGLISH:]
        all_texts[PREFIX] = b"D_"
        for i, text in texts.items():
            all_texts[i] = text
        words = list(struct.unpack_from("<2019H", german, INDEX))
        body = b""
        for i, text in enumerate(all_texts):
            words[i] = len(body)
            body += text
        words[ENTRIES] = len(body)
        # 16 empty lines of 80 characters after the texts, which the game fills.
        for i in range(16):
            words[1999 + i] = len(body) + 80 * i
        new_table = body.ljust(INDEX, b"\0") + struct.pack("<2019H", *words)

        out, starts = bytearray(mps[:0x10A] + bytes(200)), []
        for (before, _), (_, data) in zip(pilot_entries(mps), bios):
            starts.append(len(out))
            out += before + struct.pack("<H", len(data)) + data
        struct.pack_into("<50I", out, 0x10A, *starts)
        struct.pack_into("<I", out, 0x104, len(out))
        new_mps = bytes(out) + mps[-4:]

        files = {("DAT", "TEXT_D.DAT"): new_table}
        for name in MENU:
            files["ICONS", f"D_{name}.PUT"] = base["ICONS", f"E_{name}.PUT"]
        for name, data in missions.items():
            files["MISSION", name] = data
        files["WARRIOR", "D_PILOT.MPS"] = new_mps
        args.vdf.write_bytes(vdf.write(files))


if __name__ == "__main__":
    main()
