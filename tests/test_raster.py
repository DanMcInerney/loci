"""`raster`, the pixels and PNG of the map picture (LMM-PLAN §2.2): laws the picture's e2e reaches poorly. The PNG is read back by a decoder
written here from the PNG specification (chunks, CRC-32, filter type 0 rows), so the writer is checked against the format and not against
itself; shapes are checked against their areas, the font against the characters handles are made of, and the clip against every pixel."""
from __future__ import annotations

import math
import random
import string
import struct
import time
import zlib

from loci import raster

SIGNATURE = b"\x89PNG\r\n\x1a\n"
WHITE = (255, 255, 255)


def decode(png: bytes) -> tuple[int, int, list[bytes]]:
    """(width, height, rows of RGB bytes) of an 8-bit RGB, non-interlaced PNG whose rows all use filter type 0; every chunk's CRC is
    checked and the chunks must be IHDR, IDAT..., IEND in that order."""
    assert png[:8] == SIGNATURE
    chunks, pos = [], 8
    while pos < len(png):
        (length,) = struct.unpack(">I", png[pos:pos + 4])
        kind, body = png[pos + 4:pos + 8], png[pos + 8:pos + 8 + length]
        (crc,) = struct.unpack(">I", png[pos + 8 + length:pos + 12 + length])
        assert crc == zlib.crc32(kind + body), f"bad CRC in {kind!r}"
        chunks.append((kind, body))
        pos += 12 + length
    assert pos == len(png) and chunks[0][0] == b"IHDR" and chunks[-1] == (b"IEND", b"")
    width, height, depth, colour, compression, filtering, interlace = struct.unpack(">IIBBBBB", chunks[0][1])
    assert (depth, colour, compression, filtering, interlace) == (8, 2, 0, 0, 0)
    raw = zlib.decompress(b"".join(body for kind, body in chunks if kind == b"IDAT"))
    stride = 1 + 3 * width
    assert len(raw) == stride * height
    rows = []
    for j in range(height):
        assert raw[j * stride] == 0, "filter type 0"
        rows.append(raw[j * stride + 1:(j + 1) * stride])
    return width, height, rows


def lit(canvas: raster.Canvas, colour: tuple[int, int, int]) -> int:
    return sum(1 for i in range(0, len(canvas.pixels), 3) if tuple(canvas.pixels[i:i + 3]) == colour)


def test_a_canvas_with_planted_pixels_encodes_to_a_png_that_decodes_to_the_same_bytes():
    # Law: decode(png(c)) == c for any pixels, for sizes that are not multiples of anything. Regression caught: a row off by a filter
    # byte, a wrong IHDR size, a CRC over the wrong bytes.
    rng = random.Random(3)
    for width, height in ((1, 1), (7, 3), (64, 33), (1440, 5)):
        canvas = raster.Canvas(width, height)
        canvas.pixels[:] = bytes(rng.randrange(256) for _ in range(width * height * 3))
        got_w, got_h, rows = decode(canvas.png())
        assert (got_w, got_h) == (width, height)
        assert b"".join(rows) == bytes(canvas.pixels)


def test_the_same_drawing_gives_the_same_png_bytes_and_a_background_fills_every_pixel():
    first, second = raster.Canvas(40, 20, (10, 20, 30)), raster.Canvas(40, 20, (10, 20, 30))
    for canvas in (first, second):
        canvas.line(0, 0, 39, 19, (255, 0, 0), width=2, dash=3)
        canvas.text(2, 2, "ab-9", (0, 0, 255))
    assert first.png() == second.png()
    assert lit(raster.Canvas(9, 9, (10, 20, 30)), (10, 20, 30)) == 81


