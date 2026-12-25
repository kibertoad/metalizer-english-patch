"""Metalizer's archives (.VDF, "PSVDSC_V1.10"), with one level of folders."""
import struct
from pathlib import Path

FOLDER, LAST = 0x80000000, 0x40000000
# The archive with the newest date wins. The game's update is from 1998-04-09.
DATE = (1998 - 1980) << 25 | 12 << 21 | 24 << 16
TITLE = b"Metalizer English patch\r\n"


def places(data):
    """{(folder, name): (offset, size)}"""
    assert data[0x100:0x110] == b"PSVDSC_V1.10\r\n\r\n", "not an archive of Metalizer"
    root = struct.unpack_from("<I", data, 0x11E)[0]
    out = {}

    def walk(entry, folder):
        while True:
            name, at, size, _ = struct.unpack_from("<12s3I", data, root + 24 * entry)
            name = name.decode("ascii").strip()
            if size & FOLDER:
                walk(at, name)
            else:
                out[folder, name] = at, size & 0x3FFFFFFF
            if size & LAST:
                return
            entry += 1

    walk(0, "")
    return out


def read(path):
    """{(folder, name): bytes}"""
    data = Path(path).read_bytes()
    return {key: data[at : at + size] for key, (at, size) in places(data).items()}


def write(files):
    folders = sorted({folder for folder, _ in files})
    count = len(folders) + len(files)
    at, entry = 0x122 + 24 * count, len(folders)
    head, table, body = b"", b"", b""
    for folder in folders:
        names = sorted(name for f, name in files if f == folder)
        head += struct.pack("<12s3I", folder.encode().ljust(12), entry, FOLDER | LAST * (folder == folders[-1]), 0)
        entry += len(names)
        for name in names:
            data = files[folder, name]
            table += struct.pack("<12s3I", name.encode().ljust(12), at, len(data) | LAST * (name == names[-1]), 0)
            body += data
            at += len(data)
    start = TITLE.ljust(256, b"\x1a") + b"PSVDSC_V1.10\r\n\r\n"
    start += struct.pack("<HHIIHI", count, len(files), DATE, at, 24, 0x122)
    return start + head + table + body
