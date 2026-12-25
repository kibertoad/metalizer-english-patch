"""The compression of Metalizer's briefings (.MMT) and pilots (.MPS).

A flag byte stands before each 8 items, its highest bit for the first one.
0 is a byte as it is. 1 is a 16-bit token, whose low 4 bits are N and whose
other 12 bits are V:

    token 0     the end
    N = 0       V + 16 bytes follow as they are
    N = 1       copy L + 16 bytes from V + 1 bytes back; L is the next byte
    N = 2..15   copy N + 1 bytes from V + 1 bytes back
"""


def expand(data, at=0):
    """The text that starts at `at`, and where its compressed bytes end."""
    out = bytearray()
    try:
        while True:
            flags = data[at]
            at += 1
            for bit in range(8):
                if not flags & 0x80 >> bit:
                    out.append(data[at])
                    at += 1
                    continue
                token = data[at] | data[at + 1] << 8
                at += 2
                if token == 0:
                    return bytes(out), at
                n, v = token & 15, token >> 4
                if n == 0:
                    if at + v + 16 > len(data):
                        raise ValueError("cut off")
                    out += data[at : at + v + 16]
                    at += v + 16
                    continue
                size = n + 1
                if n == 1:
                    size = data[at] + 16
                    at += 1
                if v >= len(out):
                    raise ValueError("a copy from before the start")
                for _ in range(size):
                    out.append(out[-v - 1])
    except IndexError:
        raise ValueError("cut off") from None


def compress(text):
    items, at = [], 0
    while at < len(text):
        size = back = 0
        for start in range(max(0, at - 4096), at):
            n = 0
            while n < 271 and at + n < len(text) and text[start + n] == text[at + n]:
                n += 1
            if n >= size:
                size, back = n, at - start - 1
        if size < 3:
            items.append((0, text[at : at + 1]))
            at += 1
            continue
        if size <= 16:
            token = back << 4 | size - 1
            items.append((1, bytes([token & 255, token >> 8])))
        else:
            token = back << 4 | 1
            items.append((1, bytes([token & 255, token >> 8, size - 16])))
        at += size
    items.append((1, b"\0\0"))
    out = b""
    for i in range(0, len(items), 8):
        group = items[i : i + 8]
        out += bytes([sum(flag << 7 - k for k, (flag, _) in enumerate(group))])
        out += b"".join(data for _, data in group)
    assert expand(out) == (text, len(out))
    return out
