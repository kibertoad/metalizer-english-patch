"""Runs rust-dos without a window, for tools/check_game.py and
tools/check_setup.py: input, pictures of the screen, and comparing them."""
import json
import os
import re
import struct
import subprocess
import sys
import time
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUST_DOS = os.environ.get("RUST_DOS") or "rust-dos"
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
    """rust-dos with the rust-dos.conf in a folder. Pictures go to screens."""

    def __init__(self, folder, screens):
        self.screens = screens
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
        (self.screens / name).write_bytes(data)
        print(f"saved {self.screens / name}")
        return data

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.log.close()
