"""Draws the buttons of the game's installer that its disc has in German only.

A picture of the installer (.PUT) is its width and height, 16 bits each, and a
byte for each pixel: how bright it glows, up to 63. The letters are drawn here
as lines, in the style of the others: wide, 20 pixels high, with a soft glow.
"""
import math
import struct

HEIGHT, LEFT, TOP = 31, 7, 7  # the glow has room around the letters
TALL, WIDE = 18, 22  # of a letter, between the middles of its lines
LINE, GLOW, STRONG = 1.35, 4.2, 58  # half a line's width; the glow's reach and strength


def curve(x, y, r, start, end):
    """A quarter of a circle, from an angle to another, in degrees."""
    return [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in (start + (end - start) * i / 6 for i in range(7))]


def letters():
    w, h, r = WIDE, TALL, 5
    left = curve(r, r, r, 270, 180) + curve(r, h - r, r, 180, 90)
    right = curve(w - r, h - r, r, 90, 0) + curve(w - r, r, r, 0, -90)
    m = h * 0.47
    return {
        "A": (w + 2, [[(0, h), (w / 2 - 1, 0), (w / 2 + 3, 0), (w + 2, h)], [(5, h * 0.68), (w - 3, h * 0.68)]]),
        "B": (w, [[(0, 0), (w - 5, 0), *curve(w - 5, m / 2, m / 2, -90, 90), (0, m)], [(0, m), (w - 4.5, m), *curve(w - 4.5, (m + h) / 2, (h - m) / 2, -90, 90), (0, h), (0, 0)]]),
        "C": (w, [[(w, 5), *curve(w - r, r, r, 0, -90), *left, *curve(w - r, h - r, r, 90, 0), (w, h - 5)]]),
        "I": (0, [[(0, 0), (0, h)]]),
        "K": (w - 1, [[(0, 0), (0, h)], [(0, h / 2), (6, h / 2), (w - 2, 0)], [(6, h / 2), (w - 1, h)]]),
        "Q": (w, [[*left, *right, (r, 0)], [(w * 0.62, h * 0.66), (w * 0.8, h + 2)]]),
        "T": (w - 2, [[(0, 0), (w - 2, 0)], [(w / 2 - 1, 0), (w / 2 - 1, h)]]),
        "U": (w, [[(0, 0), *curve(r, h - r, r, 180, 90), *curve(w - r, h - r, r, 90, 0), (w, 0)]]),
    }


def distance(x, y, a, b):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    size = dx * dx + dy * dy
    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / size)) if size else 0
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


def blur(rows):
    reach = range(-12, 13)
    weight = [math.exp(-i * i / (2 * GLOW * GLOW)) for i in reach]
    total = sum(weight)
    return [[sum(k * row[x + i] for i, k in zip(reach, weight) if 0 <= x + i < len(row)) / total for x in range(len(row))] for row in rows]


def button(text):
    font, lines, at = letters(), [], LEFT
    for letter in text:
        width, strokes = font[letter]
        for stroke in strokes:
            points = [(at + x, TOP + y) for x, y in stroke]
            lines += zip(points, points[1:])
        at += width + 7
    width = round(at - 7 + LEFT + 1)
    sharp = [[max(0, min(1, LINE + 0.5 - min(distance(x, y, a, b) for a, b in lines))) for x in range(width)] for y in range(HEIGHT)]
    soft = zip(*blur(list(zip(*blur(sharp)))))
    picture = bytes(min(63, round(max(63 * s, STRONG * 1.6 * g))) for a, b in zip(sharp, soft) for s, g in zip(a, b))
    return struct.pack("<HH", width, HEIGHT) + picture
