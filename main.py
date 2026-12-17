#!/usr/bin/env python3
"""Night Shift Operator: retro-futuristic mission patch.

Stdlib only, deterministic. Draws at 2x and box-downsamples to a
1024x1024 PNG at /output/entry.png (or argv[1]).

Design: a circular sleeve patch on midnight navy. Cream stitched
border, a robot operator bust (dome helmet, single glowing lens eye,
headphones, chest gauge) under a crescent moon and a tilted orbit
ring, retro horizon stripes, and crisp block lettering:
NIGHT SHIFT / OPERATOR / 03:00.
"""
import math
import os
import struct
import sys
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
NAVY = (10, 26, 54)
DEEP = (6, 16, 36)
CREAM = (244, 233, 208)
ORANGE = (232, 106, 44)
MUSTARD = (242, 183, 5)
TEAL = (42, 157, 143)
RED = (199, 62, 52)
INK = (8, 18, 38)

buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    y = int(y); x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if 0 <= y < H and x1 >= x0:
        i = (y * W + x0) * 3
        buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def fill(c):
    global buf
    buf = bytearray(bytes(c) * (W * H))


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, c)


def circle(cx, cy, r, c):
    for yy in range(int((cy - r) * S), int((cy + r) * S) + 1):
        dy = yy / S - cy
        if abs(dy) <= r:
            dx = math.sqrt(r * r - dy * dy)
            span(yy, (cx - dx) * S, (cx + dx) * S, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        dy = (yy / S - cy) / ry
        if abs(dy) <= 1:
            dx = rx * math.sqrt(1 - dy * dy)
            span(yy, (cx - dx) * S, (cx + dx) * S, c)


def ring(cx, cy, r_out, r_in, c):
    for yy in range(int((cy - r_out) * S), int((cy + r_out) * S) + 1):
        dy = yy / S - cy
        if abs(dy) > r_out:
            continue
        dxo = math.sqrt(r_out * r_out - dy * dy)
        if abs(dy) < r_in:
            dxi = math.sqrt(r_in * r_in - dy * dy)
            span(yy, (cx - dxo) * S, (cx - dxi) * S, c)
            span(yy, (cx + dxi) * S, (cx + dxo) * S, c)
        else:
            span(yy, (cx - dxo) * S, (cx + dxo) * S, c)


def polygon(pts, c):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * S, xs[i + 1] * S, c)


def thick_line(x1, y1, x2, y2, w, c):
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(n + 1):
        t = i / n
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def arc(cx, cy, r, a0, a1, w, c):
    n = max(8, int(abs(a1 - a0) * r * S / 2))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, c)


def star(cx, cy, r, c):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    polygon(pts, c)


def sparkle(cx, cy, r, c):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
             (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
             (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
             (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], c)


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    ':': ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    '-': ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ' ': ["00000"] * 7,
}


def text(cx, cy, s, px, c, tracking=1.6):
    """Block lettering, centred at (cx, cy); px = glyph pixel size."""
    adv = (5 + tracking) * px
    total = adv * len(s) - tracking * px
    x = cx - total / 2
    for ch in s:
        g = FONT[ch]
        for row in range(7):
            for col in range(5):
                if g[row][col] == '1':
                    rect(x + col * px, cy - 3.5 * px + row * px, px, px, c)
        x += adv
    return total


def mask_outside_circle(cx, cy, r, c):
    for yy in range(H):
        dy = yy / S - cy
        if abs(dy) >= r:
            span(yy, 0, W - 1, c)
        else:
            dx = math.sqrt(r * r - dy * dy)
            span(yy, 0, (cx - dx) * S, c)
            span(yy, (cx + dx) * S, W - 1, c)


