#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Stdlib-only procedural illustration. Everything is drawn as filled spans
(ellipses, rounded rectangles, polygons, capsules) into an RGB buffer at
twice the final resolution, box-downsampled for smooth edges, then encoded
as a PNG by hand with zlib + struct. Deterministic: no randomness at all.
"""
import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2                      # supersample factor
BW, BH = W * SS, H * SS
buf = bytearray(BW * BH * 3)


def C(hexcode):
    return (int(hexcode[1:3], 16), int(hexcode[3:5], 16), int(hexcode[5:7], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x0, x1, color):
    """Fill one horizontal run in supersampled coordinates."""
    if y < 0 or y >= BH:
        return
    x0 = max(0, int(x0))
    x1 = min(BW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * BW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x, y, w, h, color):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, x * SS, (x + w) * SS - 1, color)


def ellipse(cx, cy, rx, ry, color):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, (cx - dx) * SS, (cx + dx) * SS, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x, y, w, h, r, color):
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(points)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * SS, xs[i + 1] * SS, color)


def capsule(x1, y1, x2, y2, r, color):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / (r * 0.45)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)


def arc(cx, cy, rx, ry, a0, a1, r, color):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / (r * 0.5)))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), r, color)


def blob(cx, cy, rx, ry, color, wobble=0.12, phase=0.0, rot=0.0, sag=0.0):
    """A lopsided organic blob: radius wobbles around the rim, and `sag`
    drags the right-hand side downward like soft dough giving up."""
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        k = 1 + wobble * math.sin(3 * a + phase) + 0.05 * math.sin(5 * a + phase * 2)
        px, py = rx * k * math.cos(a), ry * k * math.sin(a)
        py += sag * max(0.0, math.cos(a)) ** 2          # right side droops
        if py > 0:
            py *= 0.82                                    # flatter underside
        ca, sa = math.cos(rot), math.sin(rot)
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    polygon(pts, color)
    return pts


def sparkle(cx, cy, r, color):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], color)


def flour_puff(cx, cy, s, color):
    for dx, dy, r in ((0, 0, 1.0), (-0.8, 0.25, 0.68), (0.8, 0.25, 0.72),
                      (-0.35, -0.45, 0.6), (0.4, -0.4, 0.55)):
        circle(cx + dx * s, cy + dy * s, r * s, color)


def handprint(cx, cy, s, color, rot=0.0):
    """A little floury handprint: palm plus four finger pads."""
    ca, sa = math.cos(rot), math.sin(rot)

    def place(dx, dy, r):
        circle(cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s, r * s, color)

    place(0, 0.25, 0.52)
    for dx, dy, r in ((-0.62, -0.35, 0.2), (-0.24, -0.62, 0.22),
                      (0.16, -0.66, 0.22), (0.54, -0.45, 0.19),
                      (0.78, 0.15, 0.18)):
        place(dx, dy, r)


# ---------------------------------------------------------------- palette
CREAM_TOP, CREAM_BOT = C("#f7dfba"), C("#eebd8d")
WALL_SHADE = C("#e2a96f")
WOOD, WOOD_DARK, WOOD_LIGHT = C("#a96a3c"), C("#7e4a26"), C("#c98a52")
TEAL, TEAL_DARK = C("#2e6f6a"), C("#173f3e")
METAL, METAL_SHADE, METAL_DEEP = C("#f3ead9"), C("#d9c8a8"), C("#b39b72")
FACE = C("#23403f")
AMBER, AMBER_HOT = C("#ffb63e"), C("#ffe9a8")
CORAL, CORAL_DEEP = C("#e4573d"), C("#b93a26")
APRON, APRON_SHADE = C("#fff6e6"), C("#e8d9bd")
FLOUR, FLOUR_SHADE = C("#ffffff"), C("#f1e4cb")
CRUST, CRUST_DARK, CRUST_LIGHT = C("#c97e35"), C("#96531d"), C("#eda952")
CRUMB = C("#f6dcae")
ROSE = C("#f49a7a")
LEAF = C("#5d8a4c")


def background():
    for y in range(BH):
        t = y / BH
        span(y, 0, BW - 1, mix(CREAM_TOP, CREAM_BOT, t))
    # soft warm halo behind the hero (many faint steps, no hard rings)
    for i in range(14):
        r = 486 - i * 13
        ellipse(512, 500, r, r * 0.94,
                mix(CREAM_BOT, C("#fff3d6"), 0.10 + i * 0.028))
    # window, upper left: morning light, kept simple
    rrect(56, 64, 212, 262, 26, WOOD_DARK)
    rrect(72, 80, 180, 230, 18, C("#bfe0dd"))
    circle(150, 150, 40, C("#ffd76e"))
    ellipse(196, 128, 46, 20, FLOUR)
    ellipse(112, 236, 58, 24, C("#dcefe8"))
    rect(154, 80, 14, 230, WOOD_DARK)
    rect(72, 186, 180, 14, WOOD_DARK)
    rrect(44, 322, 236, 20, 9, WOOD)
    # potted herb on the sill
    polygon([(196, 322), (244, 322), (236, 282), (204, 282)], CORAL)
    for dx, dy, r in ((-14, -46, 20), (12, -58, 24), (30, -34, 17), (-30, -28, 16)):
        circle(220 + dx, 282 + dy, r, LEAF)
    # shelf, upper right, lifted clear of the loaf: two jars, nothing more
    rrect(796, 196, 200, 18, 8, WOOD)
    rrect(816, 118, 58, 80, 14, C("#f2e3c4"))
    rrect(816, 118, 58, 20, 10, CORAL)
    ellipse(845, 164, 19, 23, FLOUR)
    rrect(892, 134, 50, 64, 12, C("#dfe9dc"))
    rrect(892, 134, 50, 16, 8, TEAL)
    ellipse(917, 170, 14, 16, C("#c96f4a"))
    # bunting for a little celebration
    capsule(300, 52, 512, 104, 4, WOOD_DARK)
    capsule(512, 104, 724, 52, 4, WOOD_DARK)
    for i, col in enumerate((CORAL, AMBER, TEAL, CORAL, AMBER, TEAL)):
        t = (i + 0.5) / 6
        x = 300 + 424 * t
        y = 52 + 52 * math.sin(math.pi * t) + 4
        polygon([(x - 26, y), (x + 26, y), (x, y + 46)], col)
    # counter
    rect(0, 862, 1024, 162, WOOD)
    rect(0, 862, 1024, 16, WOOD_LIGHT)
    for y in (916, 968):
        rect(0, y, 1024, 5, WOOD_DARK)
    ellipse(512, 884, 330, 34, mix(WOOD, WOOD_DARK, 0.45))   # contact shadow


def loaf_and_board():
    # motion ticks: the loaf is thinking about sliding off to the right
    for x, y, dx, dy in ((836, 286, 36, -14), (852, 336, 40, -2), (840, 386, 34, 12)):
        capsule(x, y, x + dx, y + dy, 7, CORAL)
    # sweat drop flying off the sagging side
    blob(806, 256, 18, 28, C("#7fc4c9"), wobble=0.02, rot=0.5)
    ellipse(798, 246, 6, 10, FLOUR)
    # tilted board held clear above the head, low on the right
    rot = 0.10
    cx, cy = 516, 372
    pts = []
    for px, py in ((-306, -19), (306, -19), (288, 21), (-288, 21)):
        ca, sa = math.cos(rot), math.sin(rot)
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    polygon([(x, y + 14) for x, y in pts], WOOD_DARK)
    polygon(pts, WOOD_LIGHT)
    capsule(258, 356, 756, 406, 5, WOOD)
    # the loaf itself: huge, lopsided, right side sagging over the board edge
    blob(524, 268, 268, 126, CRUST_DARK, wobble=0.05, phase=0.7, rot=0.10, sag=54)
    blob(520, 256, 260, 120, CRUST, wobble=0.05, phase=0.7, rot=0.10, sag=52)
    blob(498, 222, 208, 84, CRUST_LIGHT, wobble=0.06, phase=1.9, rot=0.08, sag=30)
    # toasted shading along the underside
    blob(540, 330, 210, 34, mix(CRUST, CRUST_DARK, 0.55), wobble=0.08, phase=0.7, rot=0.10)
    # flour dusting settled on top
    blob(450, 170, 138, 36, mix(CRUST_LIGHT, FLOUR, 0.55), wobble=0.16, phase=0.4, rot=0.06)
    blob(626, 196, 88, 29, mix(CRUST_LIGHT, FLOUR, 0.45), wobble=0.18, phase=2.2, rot=0.14)
    # scored slashes opening up, pale crumb inside
    for x, y, r in ((372, 224, 0.5), (498, 198, 0.42), (618, 224, 0.55)):
        blob(x, y, 62, 16, CRUST_DARK, wobble=0.03, rot=r)
        blob(x, y - 3, 54, 11, CRUMB, wobble=0.03, rot=r)
    # little cracks in the crust
    for x, y, dx, dy in ((420, 292, 34, 10), (566, 282, 30, 14), (668, 306, 26, 10)):
        capsule(x, y, x + dx, y + dy, 4, CRUST_DARK)
    # a drip of dough escaping over the right edge
    blob(772, 344, 32, 54, CRUST, wobble=0.10, phase=1.2)
    blob(766, 324, 22, 32, CRUST_LIGHT, wobble=0.10, phase=1.2)
    # crumbs and flour scattered on the board
    for x, y, r in ((302, 362, 9), (352, 374, 7), (694, 398, 8), (734, 384, 6)):
        circle(x, y, r, CRUMB)
    ellipse(332, 372, 40, 8, FLOUR)
    ellipse(708, 410, 46, 8, FLOUR)


def robot():
    # arms first, reaching up to grip the board (drawn under the body)
    capsule(348, 700, 258, 440, 34, METAL_SHADE)
    capsule(348, 700, 258, 440, 26, METAL)
    capsule(676, 700, 766, 456, 34, METAL_SHADE)
    capsule(676, 700, 766, 456, 26, METAL)
    # coral cuffs where the arms meet the hands
    capsule(282, 508, 268, 468, 30, CORAL)
    capsule(742, 524, 756, 484, 30, CORAL)
    # little legs and shoes peeking under the apron
    rrect(414, 848, 56, 40, 16, METAL_SHADE)
    rrect(554, 848, 56, 40, 16, METAL_SHADE)
    ellipse(438, 892, 52, 20, CORAL_DEEP)
    ellipse(586, 892, 52, 20, CORAL_DEEP)
    ellipse(438, 884, 52, 18, CORAL)
    ellipse(586, 884, 52, 18, CORAL)
    # body
    blob(512, 758, 196, 150, METAL_SHADE, wobble=0.01)
    blob(512, 748, 192, 146, METAL, wobble=0.01)
    # apron with straps, pocket and floury handprints
    polygon([(408, 664), (616, 664), (664, 872), (360, 872)], APRON_SHADE)
    polygon([(416, 656), (608, 656), (652, 862), (372, 862)], APRON)
    capsule(440, 664, 452, 606, 13, CORAL)
    capsule(584, 664, 572, 606, 13, CORAL)
    rrect(462, 776, 100, 66, 14, APRON_SHADE)
    rrect(470, 784, 84, 50, 10, APRON)
    handprint(446, 724, 34, C("#e3cf9f"), rot=-0.4)
    handprint(592, 742, 30, C("#e3cf9f"), rot=0.5)
    ellipse(512, 690, 66, 20, FLOUR)
    # apron waist tie: one coral band across the front
    capsule(398, 762, 626, 762, 9, CORAL)
    # head: big rounded dome, ears, antenna
    circle(322, 548, 34, METAL_SHADE)
    circle(702, 548, 34, METAL_SHADE)
    circle(322, 548, 20, TEAL)
    circle(702, 548, 20, TEAL)
    # antenna leaning away from the board, flour puff on its tip
    capsule(420, 408, 386, 356, 9, METAL_DEEP)
    circle(380, 346, 20, CORAL)
    ellipse(373, 339, 7, 5, C("#ff9a80"))
    flour_puff(356, 322, 15, FLOUR)
    rrect(330, 402, 364, 292, 118, METAL_SHADE)
    rrect(330, 392, 364, 292, 118, METAL)
    # face screen
    rrect(366, 440, 292, 206, 84, TEAL_DARK)
    rrect(366, 432, 292, 206, 84, FACE)
    ellipse(452, 478, 86, 30, mix(FACE, C("#7fb3aa"), 0.35))  # screen sheen
    # left eye: wide, glowing, looking up at the loaf in wonder
    for r, col in ((46, mix(FACE, AMBER, 0.35)), (36, AMBER)):
        circle(448, 532, r, col)
    circle(448, 524, 17, AMBER_HOT)
    circle(460, 512, 8, FLOUR)
    # right eye: squinting with pride, a happy squeezed arc
    arc(584, 540, 38, 30, math.pi * 1.08, math.pi * 1.92, 11, AMBER)
    arc(584, 540, 38, 30, math.pi * 1.08, math.pi * 1.92, 5, AMBER_HOT)
    # raised proud brows
    arc(448, 500, 44, 26, math.pi * 1.15, math.pi * 1.75, 7, AMBER)
    arc(584, 506, 40, 24, math.pi * 1.2, math.pi * 1.8, 7, AMBER)
    # rosy cheeks and a small, very pleased smile
    ellipse(404, 596, 30, 17, mix(FACE, ROSE, 0.75))
    ellipse(622, 596, 30, 17, mix(FACE, ROSE, 0.75))
    arc(512, 584, 40, 30, math.pi * 0.18, math.pi * 0.82, 9, AMBER)
    # flour dusted all over the face and dome
    blob(396, 452, 58, 30, FLOUR, wobble=0.22, phase=1.1, rot=-0.4)
    blob(640, 446, 52, 26, FLOUR, wobble=0.22, phase=2.6, rot=0.5)
    blob(512, 408, 96, 26, FLOUR, wobble=0.2, phase=0.2)
    for x, y, r in ((388, 560, 12), (652, 566, 10), (500, 640, 9), (428, 636, 8)):
        circle(x, y, r, FLOUR)
    # neckerchief over the chin of the dome, knot front and centre
    polygon([(458, 664), (566, 664), (512, 720)], CORAL_DEEP)
    polygon([(466, 658), (558, 658), (512, 710)], CORAL)
    circle(512, 664, 16, CORAL_DEEP)
    # hands gripping the board, floury fingers
    for hx, hy in ((252, 422), (772, 438)):
        circle(hx, hy, 40, METAL_SHADE)
        circle(hx, hy - 6, 38, METAL)
        for dx in (-24, 0, 24):
            circle(hx + dx, hy - 34, 15, METAL)
            circle(hx + dx, hy - 40, 10, FLOUR)
        handprint(hx, hy + 2, 20, FLOUR)


def foreground():
    # flour puffs drifting around the triumph
    flour_puff(196, 470, 34, FLOUR)
    flour_puff(838, 560, 28, FLOUR)
    flour_puff(168, 660, 24, mix(CREAM_BOT, FLOUR, 0.8))
    flour_puff(866, 720, 22, mix(CREAM_BOT, FLOUR, 0.8))
    for x, y, r in ((240, 300, 20), (790, 96, 16), (150, 820, 14), (890, 420, 15)):
        sparkle(x, y, r, C("#ffcf5e"))
    # counter props: flour sack left, mixing bowl right
    blob(150, 838, 74, 62, C("#e8d3ac"), wobble=0.06, phase=0.9)
    ellipse(150, 786, 52, 18, FLOUR)
    rrect(112, 824, 76, 40, 10, CORAL)
    ellipse(150, 844, 22, 12, APRON)
    polygon([(792, 830), (944, 830), (912, 896), (824, 896)], TEAL_DARK)
    polygon([(792, 822), (944, 822), (912, 888), (824, 888)], TEAL)
    ellipse(868, 822, 76, 16, C("#7fb3aa"))
    ellipse(868, 818, 62, 12, CRUMB)
    capsule(896, 812, 952, 764, 9, WOOD)
    # spilled flour trail across the counter: irregular, half-swept
    for x, y, rx, ph in ((300, 906, 58, 0.4), (700, 922, 70, 1.7), (512, 938, 86, 2.9)):
        blob(x, y, rx, 11, mix(WOOD, FLOUR, 0.55), wobble=0.22, phase=ph)
    for x, y in ((238, 924), (612, 910), (790, 940), (408, 954)):
        circle(x, y, 6, mix(WOOD, FLOUR, 0.7))


def render():
    background()
    loaf_and_board()
    robot()
    foreground()


def downsample():
    """Box-downsample the supersampled buffer to 1024x1024 RGB rows."""
    rows = []
    stride = BW * 3
    for y in range(H):
        top = buf[(2 * y) * stride:(2 * y + 1) * stride]
        bot = buf[(2 * y + 1) * stride:(2 * y + 2) * stride]
        row = bytearray(W * 3)
        for x in range(W):
            i, j = x * 6, x * 3
            row[j] = (top[i] + top[i + 3] + bot[i] + bot[i + 3] + 2) >> 2
            row[j + 1] = (top[i + 1] + top[i + 4] + bot[i + 1] + bot[i + 4] + 2) >> 2
            row[j + 2] = (top[i + 2] + top[i + 5] + bot[i + 2] + bot[i + 5] + 2) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


def main():
    render()
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    write_png(out_dir / "entry.png", downsample())


if __name__ == "__main__":
    main()