def test_every_printable_ascii_character_has_a_glyph_and_the_characters_a_handle_is_made_of_are_pairwise_distinct():
    # Law: handles read back unambiguously, so `a-z0-9-_.` never share a glyph. Anything else is the `?` glyph.
    for code in range(32, 127):
        rows = raster.glyph(chr(code))
        assert len(rows) == raster.GLYPH_H and all(0 <= row < 1 << raster.GLYPH_W for row in rows)
        assert any(rows) == (code != 32), f"{chr(code)!r}: only the space is blank"
    alphabet = string.ascii_lowercase + string.digits + "-_."
    assert len({raster.glyph(c) for c in alphabet}) == len(alphabet)
    assert raster.glyph("é") == raster.glyph("\n") == raster.glyph("?") != raster.glyph("o")


def test_a_descender_goes_below_the_baseline_and_no_other_handle_character_does_and_no_character_is_another_one_moved_down():
    # Law (legibility): g, j, p, q and y have tails in rows 7 and 8 under the baseline (row 6); the other characters handles are made of
    # stay on rows 0-6. No handle character is another one moved down one or two rows, so a `g` never reads as a `9`.
    # Regression caught: the 5x7 cell, where a `g` was a `9` one row lower.
    handle_characters = string.ascii_lowercase + string.digits + "-"
    assert raster.GLYPH_H == 9
    assert {c for c in handle_characters if any(raster.glyph(c)[7:])} == set("gjpqy")
    assert all(raster.glyph(c)[6] for c in "gjpqy" if c != "j"), "a tail hangs from a body that reaches the baseline"
    for a in handle_characters:
        for b in handle_characters:
            for down in (1, 2):
                assert a == b or (0,) * down + raster.glyph(a)[:raster.GLYPH_H - down] != raster.glyph(b), (a, b, down)


def test_text_lights_exactly_the_pixels_of_its_glyphs_and_reports_its_size():
    canvas = raster.Canvas(30, 12)
    size = canvas.text(3, 2, "ab", (0, 0, 0))
    assert size == raster.text_size("ab") == (11, 9)
    expected = {(3 + n * raster.ADVANCE + col, 2 + row) for n, ch in enumerate("ab") for row, bits in enumerate(raster.glyph(ch))
                for col in range(raster.GLYPH_W) if bits >> (raster.GLYPH_W - 1 - col) & 1}
    got = {(i, j) for j in range(12) for i in range(30) if canvas.at(i, j) == (0, 0, 0)}
    assert got == expected
    big = raster.Canvas(30, 20)
    assert big.text(0, 0, "a", (0, 0, 0), scale=2) == (10, 18) and lit(big, (0, 0, 0)) == 4 * sum(r.bit_count() for r in raster.glyph("a"))


def test_a_filled_convex_polygon_covers_its_shoelace_area_within_its_perimeter_in_pixels():
    # Law: the pixels a filled shape holds differ from its area by no more than its boundary pixels, perimeter at most.
    rng = random.Random(11)
    for _ in range(50):
        count = rng.randrange(3, 9)
        angles = sorted(rng.uniform(0, 2 * math.pi) for _ in range(count))
        a, b, cx, cy = rng.uniform(8, 40), rng.uniform(8, 40), rng.uniform(45, 55), rng.uniform(45, 55)
        points = [(cx + a * math.cos(t), cy + b * math.sin(t)) for t in angles]
        area = abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1], strict=True))) / 2.0
        perimeter = sum(math.dist(p, q) for p, q in zip(points, points[1:] + points[:1], strict=True))
        canvas = raster.Canvas(100, 100)
        canvas.polygon(points, (1, 2, 3))
        assert abs(lit(canvas, (1, 2, 3)) - area) <= perimeter, (points, area)