def draw():
    fill(DEEP)
    # faint background stars outside the patch
    for (x, y, r) in [(70, 90, 7), (950, 70, 9), (90, 940, 8), (940, 950, 7),
                      (150, 470, 5), (880, 500, 5), (500, 40, 6)]:
        sparkle(x, y, r, (70, 100, 140))

    cx = cy = 512
    # ---- patch body ----
    circle(cx, cy, 478, CREAM)          # outer cream border
    circle(cx, cy, 448, ORANGE)         # orange pinstripe
    circle(cx, cy, 438, NAVY)           # inner field

    # stars in the field
    for (x, y, r) in [(215, 300, 13), (820, 275, 15), (800, 228, 10),
                      (222, 232, 9), (855, 430, 11), (170, 455, 11),
                      (680, 130, 8), (340, 125, 8)]:
        sparkle(x, y, r, CREAM)
    for (x, y) in [(300, 250), (720, 330), (640, 210), (400, 205),
                   (180, 560), (850, 580), (790, 520), (235, 520)]:
        circle(x, y, 5, MUSTARD)

    # crescent moon, upper left of the emblem
    circle(300, 330, 62, MUSTARD)
    circle(332, 312, 54, NAVY)

    # retro horizon stripes (clipped by the mask below)
    for i, c in enumerate([TEAL, MUSTARD, ORANGE, RED]):
        rect(80, 700 + i * 32, 864, 18, c)

    # ---- orbit ring behind the helmet ----
    for i in range(181):
        a = math.pi * i / 180
        x = cx + 300 * math.cos(a)
        y = 470 + 105 * math.sin(a) - 60 * math.cos(a)
        circle(x, y, 7, TEAL)
    # little satellite riding the left end of the orbit swoosh
    rect(164, 516, 38, 24, MUSTARD)
    rect(240, 516, 38, 24, MUSTARD)
    circle(221, 528, 19, CREAM)
    circle(221, 528, 9, ORANGE)

    # ---- operator bust ----
    # torso: teal uniform trapezoid with cream collar
    polygon([(352, 800), (392, 612), (632, 612), (672, 800)], TEAL)
    polygon([(352, 800), (392, 612), (632, 612), (672, 800)], TEAL)
    polygon([(448, 612), (512, 700), (576, 612), (540, 612),
             (512, 652), (484, 612)], CREAM)
    rect(500, 688, 24, 112, ORANGE)     # centre placket
    # chest gauge (left) and star badge (right)
    circle(438, 712, 34, CREAM)
    circle(438, 712, 26, NAVY)
    thick_line(438, 712, 456, 694, 7, MUSTARD)
    circle(438, 712, 6, ORANGE)
    star(588, 712, 30, MUSTARD)
    star(588, 712, 30, MUSTARD)

    # neck
    rect(482, 560, 60, 62, ORANGE)
    rect(482, 560, 60, 14, RED)

    # headphones: band + cups
    arc(cx, 452, 168, math.pi * 1.02, math.pi * 1.98, 26, ORANGE)
    ellipse(348, 478, 34, 58, ORANGE)
    ellipse(676, 478, 34, 58, ORANGE)
    ellipse(348, 478, 17, 36, RED)
    ellipse(676, 478, 17, 36, RED)
    # mic boom to the mouth grille
    thick_line(672, 522, 596, 566, 12, CREAM)
    circle(592, 568, 13, MUSTARD)

    # helmet dome + face
    circle(cx, 448, 150, CREAM)
    circle(cx, 462, 128, NAVY)
    # dome highlight stripe
    arc(cx, 448, 150, math.pi * 1.18, math.pi * 1.52, 16, MUSTARD)
    # antenna with star tip (kept clear of the lettering above)
    thick_line(cx, 300, cx, 262, 12, CREAM)
    star(cx, 244, 24, MUSTARD)

    # single big lens eye + small dial eye
    circle(478, 448, 52, TEAL)
    circle(478, 448, 52, TEAL)
    circle(478, 448, 34, DEEP)
    circle(462, 432, 13, CREAM)
    ring(478, 448, 52, 44, CREAM)
    circle(578, 448, 26, ORANGE)
    circle(578, 448, 15, DEEP)
    circle(570, 440, 6, CREAM)
    # brow bar
    rect(414, 382, 196, 16, ORANGE)
    # mouth grille
    for i in range(4):
        rect(466 + i * 26, 532, 13, 34, TEAL)
    # cheek bolts
    circle(410, 512, 10, MUSTARD)
    circle(614, 512, 10, MUSTARD)

    # raised hand holding a wrench, right side
    thick_line(648, 700, 742, 596, 44, TEAL)
    circle(748, 588, 34, CREAM)
    thick_line(748, 588, 806, 492, 26, MUSTARD)
    ring(818, 472, 34, 19, MUSTARD)
    polygon([(818, 438), (852, 438), (852, 478), (818, 478)], NAVY)

    # clip everything to the inner field, then redraw borders
    mask_outside_circle(cx, cy, 438, DEEP)
    ring(cx, cy, 478, 448, CREAM)
    ring(cx, cy, 448, 438, ORANGE)
    # stitching: dashed navy ring on the cream border
    for i in range(72):
        if i % 2 == 0:
            a0 = 2 * math.pi * i / 72
            arc(cx, cy, 463, a0, a0 + 2 * math.pi / 72 * 0.72, 7, NAVY)

    # ---- lettering (sized to sit inside the circle's chord at its
    # height, so no letter ever lands on the cream border) ----
    text(cx, 172, "NIGHT SHIFT", 7.6, CREAM)
    rect(cx - 150, 208, 300, 7, ORANGE)
    # bottom ribbon, inside the chord at its height
    polygon([(308, 838), (716, 838), (746, 878), (716, 918),
             (308, 918), (278, 878)], ORANGE)
    text(cx, 878, "OPERATOR", 8, NAVY)
    # 03:00 pill overlapping the ribbon's top edge
    rect(cx - 82, 798, 164, 46, NAVY)
    rect(cx - 82, 798, 164, 6, MUSTARD)
    text(cx, 824, "03:00", 4.8, CREAM)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            o = (y * 1024 + x) * 3
            n = S * S
            out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * 3072:(y + 1) * 3072]
                   for y in range(1024))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    draw()
    size = write_png(out, downsample())
    assert size <= 1024 * 1024, size
    print(f"wrote {out} 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
