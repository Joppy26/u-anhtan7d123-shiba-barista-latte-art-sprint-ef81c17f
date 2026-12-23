#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint.

A deterministic, standard-library-only illustration rendered with a small
scanline rasterizer at 2x supersampling, then box-downsampled to 1024x1024.
No randomness, time, network, fonts, or external assets are used.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS

# Palette (RGB)
INK = (62, 34, 24)
WALL_TOP = (255, 214, 154)
WALL_BOT = (238, 154, 92)
CREAM = (255, 243, 214)
PAPER = (255, 248, 226)
ORANGE = (232, 116, 43)
ORANGE_D = (190, 78, 28)
ORANGE_L = (250, 155, 72)
FUR_CREAM = (255, 232, 190)
PINK = (244, 139, 139)
PINK_D = (205, 84, 94)
TEAL = (22, 112, 104)
TEAL_D = (13, 76, 74)
TEAL_L = (49, 151, 140)
RED = (190, 47, 45)
RED_D = (139, 31, 36)
BROWN = (105, 58, 31)
BROWN_D = (72, 38, 22)
WOOD = (146, 82, 42)
WOOD_L = (190, 116, 60)
WOOD_D = (104, 54, 28)
COFFEE = (105, 52, 24)
COFFEE_L = (151, 82, 38)
STEEL = (190, 202, 210)
STEEL_D = (112, 128, 140)
STEEL_L = (235, 244, 248)
WHITE = (255, 252, 244)
GOLD = (255, 190, 64)
GREEN = (74, 139, 72)
GREEN_D = (43, 96, 55)
BLUE = (112, 190, 220)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def blend(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t + 0.5) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, color):
        """Fill one horizontal span in supersampled pixel coordinates."""
        if y < 0 or y >= H:
            return
        x0 = clamp(int(round(x0)), 0, W)
        x1 = clamp(int(round(x1)), 0, W)
        if x1 <= x0:
            return
        start = (y * W + x0) * 3
        self.px[start:start + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def rect(self, x, y, w, h, color):
        x0, x1 = x * SS, (x + w) * SS
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x0, x1, color)

    def gradient(self, top, bottom):
        for yy in range(H):
            self.span(yy, 0, W, blend(top, bottom, yy / max(1, H - 1)))

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0 = int(math.floor(cy - ry))
        y1 = int(math.ceil(cy + ry))
        for yy in range(y0, y1 + 1):
            t = (yy + 0.5 - cy) / ry
            if -1.0 <= t <= 1.0:
                dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
                self.span(yy, cx - dx, cx + dx, color)

    def ellipse_outlined(self, cx, cy, rx, ry, color, outline=INK, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, color)

    def polygon(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        y0 = int(math.floor(min(ys)))
        y1 = int(math.ceil(max(ys)))
        n = len(pts)
        for yy in range(y0, y1 + 1):
            yc = yy + 0.5
            nodes = []
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                    nodes.append(x_a + (yc - y_a) * (x_b - x_a) / (y_b - y_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, nodes[i], nodes[i + 1], color)

    def polygon_outlined(self, points, color, outline=INK, ow=7):
        cx = sum(p[0] for p in points) / len(points)
        cy = sum(p[1] for p in points) / len(points)
        grown = []
        for x, y in points:
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy) or 1.0
            grown.append((x + dx / d * ow, y + dy / d * ow))
        self.polygon(grown, outline)
        self.polygon(points, color)

    def rounded_rect(self, x, y, w, h, r, color):
        r = min(r, w / 2, h / 2)
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.ellipse(cx, cy, r, r, color)

    def rounded_rect_outlined(self, x, y, w, h, r, color, outline=INK, ow=7):
        self.rounded_rect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
        self.rounded_rect(x, y, w, h, r, color)

    def capsule(self, x1, y1, x2, y2, width, color):
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d * width / 2, dx / d * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.ellipse(x1, y1, width / 2, width / 2, color)
        self.ellipse(x2, y2, width / 2, width / 2, color)

    def polyline(self, points, width, color):
        for a, b in zip(points, points[1:]):
            self.capsule(a[0], a[1], b[0], b[1], width, color)

    def polyline_outlined(self, points, width, color, outline=INK, ow=6):
        self.polyline(points, width + 2 * ow, outline)
        self.polyline(points, width, color)

    def bezier(self, p0, p1, p2, p3, steps=42):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            x = u**3 * p0[0] + 3 * u*u*t * p1[0] + 3 * u*t*t * p2[0] + t**3 * p3[0]
            y = u**3 * p0[1] + 3 * u*u*t * p1[1] + 3 * u*t*t * p2[1] + t**3 * p3[1]
            pts.append((x, y))
        return pts

    def curve(self, p0, p1, p2, p3, width, color):
        self.polyline(self.bezier(p0, p1, p2, p3), width, color)

    def curve_outlined(self, p0, p1, p2, p3, width, color, outline=INK, ow=6):
        pts = self.bezier(p0, p1, p2, p3)
        self.polyline(pts, width + 2 * ow, outline)
        self.polyline(pts, width, color)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color, steps=48):
        pts = []
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color)
        return pts