def test_a_filled_circle_and_a_filled_rect_cover_their_areas_and_a_ring_is_one_pixel_thick():
    for r in (0.7, 3.0, 12.5, 30.0):
        canvas = raster.Canvas(80, 80)
        canvas.circle(40.3, 39.6, r, (9, 9, 9), fill=True)
        assert abs(lit(canvas, (9, 9, 9)) - math.pi * r * r) <= 2 * math.pi * r + 1
    ring = raster.Canvas(80, 80)
    ring.circle(40, 40, 20, (9, 9, 9))
    assert all(abs(math.hypot(i + 0.5 - 40, j + 0.5 - 40) - 20) <= 1.5 for j in range(80) for i in range(80) if ring.at(i, j) == (9, 9, 9))
    assert lit(ring, (9, 9, 9)) >= 2 * math.pi * 20 * 0.8
    box = raster.Canvas(30, 30)
    box.rect(4.0, 5.0, 14.0, 9.0, (7, 7, 7))
    assert lit(box, (7, 7, 7)) == 10 * 4 and box.at(4, 5) == (7, 7, 7) and box.at(13, 8) == (7, 7, 7) and box.at(14, 8) == WHITE
    hollow = raster.Canvas(30, 30)
    hollow.rect(4.0, 5.0, 14.0, 9.0, (7, 7, 7), fill=False)
    assert lit(hollow, (7, 7, 7)) == 2 * 10 + 2 * 2 and hollow.at(8, 7) == WHITE


