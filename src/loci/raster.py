"""Pixels and PNG (LMM-PLAN §2.2): a `Canvas` of RGB pixels with the few primitives the map picture needs, a 5x9 bitmap font and a PNG
writer, standard library only. A leaf: it imports nothing from loci.

A pixel (i, j) covers [i, i + 1) x [j, j + 1) with its centre at (i + 0.5, j + 0.5), y down. Coordinates are floats: a line or a point
lands on the pixel it falls in, a filled shape covers the pixels whose centres it holds. Every primitive clips to the canvas and to the
clip box in force (`clip`), and the time one takes is bounded by the clip box, never by the size of what is drawn. `png()` is
deterministic: the same drawing gives the same bytes."""
from __future__ import annotations

import itertools
import math
import struct
import zlib
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

Colour = tuple[int, int, int]
Point = tuple[float, float]

GLYPH_W, GLYPH_H, ADVANCE = 5, 9, 6
# printable ASCII 32..126, rows of five bits each (bit 4 is the left column), drawn by hand: capitals and digits fill rows 0-6, so the
# baseline is row 6; g, j, p, q and y give all nine, their tails in rows 7 and 8, and the other glyphs give seven (the rest is blank)
_FONT = """\
00 00 00 00 00 00 00|04 04 04 04 04 00 04|0A 0A 0A 00 00 00 00|0A 0A 1F 0A 1F 0A 0A|04 0F 14 0E 05 1E 04|18 19 02 04 08 13 03
0C 12 14 08 15 12 0D|0C 04 08 00 00 00 00|02 04 08 08 08 04 02|08 04 02 02 02 04 08|00 04 15 0E 15 04 00|00 04 04 1F 04 04 00
00 00 00 00 0C 04 08|00 00 00 1F 00 00 00|00 00 00 00 00 0C 0C|00 01 02 04 08 10 00|0E 11 13 15 19 11 0E|04 0C 04 04 04 04 0E
0E 11 01 02 04 08 1F|1F 02 04 02 01 11 0E|02 06 0A 12 1F 02 02|1F 10 1E 01 01 11 0E|06 08 10 1E 11 11 0E|1F 01 02 04 08 08 08
0E 11 11 0E 11 11 0E|0E 11 11 0F 01 02 0C|00 0C 0C 00 0C 0C 00|00 0C 0C 00 0C 04 08|02 04 08 10 08 04 02|00 00 1F 00 1F 00 00
08 04 02 01 02 04 08|0E 11 01 02 04 00 04|0E 11 17 15 17 10 0E|0E 11 11 1F 11 11 11|1E 11 11 1E 11 11 1E|0E 11 10 10 10 11 0E
1C 12 11 11 11 12 1C|1F 10 10 1E 10 10 1F|1F 10 10 1E 10 10 10|0E 11 10 17 11 11 0F|11 11 11 1F 11 11 11|0E 04 04 04 04 04 0E
07 02 02 02 02 12 0C|11 12 14 18 14 12 11|10 10 10 10 10 10 1F|11 1B 15 15 11 11 11|11 11 19 15 13 11 11|0E 11 11 11 11 11 0E
1E 11 11 1E 10 10 10|0E 11 11 11 15 12 0D|1E 11 11 1E 14 12 11|0F 10 10 0E 01 01 1E|1F 04 04 04 04 04 04|11 11 11 11 11 11 0E
11 11 11 11 11 0A 04|11 11 11 15 15 15 0A|11 11 0A 04 0A 11 11|11 11 11 0A 04 04 04|1F 01 02 04 08 10 1F|0E 08 08 08 08 08 0E
00 10 08 04 02 01 00|0E 02 02 02 02 02 0E|04 0A 11 00 00 00 00|00 00 00 00 00 00 1F|08 04 02 00 00 00 00|00 00 0E 01 0F 11 0F
10 10 16 19 11 11 1E|00 00 0E 10 10 11 0E|01 01 0D 13 11 11 0F|00 00 0E 11 1F 10 0E|06 09 08 1C 08 08 08|00 00 0F 11 11 11 0F 01 0E
10 10 16 19 11 11 11|04 00 0C 04 04 04 0E|02 00 06 02 02 02 02 12 0C|10 10 12 14 18 14 12|0C 04 04 04 04 04 0E|00 00 1A 15 15 11 11
00 00 16 19 11 11 11|00 00 0E 11 11 11 0E|00 00 1E 11 11 11 1E 10 10|00 00 0F 11 11 11 0F 01 01|00 00 16 19 10 10 10|00 00 0E 10 0E 01 1E
08 08 1C 08 08 09 06|00 00 11 11 11 13 0D|00 00 11 11 11 0A 04|00 00 11 11 15 15 0A|00 00 11 0A 04 0A 11|00 00 11 11 11 0F 01 01 0E
00 00 1F 02 04 08 1F|02 04 04 08 04 04 02|04 04 04 04 04 04 04|08 04 04 02 04 04 08|00 00 08 15 02 00 00"""
_GLYPHS = [tuple(int(row, 16) for row in glyph.split()) + (0,) * (GLYPH_H - len(glyph.split())) for glyph in _FONT.replace("\n", "|").split("|")]


