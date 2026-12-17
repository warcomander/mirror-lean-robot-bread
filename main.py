#!/usr/bin/env python3
"""The Loaf Leans Left, So He Leans Right.

A tiny flour-dusted kitchen robot proudly holds a hilariously lopsided
sourdough loaf. The loaf balloons and leans far to the left; the little
robot leans just as far to the right to counterbalance it, one foot
skidding through spilled flour, eyes closed in pure proud bliss.

Pure standard library: a small scanline rasterizer at 2x supersampling,
box-downsampled to exactly 1024x1024, written as a PNG with zlib.
Deterministic: no randomness, no clock, no network.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
SW = W * SS
SH = H * SS

# palette: warm orange / brown / cream / teal, thick dark outlines
INK = (58, 36, 28)
CREAM = (255, 243, 219)
WALL_TOP = (255, 226, 178)
WALL_BOT = (247, 196, 138)
FLOOR = (196, 124, 74)
FLOOR_D = (170, 100, 56)
WINDOW = (255, 214, 150)
WINDOW_GLOW = (255, 236, 190)
TEAL = (64, 160, 158)
TEAL_D = (38, 116, 118)
TEAL_L = (140, 214, 205)
ROBOT = (255, 248, 232)
APRON = (255, 205, 120)
APRON_D = (240, 168, 78)
MITT = (226, 84, 70)
MITT_D = (190, 56, 48)
LOAF = (222, 150, 72)
LOAF_L = (244, 190, 110)
LOAF_D = (176, 104, 44)
CRUST = (150, 82, 34)
WOOD = (150, 92, 50)
WOOD_D = (116, 66, 34)
FLOUR = (255, 255, 250)
ROSE = (250, 150, 140)
LAMP = (255, 190, 84)

canvas = [bytearray(SW * 3) for _ in range(SH)]


def _span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0))
    x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    row = canvas[y]
    row[x0 * 3:(x1 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def poly(pts, col):
    """Filled polygon, points in final-image coordinates."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(SH - 1, int(math.ceil(max(ys))))
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = p[i]
            bx, by = p[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, math.ceil(xs[i] - 0.5), math.floor(xs[i + 1] - 0.5), col)


def ellipse(cx, cy, rx, ry, col, rot=0.0, a0=0.0, a1=2 * math.pi, steps=72):
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    if abs((a1 - a0) - 2 * math.pi) > 1e-9:
        pts.append((cx, cy))
    poly(pts, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col, steps=48)


def line(x0, y0, x1, y1, width, col):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist / max(1.0, width * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, col)


def polyline(pts, width, col):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, col)


def arc(cx, cy, rx, ry, a0, a1, width, col, rot=0.0, steps=40):
    cr, sr = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    polyline(pts, width, col)


def outlined_ellipse(cx, cy, rx, ry, col, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot=rot)
    ellipse(cx, cy, rx, ry, col, rot=rot)