def test_a_ring_far_larger_than_the_canvas_draws_the_pixels_it_would_draw_if_the_canvas_were_as_large_and_takes_the_time_of_the_canvas():
    # Law: a primitive costs what its clip box costs, never what its size in metres costs, and what it draws inside the box is what the whole
    # ring or disc draws there. The reference draws the whole ring point by point (the ring's definition: a point a pixel apart at most).
    rng = random.Random(23)
    for _ in range(12):
        r, cx, cy = rng.uniform(300, 2500), rng.uniform(-100, 140), rng.uniform(-100, 140)
        for dash in (0, 3):
            canvas, reference = raster.Canvas(40, 30), raster.Canvas(40, 30)
            canvas.circle(cx + r, cy, r, (9, 9, 9), dash=dash)                         # passes through (cx, cy), far from the box's edges
            steps = max(8, math.ceil(2.0 * math.pi * r))
            for n in range(steps):
                if not dash or (n // dash) % 2 == 0:
                    a = 2.0 * math.pi * n / steps
                    reference.put(cx + r + r * math.cos(a), cy + r * math.sin(a), (9, 9, 9))
            assert bytes(canvas.pixels) == bytes(reference.pixels), (r, cx, cy, dash)
    huge, filled = raster.Canvas(480, 480), raster.Canvas(480, 480)
    started = time.perf_counter()
    for r in (5e6, 1e9):
        filled.circle(240, 240, r, (1, 1, 1), fill=True)
        huge.circle(240 + r - 100, 240, r, (2, 2, 2))
        huge.circle(-r + 30, 240, r, (3, 3, 3), dash=4)
    assert time.perf_counter() - started < 1.0
    assert lit(filled, (1, 1, 1)) == 480 * 480, "a disc that holds the canvas fills it"
    assert lit(huge, (2, 2, 2)) > 0 and lit(huge, (3, 3, 3)) > 0, "the arcs that cross the canvas are drawn"


def test_a_line_reaches_both_ends_a_dashed_one_draws_about_half_and_a_wide_one_is_as_wide_as_asked():
    canvas = raster.Canvas(60, 60)
    canvas.line(5.5, 6.5, 50.5, 40.5, (5, 5, 5))
    assert canvas.at(5, 6) == (5, 5, 5) and canvas.at(50, 40) == (5, 5, 5)
    assert lit(canvas, (5, 5, 5)) == 46, "one pixel a step along the longer side"
    dashed = raster.Canvas(60, 10)
    dashed.line(0.5, 5.5, 59.5, 5.5, (5, 5, 5), dash=4)
    assert lit(dashed, (5, 5, 5)) == 32, "60 pixels, 4 drawn then 4 skipped, starting drawn"
    wide = raster.Canvas(60, 20)
    wide.line(5.5, 10.5, 50.5, 10.5, (5, 5, 5), width=3)
    assert lit(wide, (5, 5, 5)) == (46 + 2) * 3, "a 3 by 3 brush along 46 pixels reaches one pixel past each end"
    assert {j for j in range(20) if wide.at(20, j) == (5, 5, 5)} == {9, 10, 11}


def test_nothing_drawn_outside_the_clip_box_changes_a_pixel_and_what_is_far_outside_the_canvas_is_harmless():
    # Law: every primitive clips to the clip box and the canvas. Random primitives (some far off the canvas), seeded.
    rng = random.Random(5)
    for _ in range(40):
        canvas = raster.Canvas(70, 50, (200, 210, 220))
        before = bytes(canvas.pixels)
        x0, y0 = rng.randrange(0, 40), rng.randrange(0, 25)
        box = (x0, y0, x0 + rng.randrange(1, 30), y0 + rng.randrange(1, 25))
        with canvas.clip(box):
            for _ in range(12):
                x, y, u, v = (rng.uniform(-300, 400) if rng.random() < 0.2 else rng.uniform(-10, 80) for _ in range(4))
                kind = rng.randrange(6)
                colour = (rng.randrange(256), 0, 1)
                if kind == 0:
                    canvas.line(x, y, u, v, colour, width=rng.randrange(1, 4), dash=rng.randrange(0, 4))
                elif kind == 1:
                    canvas.rect(x, y, u, v, colour, fill=rng.random() < 0.5)
                elif kind == 2:
                    canvas.polygon([(x, y), (u, v), (y, u)], colour, fill=rng.random() < 0.5)
                elif kind == 3:
                    canvas.circle(x, y, rng.uniform(0, 60), colour, fill=rng.random() < 0.5)
                elif kind == 4:
                    canvas.text(x, y, "sofa-9f00", colour, scale=rng.randrange(1, 3))
                else:
                    canvas.put(x, y, colour)
        for j in range(50):
            for i in range(70):
                if not (box[0] <= i < box[2] and box[1] <= j < box[3]):
                    assert canvas.at(i, j) == (200, 210, 220), (i, j, box)
        assert len(canvas.pixels) == len(before)


def test_nested_clips_intersect_and_the_outer_clip_is_restored():
    canvas = raster.Canvas(20, 20)
    with canvas.clip((0, 0, 10, 10)):
        with canvas.clip((5, 5, 20, 20)):
            canvas.rect(0, 0, 20, 20, (1, 1, 1))
        canvas.rect(0, 0, 3, 3, (2, 2, 2))
    canvas.rect(15, 15, 20, 20, (3, 3, 3))
    assert lit(canvas, (1, 1, 1)) == 25 and lit(canvas, (2, 2, 2)) == 9 and lit(canvas, (3, 3, 3)) == 25


def mirrored(canvas: raster.Canvas, colour: tuple[int, int, int]) -> bool:
    """Whether the pixels of `colour` are the same set after a left-right flip of the canvas."""
    return all((canvas.at(i, j) == colour) == (canvas.at(canvas.width - 1 - i, j) == colour) for j in range(canvas.height) for i in range(canvas.width))


def test_a_shape_symmetric_about_a_pixel_boundary_covers_a_symmetric_set_of_pixels():
    # Law (metamorphic): flipping the drawing about x = 50, the boundary between pixels 49 and 50, flips the pixels. A fill that counted
    # a pixel by its corner and not its centre would be off by half a pixel and break it.
    rng = random.Random(17)
    for _ in range(30):
        a, b, cy = rng.uniform(5, 40), rng.uniform(5, 40), rng.uniform(40, 60)
        angles = [rng.uniform(0, 2 * math.pi) for _ in range(rng.randrange(2, 6))]
        angles = sorted(set(angles) | {math.pi - t for t in angles})
        canvas = raster.Canvas(100, 100)
        canvas.polygon([(50 + a * math.cos(t), cy + b * math.sin(t)) for t in angles], (1, 2, 3))
        assert mirrored(canvas, (1, 2, 3))
        disc = raster.Canvas(100, 100)
        disc.circle(50, cy, a, (1, 2, 3), fill=True)
        assert mirrored(disc, (1, 2, 3))
        box = raster.Canvas(100, 100)
        box.rect(50 - a, cy - b, 50 + a, cy + b, (1, 2, 3))
        assert mirrored(box, (1, 2, 3))
