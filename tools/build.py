"""Builds dist/METALENG.DAT from the texts in text/.

    python tools/build.py

The build never reads the game. METALENG.EXE takes what the texts need of it
from the player's installation, and checks that, when it runs. tools/check.py
tries the built patch on a local copy of the game.
"""
import struct
import zlib
from pathlib import Path

import lz
from buttons import button

ROOT = Path(__file__).resolve().parent.parent
ENTRIES = 1044  # in the updated German text table (METAL.VDF)
PREFIX = 904  # "D_": which language's files the game opens
# The longest texts of the German game. Nothing says what the game has room for.
MAX_BRIEFING, MAX_PILOT = 1181, 1658  # tools/check.py checks the second
# Labels of the weapon data, which are followed by a tab position and a number.
LABELS = {"Schadensklasse": "Damage class", "Gewicht": "Weight", "Standard-Reichweite": "Standard range"}
# Entries that interface.txt must have: the disc's English ones with an
# apostrophe, which the larger fonts lack, and those that only the German
# update has. tools/check.py checks this list.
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


def installer():
    """The files of the installer, and the texts in its INSTALL.CFG."""
    texts, page = [], []
    for line in (ROOT / "text" / "installer.txt").read_text("utf-8").splitlines():
        if line.startswith("README|"):
            page.append(line.split("|", 1)[1])
        elif line and not line.startswith("#"):
            section, key, text = line.split("|", 2)
            assert key.startswith("D_") and max(len(section), len(key)) < 32 and len(text) < 128, line
            # The installer reads this character as a space at the end of a text.
            texts.append((section, key, text.encode("ascii").replace(b"~", b"\xb3")))
    files = {
        "D_MIT08.PUT": button("BACK"),
        "D_MIT14.PUT": button("QUIT"),
        "D_README.TXT": "\r\n".join(page + [""]).encode("ascii"),
    }
    return files, texts


def main():
    texts, missions, bios = interface(), briefings(), pilots()

    dat = struct.pack("<B", len(LABELS))
    for pair in LABELS.items():
        for label in pair:
            assert len(label) < 32, label
            dat += label.encode("ascii").ljust(32, b"\0")
    dat += struct.pack("<H", len(texts))
    for i, text in sorted(texts.items()):
        dat += struct.pack("<HB", i, len(text)) + text
    files, setup = installer()
    for name, data in sorted(missions.items()):
        dat += name.encode().ljust(12) + struct.pack("<H", len(data)) + data
    dat += struct.pack("<H", len(bios))
    for _, text in bios:
        data = lz.compress(text)
        dat += struct.pack("<H", len(data)) + data
    # Where the installer's files and texts start, after the 24 bytes before all this.
    pictures = 24 + len(dat)
    dat += struct.pack("<H", len(files))
    for name, data in sorted(files.items()):
        dat += name.encode().ljust(12) + struct.pack("<H", len(data)) + data
    setup_at = 24 + len(dat)
    dat += struct.pack("<H", len(setup))
    for section, key, text in setup:
        dat += section.encode().ljust(32, b"\0") + key.encode().ljust(32, b"\0") + struct.pack("<B", len(text)) + text
    dat = struct.pack("<HII", len(missions), pictures, setup_at) + dat
    dat = b"METALENG4\0" + struct.pack("<I", zlib.crc32(dat)) + dat
    (ROOT / "dist").mkdir(exist_ok=True)
    (ROOT / "dist" / "METALENG.DAT").write_bytes(dat)
    print(f"METALENG.DAT: {len(texts)} entries, {len(missions)} briefings, {len(bios)} biographies, {len(dat)} bytes")


if __name__ == "__main__":
    main()
