#!/usr/bin/env python3
"""Behold, Bread (Mostly) - original stdlib-only illustration.

A tiny flour-dusted kitchen robot presents its first, hilariously
lopsided sourdough overhead like a trophy. Pure Python 3 stdlib:
hand-rolled raster canvas + PNG encoder (zlib/struct only).
Deterministic, no network, writes 1024x1024 PNG.
"""
import math
import os
import struct
import zlib

W = H = 1024


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def blend(self, x, y, color, a=1.0):
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            if a >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                b = 1.0 - a
                self.px[i] = clamp(color[0] * a + self.px[i] * b)
                self.px[i + 1] = clamp(color[1] * a + self.px[i + 1] * b)
                self.px[i + 2] = clamp(color[2] * a + self.px[i + 2] * b)

    def vgrad(self, top, bottom):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = bytes(clamp(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            row = c * self.w
            self.px[y * self.w * 3:(y + 1) * self.w * 3] = row

    def ellipse(self, cx, cy, rx, ry, color, a=1.0, rot=0.0):
        cr, sr = math.cos(rot), math.sin(rot)
        ext = int(math.hypot(rx, ry)) + 2
        for y in range(int(cy - ext), int(cy + ext) + 1):
            for x in range(int(cx - ext), int(cx + ext) + 1):
                dx, dy = x - cx, y - cy
                u = (dx * cr + dy * sr) / rx
                v = (-dx * sr + dy * cr) / ry
                d = u * u + v * v
                if d <= 1.0:
                    edge = min(1.0, (1.0 - math.sqrt(d)) * min(rx, ry) / 1.5 + 0.5)
                    self.blend(x, y, color, a * edge)

    def circle(self, cx, cy, r, color, a=1.0):
        self.ellipse(cx, cy, r, r, color, a)

    def rrect(self, x0, y0, x1, y1, r, color, a=1.0):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                qx = max(x0 + r - x, 0, x - (x1 - r))
                qy = max(y0 + r - y, 0, y - (y1 - r))
                d = math.hypot(qx, qy)
                if d <= r:
                    self.blend(x, y, color, a * min(1.0, (r - d) / 1.5 + 0.5))

    def polygon(self, pts, color, a=1.0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    self.blend(x, y, color, a)

    def capsule(self, x1, y1, x2, y2, r, color, a=1.0):
        lo_x, hi_x = int(min(x1, x2) - r - 2), int(max(x1, x2) + r + 2)
        lo_y, hi_y = int(min(y1, y2) - r - 2), int(max(y1, y2) + r + 2)
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy or 1.0
        for y in range(lo_y, hi_y + 1):
            for x in range(lo_x, hi_x + 1):
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
                d = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
                if d <= r:
                    self.blend(x, y, color, a * min(1.0, (r - d) / 1.5 + 0.5))

    def arc(self, cx, cy, rx, ry, a0, a1, r, color, a=1.0):
        steps = max(24, int(abs(a1 - a0) * max(rx, ry)))
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            self.circle(cx + rx * math.cos(t), cy + ry * math.sin(t), r, color, a)

    def ring(self, cx, cy, rx, ry, r, color, a=1.0):
        self.arc(cx, cy, rx, ry, 0, math.tau, r, color, a)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        d = os.path.dirname(path)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


# palette
INK = (74, 44, 42)
CREAM = (255, 246, 226)
FLOUR = (255, 252, 245)
TEAL = (38, 150, 143)
TEAL_D = (24, 105, 104)
TEAL_L = (120, 205, 190)
AMBER = (255, 183, 71)
CRUST = (196, 116, 48)
CRUST_D = (150, 76, 32)
CRUST_L = (238, 170, 92)
WOOD = (166, 104, 62)
WOOD_D = (124, 72, 40)
PINK = (244, 141, 141)


def flour_patch(c, cx, cy, s, a=0.92):
    for dx, dy, r in ((0, 0, 1.0), (-0.8, 0.25, 0.62), (0.75, 0.2, 0.7),
                      (-0.35, -0.55, 0.55), (0.45, -0.5, 0.5), (0.1, 0.55, 0.6)):
        c.circle(cx + dx * s, cy + dy * s, r * s, FLOUR, a)


def sparkle(c, cx, cy, s, color=AMBER):
    c.polygon([(cx, cy - s), (cx + s * 0.22, cy - s * 0.22), (cx + s, cy),
               (cx + s * 0.22, cy + s * 0.22), (cx, cy + s),
               (cx - s * 0.22, cy + s * 0.22), (cx - s, cy),
               (cx - s * 0.22, cy - s * 0.22)], color, 0.95)


def background(c):
    c.vgrad((255, 233, 196), (246, 183, 132))
    # soft morning glow, upper left
    for r, a in ((430, 0.10), (320, 0.12), (220, 0.14)):
        c.circle(190, 150, r, (255, 250, 215), a)
    # faint wall tiles
    for x in range(64, W, 128):
        c.capsule(x, 0, x, 880, 2, (232, 170, 125), 0.35)
    for y in range(96, 880, 128):
        c.capsule(0, y, W, y, 2, (232, 170, 125), 0.30)
    # arched window, left
    c.rrect(56, 84, 272, 420, 90, (255, 248, 220))
    c.rrect(76, 104, 252, 400, 74, (255, 214, 150))
    c.circle(150, 205, 52, (255, 236, 170))
    c.ellipse(132, 392, 62, 30, (244, 166, 110), 0.8)
    c.ellipse(218, 398, 52, 24, (233, 146, 96), 0.8)
    c.capsule(164, 104, 164, 400, 7, (196, 128, 84))
    c.capsule(76, 262, 252, 262, 7, (196, 128, 84))
    # little shelf with jars, right (kept quiet so the joke stays centre)
    c.rrect(806, 238, 986, 258, 8, WOOD_D)
    for x, h, col in ((838, 74, (214, 120, 90)), (892, 96, (120, 168, 150)),
                      (948, 64, (226, 170, 92))):
        c.rrect(x - 24, 238 - h, x + 24, 238, 14, col, 0.92)
        c.rrect(x - 16, 238 - h - 14, x + 16, 238 - h + 4, 6, WOOD_D, 0.92)
        c.ellipse(x - 8, 238 - h // 2, 7, h // 3, FLOUR, 0.28)
    # hanging ladle silhouette, far right
    c.capsule(958, 300, 958, 372, 6, (150, 96, 70), 0.8)
    c.circle(958, 398, 27, (150, 96, 70), 0.75)
    c.circle(950, 390, 12, (246, 183, 132), 0.8)
    # counter / table
    c.polygon([(0, 884), (W, 884), (W, H), (0, H)], (176, 112, 66))
    c.polygon([(0, 884), (W, 884), (W, 908), (0, 908)], (205, 142, 88))
    for x in range(40, W, 170):
        c.capsule(x, 916, x - 26, H, 3, WOOD_D, 0.45)
    c.ellipse(512, 918, 300, 34, (120, 66, 38), 0.35)


def flour_sack(c):
    # tipped sack, bottom left: the scene of the crime
    c.ellipse(150, 902, 150, 34, FLOUR, 0.95)          # spilled pile
    c.ellipse(96, 888, 74, 30, FLOUR)
    c.ellipse(232, 896, 66, 24, FLOUR, 0.9)
    c.polygon([(66, 906), (84, 792), (196, 762), (252, 838), (226, 906)],
              (222, 190, 148))
    c.polygon([(84, 792), (196, 762), (214, 800), (104, 828)], (238, 212, 172))
    c.ellipse(150, 790, 58, 22, FLOUR)                  # flour heaped in mouth
    c.ring(158, 846, 34, 30, 5, (176, 128, 84), 0.85)   # stamped wheat ring
    c.capsule(158, 866, 158, 828, 4, (176, 128, 84), 0.9)
    for s in (-1, 1):
        c.capsule(158, 846, 158 + 18 * s, 832, 4, (176, 128, 84), 0.9)
        c.capsule(158, 856, 158 + 18 * s, 844, 4, (176, 128, 84), 0.9)
    flour_patch(c, 118, 856, 26, 0.8)
    # tiny flour footprints marching away from the sack
    for x, y, r in ((300, 928, 13), (344, 946, 12), (392, 930, 11)):
        c.ellipse(x, y, r, r * 0.62, FLOUR, 0.85)


def robot(c):
    # legs: knees buckling under the load
    c.capsule(438, 852, 408, 902, 30, TEAL_D)
    c.capsule(586, 852, 622, 902, 30, TEAL_D)
    c.ellipse(398, 912, 56, 20, INK)                    # shoes
    c.ellipse(638, 912, 56, 20, INK)
    c.ellipse(398, 904, 52, 17, (96, 58, 54))
    c.ellipse(638, 904, 52, 17, (96, 58, 54))
    flour_patch(c, 420, 902, 15, 0.85)

    # arms raised, straining up to the tilted board (drawn before body)
    c.capsule(356, 668, 292, 470, 34, TEAL_D)           # left arm, straighter
    c.capsule(356, 668, 292, 470, 25, TEAL)
    c.capsule(668, 668, 742, 512, 34, TEAL_D)           # right arm, wobbling out
    c.capsule(668, 668, 742, 512, 25, TEAL)
    c.circle(322, 566, 30, TEAL_L)                      # elbow joints
    c.circle(712, 588, 30, TEAL_L)
    c.circle(322, 566, 13, TEAL_D)
    c.circle(712, 588, 13, TEAL_D)
    flour_patch(c, 306, 512, 20, 0.85)
    flour_patch(c, 728, 548, 18, 0.85)

    # body
    c.rrect(336, 622, 688, 884, 92, TEAL_D)
    c.rrect(348, 612, 688, 876, 92, TEAL)
    c.ellipse(420, 700, 46, 96, TEAL_L, 0.45)           # enamel sheen
    # apron
    c.polygon([(420, 656), (604, 656), (646, 862), (378, 862)], CREAM)
    c.polygon([(420, 656), (604, 656), (614, 716), (410, 716)], (250, 232, 198))
    c.capsule(420, 656, 452, 612, 10, (226, 120, 96))   # apron straps
    c.capsule(604, 656, 572, 612, 10, (226, 120, 96))
    c.rrect(462, 776, 562, 838, 16, (250, 232, 198))    # pocket
    c.ring(512, 806, 26, 22, 4, (214, 164, 116), 0.8)
    # flour handprint slapped on the apron
    c.ellipse(452, 748, 26, 30, FLOUR, 0.95)
    for dx, dy in ((-30, -34), (-11, -44), (9, -46), (28, -36), (40, -8)):
        c.capsule(452, 742, 452 + dx, 742 + dy, 9, FLOUR, 0.95)
    flour_patch(c, 586, 742, 30, 0.9)
    flour_patch(c, 512, 676, 22, 0.85)
    # chest light: a proud little heart-ish lamp
    c.circle(512, 640, 15, AMBER)
    c.circle(507, 635, 5, FLOUR)

    # head
    c.circle(338, 540, 34, TEAL_D)                      # ear knobs
    c.circle(686, 540, 34, TEAL_D)
    c.circle(338, 540, 17, AMBER)
    c.circle(686, 540, 17, AMBER)
    c.rrect(344, 424, 692, 652, 104, TEAL_D)
    c.rrect(356, 412, 692, 644, 104, (168, 222, 205))
    c.rrect(386, 446, 662, 620, 84, (52, 58, 74))       # face screen
    c.ellipse(452, 486, 88, 30, FLOUR, 0.14)            # screen sheen
    # eyes: one wide and glowing, one squinting with pride
    c.circle(462, 528, 44, (255, 214, 120), 0.35)       # glow halo
    c.circle(462, 528, 33, AMBER)
    c.circle(462, 528, 17, INK)
    c.circle(450, 514, 10, FLOUR)
    c.arc(588, 536, 36, 26, math.pi * 1.08, math.pi * 1.92, 11, AMBER)
    c.arc(588, 488, 40, 20, math.pi * 1.15, math.pi * 1.85, 8, (255, 214, 120))
    c.arc(462, 478, 42, 20, math.pi * 1.2, math.pi * 1.8, 8, (255, 214, 120))
    # open, delighted mouth with one tiny tooth
    c.ellipse(524, 592, 44, 34, (120, 52, 52))
    c.ellipse(524, 606, 30, 18, (232, 120, 120))
    c.polygon([(500, 566), (524, 566), (512, 588)], FLOUR)
    c.arc(524, 578, 48, 34, math.pi * 0.12, math.pi * 0.88, 7, (255, 214, 120))
    # cheeks
    c.ellipse(420, 584, 30, 18, PINK, 0.75)
    c.ellipse(632, 584, 30, 18, PINK, 0.75)
    # flour lost the fight all over the face and head
    flour_patch(c, 404, 466, 30, 0.95)
    flour_patch(c, 648, 470, 24, 0.9)
    flour_patch(c, 612, 606, 18, 0.85)
    flour_patch(c, 430, 622, 16, 0.8)
    # chef hat knocked clean off, crumpled on the counter by its foot
    c.ellipse(300, 892, 62, 24, FLOUR)
    c.circle(268, 876, 30, FLOUR)
    c.circle(316, 868, 34, FLOUR)
    c.rrect(248, 884, 356, 908, 10, (244, 236, 218))
    # bent antenna with a flour puff on the tip
    c.capsule(636, 430, 688, 372, 8, TEAL_D)
    c.capsule(688, 372, 716, 386, 8, TEAL_D)
    flour_patch(c, 722, 392, 17, 0.95)


def loaf_and_board(c):
    # forearms reaching the board underside
    c.capsule(292, 472, 292, 392, 25, TEAL)
    c.capsule(742, 514, 742, 452, 25, TEAL)
    flour_patch(c, 292, 428, 16, 0.85)

    # ---- the loaf: huge, lopsided, sagging off the low end ----
    c.ellipse(536, 276, 308, 134, CRUST_D, 1.0, 0.10)   # crust shadow mass
    c.ellipse(528, 262, 302, 130, CRUST, 1.0, 0.10)
    c.ellipse(470, 222, 218, 92, CRUST_L, 0.85, 0.08)   # baked highlight
    c.ellipse(392, 196, 120, 56, (248, 196, 122), 0.8, 0.05)
    # the drooping right end, sliding off like it has given up
    c.ellipse(798, 378, 88, 100, CRUST_D, 1.0, 0.35)
    c.ellipse(790, 366, 80, 92, CRUST, 1.0, 0.35)
    c.ellipse(848, 456, 50, 68, CRUST, 1.0, 0.25)       # sagging drip of dough
    c.ellipse(852, 512, 30, 34, CRUST_L, 1.0, 0.2)
    c.ellipse(756, 330, 44, 60, CRUST_L, 0.7, 0.35)
    # pale under-baked belly where it folds over the edge
    c.ellipse(812, 420, 46, 62, (246, 214, 164), 0.9, 0.35)
    # scoring slashes, cream against crust
    for cx, cy in ((386, 226), (512, 204), (638, 228)):
        c.arc(cx, cy + 26, 52, 40, math.pi * 1.18, math.pi * 1.72, 13,
              (252, 232, 196))
        c.arc(cx, cy + 32, 52, 40, math.pi * 1.22, math.pi * 1.68, 5,
              CRUST_D, 0.5)
    # flour dusting still on the crust
    flour_patch(c, 430, 176, 34, 0.55)
    flour_patch(c, 610, 172, 28, 0.5)
    flour_patch(c, 300, 248, 24, 0.45)
    # a brave little flag planted in the summit
    c.capsule(452, 150, 452, 84, 5, WOOD_D)
    c.polygon([(452, 84), (522, 100), (452, 122)], (226, 96, 84))
    c.circle(478, 102, 9, FLOUR)

    # ---- board, tilted so the loaf is clearly winning ----
    c.polygon([(188, 340), (860, 428), (852, 466), (196, 380)], WOOD_D)
    c.polygon([(188, 340), (860, 428), (856, 452), (194, 366)], WOOD)
    c.capsule(232, 356, 816, 436, 4, WOOD_D, 0.6)       # grain
    c.capsule(252, 368, 700, 428, 3, (196, 138, 88), 0.7)
    flour_patch(c, 300, 352, 20, 0.8)
    flour_patch(c, 664, 414, 18, 0.75)

    # mitten hands gripping the board from underneath
    for hx, hy in ((292, 392), (742, 452)):
        c.circle(hx, hy, 40, TEAL_D)
        c.circle(hx, hy - 6, 36, TEAL_L)
        for dx in (-26, 0, 26):
            c.capsule(hx + dx, hy - 18, hx + dx, hy - 52, 13, TEAL_L)
            c.circle(hx + dx, hy - 54, 13, TEAL_L)
        flour_patch(c, hx, hy + 8, 17, 0.9)

    # steam curls: fresh out of the oven, somehow
    for cx, cy, s in ((348, 128, 34), (624, 112, 40), (748, 156, 28)):
        pts = [(cx + s * 0.55 * math.sin(t * 2.4), cy - t * s * 1.7)
               for t in (i / 14 for i in range(15))]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            c.capsule(x1, y1, x2, y2, 7, FLOUR, 0.7)
    # presentation sparkles around the trophy loaf
    sparkle(c, 196, 206, 30)
    sparkle(c, 884, 252, 34)
    sparkle(c, 838, 128, 24)
    sparkle(c, 262, 96, 20)
    # crumbs escaping off the drooping end, with motion ticks
    for x, y, r in ((902, 520, 13), (928, 586, 10), (884, 632, 8), (940, 668, 7)):
        c.circle(x, y, r, CRUST_L)
        c.capsule(x, y - r - 26, x, y - r - 8, 4, WOOD_D, 0.55)
    c.capsule(896, 420, 936, 404, 6, WOOD_D, 0.6)       # wobble ticks
    c.capsule(906, 462, 950, 458, 6, WOOD_D, 0.6)


def finishing(c):
    # rolling pin abandoned on the counter, right
    c.capsule(796, 928, 946, 906, 26, (222, 178, 128))
    c.capsule(796, 928, 946, 906, 26, WOOD_D, 0.0)
    c.capsule(762, 934, 800, 927, 11, WOOD_D)
    c.capsule(942, 907, 980, 900, 11, WOOD_D)
    flour_patch(c, 868, 914, 22, 0.85)
    # scattered flour + a few heroic dust motes in the light
    for x, y, r in ((120, 958, 16), (520, 962, 20), (700, 948, 13),
                    (452, 940, 11), (96, 620, 7), (920, 720, 8),
                    (150, 520, 6), (884, 560, 6), (700, 300, 5)):
        c.circle(x, y, r, FLOUR, 0.8)
    # effort sweat drop flying off the robot
    c.polygon([(716, 470), (738, 512), (694, 512)], (120, 196, 232))
    c.circle(716, 508, 22, (120, 196, 232))
    c.circle(708, 500, 7, FLOUR, 0.9)
    # gentle warm vignette
    for x, y in ((0, 0), (W, 0), (0, H), (W, H)):
        c.circle(x, y, 330, (120, 60, 40), 0.10)


def render():
    c = Canvas(W, H)
    background(c)
    flour_sack(c)
    robot(c)
    loaf_and_board(c)
    finishing(c)
    return c


def main():
    c = render()
    try:
        n = c.save_png("/output/entry.png")
        print("wrote /output/entry.png", n)
    except OSError:
        os.makedirs("output", exist_ok=True)
        n = c.save_png("output/entry.png")
        print("wrote output/entry.png", n)


if __name__ == "__main__":
    main()