# Tiny hand-drawn 5x7 bitmap letters, only for the cafe sign.
FONT = {
    "S": ["01110", "10001", "10000", "01110", "00001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    " ": ["00000"] * 7,
}


def draw_text(c, text, cx, y, cell, color):
    width = len(text) * 6 * cell - cell
    x = cx - width / 2
    for ch in text:
        glyph = FONT[ch]
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "1":
                    c.rect(x + col * cell, y + row * cell, cell, cell, color)
        x += 6 * cell


def lamp(c, x, y):
    c.capsule(x, 0, x, y - 52, 7, INK)
    c.polygon_outlined([(x - 62, y), (x + 62, y), (x + 30, y - 58), (x - 30, y - 58)],
                       TEAL_D, ow=6)
    c.ellipse(x, y + 8, 62, 17, GOLD)
    c.ellipse(x, y + 24, 34, 28, (255, 224, 130))
    c.ellipse(x - 10, y + 15, 11, 8, WHITE)


def shelf_cups(c, x, y, flip=1):
    c.rounded_rect_outlined(x, y, 190, 18, 8, WOOD, ow=5)
    for i, col in enumerate((RED, TEAL_L, GOLD)):
        cx = x + 38 + i * 58
        c.rounded_rect_outlined(cx - 20, y - 42, 40, 42, 8, col, ow=5)
        c.arc(cx + flip * 24, y - 21, 13, 14, -75, 75, 7, INK, steps=20)
        c.rect(cx - 20, y - 42, 40, 9, WHITE)


def menu_board(c):
    c.rounded_rect_outlined(42, 150, 205, 255, 18, (48, 70, 66), ow=8)
    c.rounded_rect(62, 170, 165, 215, 12, (62, 92, 86))
    draw_text(c, "CAFE", 144, 188, 5, CREAM)
    # chalk-like menu lines and a little cup sketch
    for i, w in enumerate((118, 88, 126, 76, 104)):
        c.rounded_rect(82, 252 + i * 27, w, 9, 4, (214, 230, 214))
    c.capsule(82, 238, 208, 238, 5, (214, 230, 214))


def espresso_machine(c):
    # Hints of a machine on the right, behind the counter.
    c.rounded_rect_outlined(790, 470, 198, 225, 24, STEEL, ow=7)
    c.rounded_rect(812, 492, 154, 62, 14, STEEL_D)
    c.ellipse(850, 523, 17, 17, RED)
    c.ellipse(900, 523, 17, 17, GOLD)
    c.ellipse(946, 523, 13, 13, TEAL_L)
    c.rounded_rect_outlined(842, 575, 92, 48, 10, STEEL_D, ow=5)
    c.capsule(888, 623, 888, 660, 13, INK)
    c.capsule(934, 623, 970, 682, 13, STEEL_D)
    c.rounded_rect(812, 666, 154, 18, 8, INK)


def plant(c, x, y):
    c.polygon_outlined([(x - 42, y), (x + 42, y), (x + 30, y + 72), (x - 30, y + 72)],
                       RED, ow=6)
    for dx, dy, rx, ry in ((-42, -48, 20, 48), (0, -72, 23, 58), (44, -46, 20, 46),
                           (-20, -30, 18, 38), (24, -28, 18, 38)):
        c.ellipse_outlined(x + dx, y + dy, rx, ry, GREEN, ow=5)
    c.ellipse(x - 6, y - 82, 9, 22, (126, 190, 105))


def background(c):
    c.gradient(WALL_TOP, WALL_BOT)
    # warm wall panels / bokeh-like cafe lights, kept subtle
    for x, y, r, col in ((105, 92, 34, (255, 232, 170)), (918, 96, 40, (255, 226, 158)),
                         (760, 205, 24, (255, 220, 150)), (278, 120, 20, (255, 226, 160))):
        c.ellipse(x, y, r, r, col)
    # sign
    c.rounded_rect_outlined(342, 34, 340, 82, 22, BROWN_D, ow=7)
    c.rounded_rect(358, 48, 308, 54, 15, (255, 238, 198))
    draw_text(c, "SHIBA CAFE", 512, 60, 5, BROWN_D)
    lamp(c, 128, 118)
    lamp(c, 896, 118)
    menu_board(c)
    shelf_cups(c, 782, 318)
    shelf_cups(c, 782, 430)
    plant(c, 112, 620)
    espresso_machine(c)


def tail(c):
    # Big curled Shiba tail peeking out on the left.
    pts = c.bezier((330, 700), (170, 720), (118, 560), (205, 492))
    pts += c.bezier((205, 492), (282, 438), (342, 520), (286, 580))[1:]
    pts += c.bezier((286, 580), (244, 622), (188, 590), (206, 540))[1:]
    c.polyline(pts, 104, INK)
    c.polyline(pts, 88, ORANGE)
    c.polyline(pts[18:52], 58, ORANGE_L)
    c.polyline(pts[58:], 52, FUR_CREAM)
    # dark spiral line so the curl reads as a curled tail, not a blob
    spiral = c.bezier((300, 676), (196, 668), (164, 556), (226, 516))
    spiral += c.bezier((226, 516), (282, 482), (318, 544), (272, 584))[1:]
    c.polyline(spiral, 9, INK)


def body_and_apron(c):
    # Torso behind the counter.
    c.ellipse_outlined(512, 690, 252, 235, ORANGE, ow=8)
    c.ellipse(430, 610, 118, 150, ORANGE_L)
    # shirt shoulders
    c.polygon([(300, 590), (724, 590), (760, 800), (264, 800)], CREAM)
    # apron: bib + skirt, bold teal so "barista" reads at thumbnail size
    c.polygon_outlined([(390, 552), (634, 552), (690, 838), (334, 838)], TEAL, ow=8)
    c.polygon([(390, 552), (512, 552), (470, 838), (334, 838)], TEAL_L)
    c.capsule(398, 558, 350, 492, 24, TEAL_D)
    c.capsule(626, 558, 674, 492, 24, TEAL_D)
    c.capsule(352, 690, 672, 690, 16, TEAL_D)
    # pocket with a tiny paw print
    c.rounded_rect_outlined(452, 716, 120, 92, 16, TEAL_D, ow=6)
    c.ellipse(512, 772, 25, 19, CREAM)
    for dx, dy in ((-34, -20), (-12, -30), (12, -30), (34, -20)):
        c.ellipse(512 + dx, 772 + dy, 10, 13, CREAM)
    # red neckerchief, big enough to show below the chin
    c.polygon_outlined([(424, 528), (600, 528), (512, 668)], RED, ow=7)
    c.polygon([(424, 528), (512, 528), (512, 668)], RED_D)
    c.ellipse_outlined(512, 548, 30, 24, GOLD, ow=5)
    # apron bib details that stay visible above the cup
    c.capsule(396, 578, 628, 578, 10, TEAL_D)
    c.ellipse(448, 640, 24, 18, CREAM)
    for dx, dy in ((-32, -18), (-11, -27), (11, -27), (32, -18)):
        c.ellipse(448 + dx, 640 + dy, 9, 12, CREAM)
    c.rounded_rect_outlined(540, 616, 74, 34, 8, GOLD, ow=5)
    c.ellipse(577, 633, 11, 11, BROWN_D)


def head(c):
    # Triangular ears first.
    c.polygon_outlined([(330, 300), (356, 112), (486, 226)], ORANGE, ow=9)
    c.polygon_outlined([(694, 300), (668, 112), (538, 226)], ORANGE, ow=9)
    c.polygon([(366, 272), (382, 168), (452, 232)], PINK)
    c.polygon([(658, 272), (642, 168), (572, 232)], PINK)
    # Big head.
    c.ellipse_outlined(512, 382, 238, 208, ORANGE, ow=9)
    c.ellipse(425, 318, 130, 118, ORANGE_L)
    # Cream cheeks / muzzle mask, classic Shiba markings.
    c.ellipse(512, 474, 176, 122, FUR_CREAM)
    c.ellipse(372, 438, 92, 86, FUR_CREAM)
    c.ellipse(652, 438, 92, 86, FUR_CREAM)
    c.ellipse(512, 322, 92, 62, (255, 240, 205))
    # Bandana / cap band across the forehead, knot at the side.
    c.polygon_outlined([(292, 286), (732, 286), (704, 204), (320, 204)], TEAL, ow=8)
    c.polygon([(292, 286), (512, 286), (512, 204), (320, 204)], TEAL_L)
    for x in (370, 455, 540, 625):
        c.ellipse(x, 246, 13, 13, CREAM)
    c.polygon_outlined([(716, 232), (790, 196), (782, 282)], RED, ow=6)
    c.polygon_outlined([(720, 258), (800, 268), (742, 326)], RED_D, ow=6)
    c.ellipse_outlined(716, 250, 27, 27, RED, ow=6)
    # Focused brows, angled down toward the cup.
    c.capsule(358, 346, 450, 364, 21, INK)
    c.capsule(666, 346, 574, 364, 21, INK)
    # Eyes locked downward: dark ovals, pupils low and inward, hard highlights.
    for cx in (414, 610):
        c.ellipse_outlined(cx, 402, 39, 47, WHITE, ow=6)
        c.ellipse(cx + (12 if cx < 512 else -12), 426, 23, 27, INK)
        c.ellipse(cx + (4 if cx < 512 else -20), 412, 8, 10, WHITE)
    # Nose and concentrated mouth, tongue tip poking out.
    c.ellipse_outlined(512, 478, 43, 29, INK, ow=5)
    c.ellipse(496, 466, 15, 8, (128, 104, 96))
    c.curve((512, 506), (512, 528), (486, 540), (462, 528), 10, INK)
    c.curve((512, 506), (512, 528), (538, 540), (562, 528), 10, INK)
    c.polygon_outlined([(492, 532), (532, 532), (526, 578), (498, 578)], PINK, ow=5)
    c.capsule(512, 540, 512, 568, 6, PINK_D)
    # Blush + one heroic sweat drop.
    c.ellipse(344, 478, 42, 22, PINK)
    c.ellipse(680, 478, 42, 22, PINK)
    c.polygon_outlined([(770, 330), (806, 402), (734, 402)], BLUE, ow=6)
    c.ellipse(770, 398, 36, 30, BLUE)
    c.ellipse(756, 386, 10, 16, WHITE)


def counter(c):
    # Counter top surface, then the wooden front.
    c.polygon_outlined([(0, 792), (1024, 792), (1024, 1024), (0, 1024)], WOOD, ow=0)
    c.polygon([(0, 748), (1024, 748), (1024, 812), (0, 812)], WOOD_L)
    c.capsule(0, 748, 1024, 748, 12, INK)
    c.capsule(0, 812, 1024, 812, 10, WOOD_D)
    for x in (90, 300, 724, 934):
        c.capsule(x, 838, x, 1006, 9, WOOD_D)
    c.capsule(0, 922, 1024, 922, 8, WOOD_D)
    # small props: beans jar left, croissant plate right
    c.rounded_rect_outlined(58, 646, 96, 104, 18, (255, 238, 205), ow=6)
    c.rounded_rect_outlined(50, 626, 112, 30, 12, RED, ow=6)
    for x, y in ((84, 700), (116, 716), (92, 732), (128, 690), (106, 676)):
        c.ellipse(x, y, 15, 10, COFFEE)
        c.capsule(x - 8, y, x + 8, y, 4, COFFEE_L)
    c.ellipse_outlined(904, 758, 104, 30, WHITE, ow=6)
    c.ellipse_outlined(904, 736, 72, 38, (222, 150, 72), ow=6)
    c.ellipse(904, 722, 46, 22, (240, 178, 96))
    for dx in (-38, 0, 38):
        c.capsule(904 + dx, 712, 904 + dx - 10, 740, 8, BROWN)


def arms_pitcher_and_stream(c):
    # Left paw (viewer left) braced on the counter for stability.
    c.curve_outlined((352, 640), (268, 690), (238, 730), (252, 772), 82, ORANGE, ow=7)
    c.ellipse_outlined(258, 778, 58, 38, FUR_CREAM, ow=7)
    for dx in (-30, 0, 30):
        c.capsule(258 + dx, 756, 258 + dx, 782, 7, INK)
    # Soft steam first, so the pitcher overlaps it instead of vice versa.
    for x, flip in ((412, 1), (690, -1)):
        pts = c.bezier((x, 736), (x - 30 * flip, 700), (x + 30 * flip, 668),
                       (x - 6 * flip, 628))
        c.polyline(pts, 13, (255, 238, 210))
    # Steel milk pitcher, tilted toward the cup: rounded jug body, spout
    # pinched down-left to (600, 646), stream falls from there to the heart.
    c.polygon_outlined([(600, 646), (646, 588), (716, 556), (790, 584),
                        (778, 692), (716, 728), (646, 714), (618, 678)],
                       STEEL, ow=8)
    c.polygon([(600, 646), (646, 588), (700, 564), (672, 716), (646, 714),
               (618, 678)], STEEL_L)
    c.polygon([(736, 566), (790, 584), (778, 692), (716, 728), (700, 716)],
              STEEL_D)
    # slanted mouth with milk visible inside
    c.polygon_outlined([(646, 588), (716, 556), (790, 584), (724, 620),
                        (664, 620)], STEEL_D, ow=6)
    c.polygon([(668, 594), (718, 570), (768, 588), (722, 610), (682, 610)],
              WHITE)
    # spout lip
    c.polygon_outlined([(600, 646), (646, 588), (664, 620), (626, 664)],
                       STEEL_L, ow=6)
    # handle on the right
    c.arc(806, 640, 42, 56, -82, 96, 30, INK, steps=36)
    c.arc(806, 640, 42, 56, -82, 96, 17, STEEL_D, steps=36)
    # Right arm drawn over the machine/pitcher edge so the grip connects:
    # orange forearm in from the shoulder, cream paw wrapped on the handle.
    c.curve_outlined((668, 616), (748, 606), (796, 592), (812, 596), 76,
                     ORANGE, ow=7)
    c.ellipse_outlined(818, 600, 52, 43, FUR_CREAM, ow=7)
    for dx in (-26, 2, 30):
        c.capsule(818 + dx, 570, 818 + dx - 6, 604, 7, INK)
    # Thin white milk stream: short, near-vertical, dark edge so it reads
    # against the apron but narrow enough not to look like a straw.
    stream = c.bezier((604, 650), (592, 700), (570, 744), (548, 786))
    c.polyline(stream, 13, INK)
    c.polyline(stream, 7, WHITE)
    c.ellipse(548, 790, 15, 7, WHITE)


def cup_with_latte_art(c):
    # Saucer
    c.ellipse_outlined(548, 972, 238, 42, WHITE, ow=7)
    c.ellipse(548, 966, 178, 28, (226, 232, 236))
    # Cup body: big foreground ceramic cup, red outside.
    c.polygon_outlined([(356, 792), (740, 792), (700, 956), (396, 956)], RED, ow=9)
    c.polygon([(356, 792), (512, 792), (492, 956), (396, 956)], (214, 72, 62))
    c.polygon([(640, 792), (740, 792), (700, 956), (620, 956)], RED_D)
    # handle
    c.arc(756, 868, 62, 66, -78, 82, 44, INK, steps=40)
    c.arc(756, 868, 62, 66, -78, 82, 29, RED, steps=40)
    # paw print on the cup
    c.ellipse(548, 916, 34, 25, CREAM)
    for dx, dy in ((-46, -26), (-16, -38), (16, -38), (46, -26)):
        c.ellipse(548 + dx, 916 + dy, 13, 16, CREAM)
    # Coffee surface (perspective ellipse) with a bold cream heart.
    c.ellipse_outlined(548, 792, 192, 62, COFFEE, ow=9)
    c.ellipse(548, 792, 168, 50, COFFEE_L)
    c.ellipse(548, 792, 150, 43, COFFEE)
    # heart: two lobes + tapered point, squashed for perspective
    c.ellipse(508, 780, 42, 24, CREAM)
    c.ellipse(588, 780, 42, 24, CREAM)
    c.polygon([(470, 786), (626, 786), (548, 832)], CREAM)
    c.ellipse(548, 792, 20, 11, COFFEE_L)
    # rosetta-ish side strokes
    for s in (-1, 1):
        for i in range(3):
            y = 772 + i * 13
            c.curve((548 + s * 78, y), (548 + s * 112, y - 4),
                    (548 + s * 128, y + 4), (548 + s * 140, y + 10), 7, CREAM)
    # (steam curls are drawn earlier, behind the pitcher)


def draw_scene(c):
    background(c)
    tail(c)
    body_and_apron(c)
    head(c)
    counter(c)
    arms_pitcher_and_stream(c)
    cup_with_latte_art(c)
    # The stream must land visibly on the heart: redraw its last stretch.
    stream = c.bezier((604, 650), (592, 700), (570, 744), (548, 786))
    c.polyline(stream, 12, INK)
    c.polyline(stream, 6, WHITE)
    c.ellipse(548, 788, 14, 7, WHITE)


def downsample(canvas):
    """Box-downsample the 2x canvas to SIZE x SIZE RGB rows."""
    rows = []
    src = canvas.px
    for y in range(SIZE):
        row = bytearray(SIZE * 3)
        base0 = (2 * y) * W * 3
        base1 = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i0 = base0 + 6 * x
            i1 = base1 + 6 * x
            o = 3 * x
            row[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3] + 2) // 4
            row[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4] + 2) // 4
            row[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5] + 2) // 4
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main():
    canvas = Canvas()
    draw_scene(canvas)
    data = png_bytes(downsample(canvas))

    here = os.path.dirname(os.path.abspath(__file__))
    written = []

    def write_best_effort(path):
        try:
            with open(path, "wb") as fh:
                fh.write(data)
        except OSError:
            return False
        print("wrote", path, len(data), "bytes")
        written.append(path)
        return True

    output_writable = os.path.isdir("/output") and os.access("/output", os.W_OK)
    if output_writable:
        write_best_effort("/output/entry.png")
    # Local copies are best-effort only: in the grading sandbox the repo
    # directory is read-only, and that must never fail the program.
    write_best_effort(os.path.join(here, "entry.png"))
    if not output_writable:
        try:
            out_dir = os.path.join(here, "output")
            os.makedirs(out_dir, exist_ok=True)
            write_best_effort(os.path.join(out_dir, "entry.png"))
        except OSError:
            pass
    if not written:
        raise OSError("could not write entry.png to any target")


if __name__ == "__main__":
    main()