def rot_pt(x, y, px, py, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    dx, dy = x - px, y - py
    return (px + dx * ca - dy * sa, py + dx * sa + dy * ca)


# ---------------------------------------------------------------- scene
def background():
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        for sy in range(y * SS, (y + 1) * SS):
            canvas[sy][:] = bytes(col) * SW
    # small round window, top left, clear of the loaf
    circle(150, 150, 96, INK)
    circle(150, 150, 85, WINDOW)
    circle(126, 126, 44, WINDOW_GLOW)
    line(150, 65, 150, 235, 9, INK)
    # hanging lamp, top right
    line(884, 0, 884, 104, 9, INK)
    poly([(824, 178), (944, 178), (910, 102), (858, 102)], INK)
    poly([(836, 168), (932, 168), (904, 110), (864, 110)], TEAL)
    circle(884, 186, 24, INK)
    circle(884, 186, 17, LAMP)
    # floor
    poly([(0, 832), (1024, 832), (1024, 1024), (0, 1024)], FLOOR)
    line(0, 832, 1024, 832, 10, INK)
    for x in (90, 330, 580, 830):
        line(x, 1024, x + 120, 838, 7, FLOOR_D)
    line(0, 930, 1024, 930, 6, FLOOR_D)


def flour_floor():
    ellipse(540, 940, 340, 58, FLOUR)
    ellipse(300, 918, 150, 38, FLOUR)
    ellipse(800, 952, 160, 40, FLOUR)
    arc(460, 912, 190, 44, math.radians(15), math.radians(150), 13, FLOOR_D)
    arc(510, 930, 230, 50, math.radians(20), math.radians(140), 11, FLOOR_D)
    for cx, cy, r in [(286, 866, 24), (344, 842, 16), (846, 882, 18)]:
        circle(cx, cy, r, FLOUR)


def _loaf_profile(scale=1.0, cx=385, cy=428):
    # hand-placed silhouette: ballooned round left, long slope down to a
    # squished flat tail on the right; Catmull-Rom smoothed closed curve
    ctrl = [(212, 528), (430, 524), (566, 512), (602, 492), (588, 452),
            (506, 398), (424, 314), (332, 256), (248, 280), (188, 358),
            (174, 452)]
    pts = []
    n = len(ctrl)
    for i in range(n):
        p0, p1, p2, p3 = (ctrl[(i - 1) % n], ctrl[i], ctrl[(i + 1) % n],
                          ctrl[(i + 2) % n])
        for j in range(14):
            t = j / 14
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            pts.append((cx + (x - cx) * scale, cy + (y - cy) * scale))
    return pts


def loaf():
    """Huge lopsided sourdough: ballooned high on the left, sloping down
    to a squished flat tail on the right, tipping toward the left."""
    poly(_loaf_profile(1.045), INK)
    poly(_loaf_profile(1.0), LOAF)
    ellipse(300, 368, 118, 88, LOAF_L, rot=math.radians(-14))
    ellipse(258, 326, 56, 34, (252, 214, 150), rot=math.radians(-22))
    # sagging fold where the balloon collapses into the flat tail
    arc(478, 452, 44, 74, math.radians(-64), math.radians(76), 11, CRUST,
        rot=math.radians(-8))
    # sourdough scoring: three curved slashes following the dome
    for cx, cy, r in [(252, 356, 58), (318, 402, 66), (386, 442, 56)]:
        arc(cx, cy, r, r * 0.62, math.radians(196), math.radians(318), 24,
            CRUST, rot=math.radians(24))
        arc(cx, cy, r, r * 0.62, math.radians(196), math.radians(318), 12,
            (252, 226, 178), rot=math.radians(24))
    # one small slash on the flat tail
    arc(536, 486, 34, 16, math.radians(190), math.radians(330), 15, CRUST)
    arc(536, 486, 34, 16, math.radians(190), math.radians(330), 7,
        (252, 226, 178))
    for cx, cy, r in [(226, 300, 17), (300, 272, 13), (186, 356, 11)]:
        circle(cx, cy, r, FLOUR)


def tray():
    # wide wooden tray tipping down toward the heavy left side
    poly([(138, 524), (812, 488), (812, 534), (164, 574)], INK)
    poly([(154, 528), (796, 496), (796, 526), (178, 560)], WOOD)
    line(190, 548, 760, 516, 7, WOOD_D)
    for cx, cy, r in [(240, 532, 15), (680, 508, 12)]:
        ellipse(cx, cy, r, r * 0.45, FLOUR)


def robot():
    """Tiny robot leaning to the RIGHT (shear: the higher a part sits, the
    further right it shifts), the exact mirror of the left-leaning loaf.
    Head stays fully above the tray so the blissful face reads."""
    def S(x, y):
        return (x + (900 - y) * 0.24, y)

    def sell(cx, cy, rx, ry, col, ow=0):
        x, y = S(cx, cy)
        if ow:
            ellipse(x, y, rx + ow, ry + ow, INK)
        ellipse(x, y, rx, ry, col)

    def sline(x0, y0, x1, y1, w, col):
        a, b = S(x0, y0), S(x1, y1)
        line(a[0], a[1], b[0], b[1], w, col)

    def sarc(cx, cy, rx, ry, a0, a1, w, col):
        x, y = S(cx, cy)
        arc(x, y, rx, ry, a0, a1, w, col)

    # legs: one planted under the body, one skidding far left in flour
    sline(622, 756, 640, 884, 36, INK)
    sline(622, 756, 640, 884, 24, TEAL_D)
    sell(648, 898, 50, 21, TEAL, ow=6)
    sline(560, 762, 404, 856, 36, INK)
    sline(560, 762, 404, 856, 24, TEAL_D)
    sell(372, 864, 52, 21, TEAL, ow=6)

    # round little body
    sell(592, 648, 126, 134, ROBOT, ow=9)
    sell(592, 684, 102, 96, TEAL_L)
    # apron, following the belly
    poly([S(512, 596), S(672, 596), S(696, 772), S(488, 772)], INK)
    poly([S(524, 608), S(660, 608), S(680, 758), S(504, 758)], APRON)
    sline(520, 600, 576, 540, 13, APRON_D)
    sline(664, 600, 608, 540, 13, APRON_D)
    # flour handprint on the apron
    hx, hy = S(600, 686)
    circle(hx, hy, 26, FLOUR)
    for dx, dy in [(-24, -34), (-8, -42), (9, -42), (25, -34), (38, -8)]:
        fx, fy = S(600 + dx, 686 + dy)
        ellipse(fx, fy, 8, 24, FLOUR, rot=math.radians(dx * 0.7))
    for cx, cy, r in [(548, 742, 15), (652, 646, 12)]:
        x, y = S(cx, cy)
        circle(x, y, r, FLOUR)

    # arms up to the tray underside: bare left hand, oversized mitt right
    sline(492, 618, 428, 540, 42, INK)
    sline(492, 618, 428, 540, 28, TEAL)
    sell(420, 532, 28, 28, ROBOT, ow=6)
    sline(692, 612, 742, 534, 42, INK)
    sline(692, 612, 742, 534, 28, TEAL)
    sell(752, 526, 44, 56, MITT, ow=8)
    sarc(752, 526, 28, 40, math.radians(205), math.radians(325), 8, MITT_D)
    mx, my = S(772, 478)
    circle(mx, my, 13, FLOUR)

    # head: cream dome, fully above the tray
    sell(592, 392, 116, 104, ROBOT, ow=9)
    sell(592, 406, 94, 82, (255, 252, 242))
    sell(472, 402, 21, 30, TEAL, ow=6)
    sell(712, 402, 21, 30, TEAL, ow=6)
    # flour cap: one flat splat on top of the dome, not a woolly wig
    for cx, cy, rx, ry in [(548, 312, 42, 24), (600, 300, 46, 26),
                           (644, 318, 34, 20)]:
        x, y = S(cx, cy)
        ellipse(x, y, rx, ry, FLOUR)
    sline(592, 296, 592, 244, 12, INK)
    sell(592, 232, 19, 19, MITT, ow=5)
    # pure proud bliss: closed happy eyes, wide smile, rosy cheeks
    sarc(544, 404, 29, 23, math.radians(15), math.radians(165), 13, INK)
    sarc(640, 404, 29, 23, math.radians(15), math.radians(165), 13, INK)
    sarc(592, 434, 44, 36, math.radians(18), math.radians(162), 14, INK)
    sell(524, 452, 24, 16, ROSE)
    sell(660, 452, 24, 16, ROSE)
    x, y = S(668, 440)
    circle(x, y, 15, FLOUR)
    x, y = S(652, 462)
    circle(x, y, 9, FLOUR)


def flour_air():
    for cx, cy, r in [(128, 452, 11), (900, 620, 10), (940, 520, 8),
                      (470, 216, 9), (540, 168, 7), (104, 640, 8)]:
        circle(cx, cy, r, FLOUR)


def tremble():
    # small trembling arcs by the straining arms: the tray is HEAVY
    for cx, cy in [(486, 560), (742, 586)]:
        arc(cx, cy, 34, 34, math.radians(120), math.radians(210), 7, INK)
        arc(cx, cy, 50, 50, math.radians(128), math.radians(202), 6, INK)


def render():
    background()
    flour_floor()
    robot()
    tray()
    loaf()
    flour_air()
    tremble()


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = canvas[y * SS]
        r1 = canvas[y * SS + 1]
        base = y * W * 3
        for x in range(W):
            i = x * SS * 3
            o = base + x * 3
            out[o] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
            out[o + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
            out[o + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    render()
    rgb = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), rgb)


if __name__ == "__main__":
    main()
