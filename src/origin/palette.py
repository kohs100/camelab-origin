"""Write Origin .pal palettes (RIFF "PAL " with 256 RGBX entries)."""

import os
import struct
from typing import List, Sequence, Tuple

RGB = Tuple[int, int, int]

# ColorBrewer anchors that matplotlib's "Blues" interpolates linearly.
BLUES = ["#f7fbff", "#deebf7", "#c6dbef", "#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08519c", "#08306b"]


def hex_rgb(h: str) -> RGB:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def interpolate(anchors: Sequence[str], n: int = 256) -> List[RGB]:
    """n colors linearly interpolated through equally spaced anchors."""
    pts = [hex_rgb(a) for a in anchors]
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(pts) - 1)
        k = min(int(t), len(pts) - 2)
        f = t - k
        out.append(tuple(round(a + (b - a) * f) for a, b in zip(pts[k], pts[k + 1])))
    return out


def write_pal(path: str, colors: Sequence[RGB]) -> str:
    entries = b"".join(struct.pack("<4B", r, g, b, 0) for r, g, b in colors)
    data = struct.pack("<HH", 0x0300, len(colors)) + entries
    chunk = b"data" + struct.pack("<I", len(data)) + data
    body = b"PAL " + chunk
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", len(body)) + body)
    return path