def glyph(char: str) -> tuple[int, ...]:
    """The nine rows (five bits each, left column first) of a character; `?` for anything outside printable ASCII."""
    code = ord(char) if len(char) == 1 else 63
    return _GLYPHS[(code if 32 <= code <= 126 else 63) - 32]


def text_size(s: str, scale: int = 1) -> tuple[int, int]:
    """The width and height in pixels of `s` drawn at `scale`."""
    return (max(0, len(s) * ADVANCE - 1) * scale, GLYPH_H * scale)


class Canvas:
    """Width by height RGB pixels in one bytearray, row by row (`pixels`), filled with `background`."""

    def __init__(self, width: int, height: int, background: Colour = (255, 255, 255)):
        self.width, self.height = width, height
        self.pixels = bytearray(bytes(background) * (width * height))
        self._clip = (0, 0, width, height)

    @contextmanager
    def clip(self, box: tuple[float, float, float, float]) -> Iterator[None]:
        """Draw only inside `box` (x0, y0, x1, y1: the pixels whose centres it holds) and the clip already in force."""
        before = self._clip
        x0, y0, x1, y1 = (math.floor(v + 0.5) for v in box)
        self._clip = (max(before[0], x0), max(before[1], y0), min(before[2], x1), min(before[3], y1))
        try:
            yield
        finally:
            self._clip = before

    def at(self, x: int, y: int) -> Colour:
        k = (y * self.width + x) * 3
        return (self.pixels[k], self.pixels[k + 1], self.pixels[k + 2])

    def put(self, x: float, y: float, colour: Colour) -> None:
        """The pixel (x, y) falls in."""
        i, j = math.floor(x), math.floor(y)
        x0, y0, x1, y1 = self._clip
        if x0 <= i < x1 and y0 <= j < y1:
            k = (j * self.width + i) * 3
            self.pixels[k:k + 3] = bytes(colour)

    def rect(self, x0: float, y0: float, x1: float, y1: float, colour: Colour, fill: bool = True) -> None:
        """The pixels whose centres lie in the rectangle; hollow: its one-pixel border."""
        if not fill:
            left, top, right, bottom = (math.ceil(v - 0.5) for v in (x0, y0, x1, y1))
            if right > left and bottom > top:
                self.polygon([(left + 0.5, top + 0.5), (right - 0.5, top + 0.5), (right - 0.5, bottom - 0.5), (left + 0.5, bottom - 0.5)], colour, fill=False)
            return
        cx0, cy0, cx1, cy1 = self._clip
        i0, i1 = max(cx0, math.ceil(x0 - 0.5)), min(cx1, math.ceil(x1 - 0.5))
        row = bytes(colour) * max(0, i1 - i0)
        for j in range(max(cy0, math.ceil(y0 - 0.5)), min(cy1, math.ceil(y1 - 0.5))):
            k = (j * self.width + i0) * 3
            self.pixels[k:k + len(row)] = row

    def line(self, x0: float, y0: float, x1: float, y1: float, colour: Colour, width: int = 1, dash: int = 0) -> None:
        """A line of `width` pixels; `dash` > 0 draws `dash` pixels, skips `dash`, along its length."""
        span = max(abs(x1 - x0), abs(y1 - y0))
        if not math.isfinite(span):
            return
        cx0, cy0, cx1, cy1 = self._clip
        lo, hi = 0.0, 1.0                                                  # Liang-Barsky: the part of the segment inside the clip
        for p, q in ((x0 - x1, x0 - cx0 + width), (x1 - x0, cx1 + width - x0), (y0 - y1, y0 - cy0 + width), (y1 - y0, cy1 + width - y0)):
            if p == 0.0:
                if q < 0.0:
                    return
            elif p < 0.0:
                lo = max(lo, q / p)
            else:
                hi = min(hi, q / p)
        if lo > hi:
            return
        steps = max(1, math.ceil(span))
        first, last = math.floor(lo * steps), math.ceil(hi * steps)
        reach = width // 2
        for n in range(first, last + 1):
            if dash and (n // dash) % 2:
                continue
            x, y = x0 + (x1 - x0) * n / steps, y0 + (y1 - y0) * n / steps
            if width == 1:
                self.put(x, y, colour)
            else:
                self.rect(math.floor(x) - reach, math.floor(y) - reach, math.floor(x) - reach + width, math.floor(y) - reach + width, colour)

    def polygon(self, points: Sequence[Point], colour: Colour, fill: bool = True, dash: int = 0, width: int = 1) -> None:
        """A closed polygon: filled (even-odd, the pixels whose centres it holds) or its outline."""
        if not fill:
            for (xa, ya), (xb, yb) in zip(points, [*points[1:], points[0]], strict=True):
                self.line(xa, ya, xb, yb, colour, width, dash)
            return
        cx0, cy0, cx1, cy1 = self._clip
        edges = [(a, b) for a, b in zip(points, [*points[1:], points[0]], strict=True) if a[1] != b[1]]
        if not edges:
            return
        top, bottom = min(p[1] for p in points), max(p[1] for p in points)
        run = bytes(colour)
        for j in range(max(cy0, math.ceil(top - 0.5)), min(cy1, math.ceil(bottom - 0.5))):
            y = j + 0.5
            crossings = sorted(xa + (y - ya) * (xb - xa) / (yb - ya) for (xa, ya), (xb, yb) in edges if min(ya, yb) <= y < max(ya, yb))
            for xa, xb in zip(crossings[::2], crossings[1::2], strict=False):
                i0, i1 = max(cx0, math.ceil(xa - 0.5)), min(cx1, math.ceil(xb - 0.5))
                if i1 > i0:
                    k = (j * self.width + i0) * 3
                    self.pixels[k:k + (i1 - i0) * 3] = run * (i1 - i0)

    def _arcs(self, cx: float, cy: float, r: float) -> list[tuple[float, float]]:
        """The angles (from, to, in [0, 2 pi]) of the parts of a circle that lie within a pixel of the clip box: it is cut where it crosses
        the box's edges and a part is kept when its middle is inside."""
        x0, y0, x1, y1 = self._clip
        left, top, right, bottom = x0 - 1, y0 - 1, x1 + 1, y1 + 1
        tau = 2.0 * math.pi
        cuts = {0.0, tau}
        for edge in (left, right):
            if abs(edge - cx) <= r:
                half = math.sqrt(r * r - (edge - cx) ** 2)
                cuts.update(math.atan2(y - cy, edge - cx) % tau for y in (cy - half, cy + half))
        for edge in (top, bottom):
            if abs(edge - cy) <= r:
                half = math.sqrt(r * r - (edge - cy) ** 2)
                cuts.update(math.atan2(edge - cy, x - cx) % tau for x in (cx - half, cx + half))
        ordered = sorted(cuts)
        middles = [(a, b, cx + r * math.cos((a + b) / 2.0), cy + r * math.sin((a + b) / 2.0)) for a, b in itertools.pairwise(ordered)]
        return [(a, b) for a, b, x, y in middles if left <= x <= right and top <= y <= bottom]

    def circle(self, cx: float, cy: float, r: float, colour: Colour, fill: bool = False, dash: int = 0) -> None:
        """A disc (the pixels whose centres it holds) or its one-pixel ring, dashed like `line` when `dash` > 0 (along the ring)."""
        if r <= 0.0:
            self.put(cx, cy, colour)
            return
        if fill:
            for j in range(max(self._clip[1], math.ceil(cy - r - 0.5)), min(self._clip[3], math.floor(cy + r - 0.5) + 1)):
                half = math.sqrt(max(0.0, r * r - (j + 0.5 - cy) ** 2))
                self.rect(cx - half, j, cx + half, j + 1, colour)
            return
        steps = max(8, math.ceil(2.0 * math.pi * r))                         # a point a pixel along the ring at most
        for a, b in self._arcs(cx, cy, r):                                   # only the points near the clip box: a huge ring costs no more
            for n in range(math.floor(a / (2.0 * math.pi) * steps), math.ceil(b / (2.0 * math.pi) * steps) + 1):
                if not dash or (n // dash) % 2 == 0:
                    angle = 2.0 * math.pi * n / steps
                    self.put(cx + r * math.cos(angle), cy + r * math.sin(angle), colour)

    def text(self, x: float, y: float, s: str, colour: Colour, scale: int = 1) -> tuple[int, int]:
        """`s` with its top-left corner at (x, y); returns its size."""
        left, top = math.floor(x + 0.5), math.floor(y + 0.5)
        for n, char in enumerate(s):
            for row, bits in enumerate(glyph(char)):
                for col in range(GLYPH_W):
                    if bits >> (GLYPH_W - 1 - col) & 1:
                        px, py = left + (n * ADVANCE + col) * scale, top + row * scale
                        self.rect(px, py, px + scale, py + scale, colour)
        return text_size(s, scale)

    def png(self) -> bytes:
        """The canvas as a PNG: 8-bit RGB, no interlace, one IDAT of filter-0 rows."""
        stride = self.width * 3
        rows = b"".join(b"\x00" + bytes(self.pixels[j * stride:(j + 1) * stride]) for j in range(self.height))
        header = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(rows, 9)) + _chunk(b"IEND", b"")


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
