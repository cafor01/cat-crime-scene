#!/usr/bin/env python3
"""Cat Crime Scene: Wordless Comedy.

Draws a single wordless 1024x1024 illustration: a huge grey tabby cat sits
tall and proud on a sunny garden table, chin lifted, eyes half-lidded and
looking away, one paw raised mid-lick, a green leaf stuck on its head. Beside
it a terracotta flowerpot lies tipped over, cracked, with dark soil spilled
and the plant upside-down, roots up. A watering can sits upright, untouched,
and a butterfly flees. No text, no lettering, no speech bubbles.

Stdlib only (struct, zlib, math, os, sys). Deterministic: every pixel comes
from fixed coordinates and a fixed palette, so two runs are byte-identical.

Output: /output/entry.png (override with argv[1] or env ENTRY_OUTPUT).
"""
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette ---
OUTLINE = (43, 32, 39)          # near-black plum ink
WHITE = (255, 250, 240)

WALL = (245, 228, 195)          # warm cream wall
WINDOW_FRAME = (178, 116, 66)
WINDOW_FRAME_DARK = (138, 84, 46)
SKY = (158, 210, 226)
SKY_LIGHT = (206, 234, 240)
SUN = (250, 203, 92)
HILL = (146, 182, 104)

TABLE = (206, 139, 82)          # sunny wooden table top
TABLE_LIGHT = (222, 158, 100)
TABLE_BAND = (170, 104, 60)
TABLE_FRONT = (132, 78, 44)
SHADOW = (166, 102, 60)

CAT = (142, 144, 154)           # grey tabby
CAT_LIGHT = (182, 184, 194)
CAT_DARK = (74, 76, 90)         # tabby stripes
CAT_CREAM = (238, 230, 216)     # chest, muzzle
PINK = (238, 158, 168)
EYE_WHITE = (247, 242, 224)
EYE_IRIS = (196, 214, 98)

TERRA = (204, 100, 58)          # terracotta pot
TERRA_LIGHT = (228, 134, 86)
SOIL = (74, 52, 38)
SOIL_DARK = (52, 36, 26)
SOIL_LIGHT = (102, 74, 52)

LEAF = (98, 162, 76)
LEAF_DARK = (58, 116, 58)
ROOT = (222, 190, 142)
ROOT_BALL = (196, 160, 112)

CAN = (72, 156, 166)            # watering can
CAN_LIGHT = (136, 200, 206)
CAN_DARK = (44, 112, 124)

WOOD = (162, 102, 60)           # trowel handle
METAL = (176, 186, 196)
METAL_LIGHT = (222, 228, 234)

WING_ORANGE = (244, 164, 62)
WING_YELLOW = (250, 216, 122)


# ----------------------------------------------------------------- canvas ---
class Canvas:
    """A tiny RGB raster canvas with flat-shape drawing helpers."""

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 3)
        self.clip = None  # optional (x0, y0, x1, y1) inclusive clip box

    # -- low level -----------------------------------------------------
    def _row(self, y, xa, xb, color):
        if y < 0 or y >= self.h:
            return
        if self.clip is not None:
            cx0, cy0, cx1, cy1 = self.clip
            if y < cy0 or y > cy1:
                return
            if xa < cx0:
                xa = cx0
            if xb > cx1:
                xb = cx1
        if xa < 0:
            xa = 0
        if xb >= self.w:
            xb = self.w - 1
        if xb < xa:
            return
        start = (y * self.w + xa) * 3
        self.buf[start:start + (xb - xa + 1) * 3] = bytes(color) * (xb - xa + 1)

    # -- flat fills ----------------------------------------------------
    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self._row(y, int(x0), int(x1), color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        r = min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
        for y in range(int(y0), int(y1) + 1):
            dy = max(0.0, y0 + r - y, y - (y1 - r))
            if dy > r:
                continue
            dx = math.sqrt(max(0.0, r * r - dy * dy))
            self._row(y, int(math.ceil(x0 + r - dx)), int(math.floor(x1 - r + dx)), color)

    def ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        ya = max(0, int(math.floor(cy - ry)))
        yb = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(ya, yb + 1):
            dy = (y + 0.5 - cy) / ry
            if dy <= -1.0 or dy >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self._row(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        ya = max(0, int(math.floor(min(ys))))
        yb = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(ya, yb + 1):
            sy = y + 0.5
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= sy < y2) or (y2 <= sy < y1):
                    xs.append(x1 + (sy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self._row(y, int(math.ceil(xs[k] - 0.5)), int(math.floor(xs[k + 1] - 0.5)), color)

    def polyline(self, pts, width, color, closed=False):
        """Thick stroke with round caps and joins (distance to segments)."""
        half = width / 2.0
        half2 = half * half
        buf = self.buf
        r, g, b = color
        segs = list(zip(pts, pts[1:]))
        if closed:
            segs.append((pts[-1], pts[0]))
        for (x1, y1), (x2, y2) in segs:
            dx = x2 - x1
            dy = y2 - y1
            l2 = dx * dx + dy * dy
            xa = max(0, int(math.floor(min(x1, x2) - half)))
            xb = min(self.w - 1, int(math.ceil(max(x1, x2) + half)))
            ya = max(0, int(math.floor(min(y1, y2) - half)))
            yb = min(self.h - 1, int(math.ceil(max(y1, y2) + half)))
            clip = self.clip
            for y in range(ya, yb + 1):
                if clip is not None and (y < clip[1] or y > clip[3]):
                    continue
                x_from, x_to = xa, xb
                if clip is not None:
                    x_from = max(x_from, clip[0])
                    x_to = min(x_to, clip[2])
                py = y + 0.5 - y1
                base = y * self.w * 3
                for x in range(x_from, x_to + 1):
                    px = x + 0.5 - x1
                    if l2 > 0:
                        t = (px * dx + py * dy) / l2
                        if t < 0.0:
                            t = 0.0
                        elif t > 1.0:
                            t = 1.0
                        ex = px - t * dx
                        ey = py - t * dy
                    else:
                        ex = px
                        ey = py
                    if ex * ex + ey * ey <= half2:
                        i = base + x * 3
                        buf[i] = r
                        buf[i + 1] = g
                        buf[i + 2] = b

    def rotated_ellipse(self, cx, cy, rx, ry, angle_deg, color):
        a = math.radians(angle_deg)
        ca = math.cos(a)
        sa = math.sin(a)
        reach = max(rx, ry)
        xa = max(0, int(math.floor(cx - reach)))
        xb = min(self.w - 1, int(math.ceil(cx + reach)))
        ya = max(0, int(math.floor(cy - reach)))
        yb = min(self.h - 1, int(math.ceil(cy + reach)))
        buf = self.buf
        r, g, b = color
        clip = self.clip
        for y in range(ya, yb + 1):
            if clip is not None and (y < clip[1] or y > clip[3]):
                continue
            x_from, x_to = xa, xb
            if clip is not None:
                x_from = max(x_from, clip[0])
                x_to = min(x_to, clip[2])
            dy = y + 0.5 - cy
            base = y * self.w * 3
            for x in range(x_from, x_to + 1):
                dx = x + 0.5 - cx
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                if (u * u) / (rx * rx) + (v * v) / (ry * ry) <= 1.0:
                    i = base + x * 3
                    buf[i] = r
                    buf[i + 1] = g
                    buf[i + 2] = b

    # -- outlined shapes (bold ink around flat colour) ------------------
    def ink_ellipse(self, cx, cy, rx, ry, fill, ow=9):
        self.ellipse(cx, cy, rx + ow, ry + ow, OUTLINE)
        self.ellipse(cx, cy, rx, ry, fill)

    def ink_circle(self, cx, cy, r, fill, ow=8):
        self.circle(cx, cy, r + ow, OUTLINE)
        self.circle(cx, cy, r, fill)

    def ink_polygon(self, pts, fill, ow=9):
        self.polyline(pts, 2.0 * ow, OUTLINE, closed=True)
        self.polygon(pts, fill)

    def ink_polyline(self, pts, width, fill, ow=8, closed=False):
        self.polyline(pts, width + 2.0 * ow, OUTLINE, closed=closed)
        self.polyline(pts, width, fill, closed=closed)

    def ink_rounded_rect(self, x0, y0, x1, y1, r, fill, ow=9):
        self.rounded_rect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, OUTLINE)
        self.rounded_rect(x0, y0, x1, y1, r, fill)

    def ink_leaf(self, cx, cy, rx, ry, angle_deg, fill, ow=8):
        self.rotated_ellipse(cx, cy, rx + ow, ry + ow, angle_deg, OUTLINE)
        self.rotated_ellipse(cx, cy, rx, ry, angle_deg, fill)

    # -- PNG output ----------------------------------------------------
    def to_png(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # filter type 0 (None)
            raw += self.buf[y * stride:(y + 1) * stride]
        compressed = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            crc = zlib.crc32(tag + data) & 0xFFFFFFFF
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", compressed)
                + chunk(b"IEND", b""))


# ------------------------------------------------------------- background ---
def draw_background(c):
    # Warm cream wall.
    c.rect(0, 0, W - 1, 641, WALL)
    # Soft sunlight sweep across the wall (subtle, flat).
    c.polygon([(600, 0), (1024, 0), (1024, 300), (720, 260)], (249, 236, 206))

    # Window frame with sky, sun, clouds and a green hill.
    c.ink_rounded_rect(58, 50, 588, 560, 26, WINDOW_FRAME, ow=9)
    c.clip = (88, 80, 558, 530)  # everything inside the window panes
    c.rect(88, 80, 558, 530, SKY)
    # lighter sky band near the horizon
    c.rect(88, 400, 558, 530, SKY_LIGHT)
    # sun
    c.circle(494, 148, 60, (250, 222, 130))
    c.circle(494, 148, 42, SUN)
    # clouds at upper left of the window
    c.circle(150, 138, 34, WHITE)
    c.circle(194, 154, 40, WHITE)
    c.circle(120, 162, 28, WHITE)
    c.rounded_rect(116, 150, 236, 190, 18, WHITE)
    # green hill rising in the lower-left pane
    c.ellipse(110, 570, 208, 118, HILL)
    c.clip = None
    # window muntins (cross bars)
    c.rect(308, 80, 336, 530, WINDOW_FRAME)
    c.rect(88, 296, 558, 324, WINDOW_FRAME)
    c.rect(308, 80, 314, 530, WINDOW_FRAME_DARK)
    c.rect(88, 296, 558, 302, WINDOW_FRAME_DARK)
    # inner shadow lip of the frame
    c.rect(88, 80, 558, 89, WINDOW_FRAME_DARK)
    # outer window sill
    c.ink_rounded_rect(34, 552, 612, 580, 10, (198, 132, 78), ow=8)

    # Wooden table top and front edge.
    c.rect(0, 640, W - 1, H - 1, TABLE)
    c.rect(0, 642, W - 1, 664, TABLE_LIGHT)
    c.rect(0, 640, W - 1, 650, OUTLINE)
    # subtle wood grain lines on the table top
    for gx0, gx1, gy in ((24, 190, 706), (850, 1000, 712), (30, 150, 900), (880, 1004, 892)):
        c.polyline([(gx0, gy), (gx1, gy)], 6, (190, 122, 70))
    # table front edge: bold ink line then darker front face
    c.rect(0, 956, W - 1, 966, OUTLINE)
    c.rect(0, 966, W - 1, H - 1, TABLE_FRONT)
    c.rect(0, 966, W - 1, 974, TABLE_BAND)
    # front plank seams
    for px in (250, 600, 860):
        c.rect(px, 978, px + 6, H - 1, (104, 60, 34))


def draw_shadows(c):
    c.ellipse(336, 940, 244, 22, SHADOW)     # under the cat
    c.ellipse(80, 936, 66, 12, SHADOW)      # under the watering can
    c.ellipse(756, 948, 232, 20, SHADOW)     # under pot, soil and plant


# ---------------------------------------------------------- watering can ---
def draw_watering_can(c):
    # Spout (left, pointing up-left) and its rose head.
    c.ink_polyline([(44, 902), (20, 844)], 11, CAN, ow=8)
    c.ink_leaf(22, 832, 12, 9, -18, CAN_LIGHT, ow=6)
    # Handle loop on the right.
    c.ink_polyline([(128, 830), (150, 842), (155, 874), (148, 902), (128, 914)], 8, CAN, ow=9)
    # Can body, upright and untouched.
    c.ink_rounded_rect(28, 808, 132, 934, 14, CAN, ow=9)
    # Top lip / inside rim.
    c.ink_ellipse(80, 810, 52, 14, CAN_LIGHT, ow=8)
    c.ellipse(80, 812, 35, 8, CAN_DARK)
    # Highlight stripe and a little cream flower emblem.
    c.rounded_rect(44, 836, 56, 906, 6, CAN_LIGHT)
    c.ink_circle(92, 880, 18, (250, 242, 220), ow=5)
    c.circle(92, 880, 8, CAN)
    c.polyline([(114, 848), (121, 858)], 5, CAN_DARK)
    c.polyline([(118, 896), (122, 908)], 5, CAN_DARK)


# -------------------------------------------------- overturned pot + mess ---
def draw_leaf(c, cx, cy, rx, ry, angle_deg, fill=LEAF, ow=8, vein=True):
    c.ink_leaf(cx, cy, rx, ry, angle_deg, fill, ow=ow)
    if vein:
        a = math.radians(angle_deg)
        dx, dy = math.cos(a), math.sin(a)
        k = rx * 0.68
        c.polyline([(cx - dx * k, cy - dy * k), (cx + dx * k, cy + dy * k)], 4, LEAF_DARK)


def draw_pot_and_mess(c):
    # --- tipped terracotta pot, lying on its side, mouth to the left ------
    c.ink_polygon([(742, 678), (934, 706), (934, 902), (742, 926)], TERRA, ow=9)
    # lighter upper-side sheen on the body
    c.polyline([(772, 710), (916, 730)], 12, TERRA_LIGHT)
    # crack running across the body
    c.polyline([(880, 716), (862, 756), (882, 792), (860, 824), (874, 858), (864, 894)],
               8, OUTLINE)
    c.polyline([(884, 742), (902, 754)], 6, OUTLINE)
    # thick rim at the mouth
    c.ink_rounded_rect(686, 662, 746, 938, 16, TERRA_LIGHT, ow=9)
    # dark mouth opening
    c.ink_ellipse(713, 800, 20, 112, SOIL_DARK, ow=8)
    # highlight on the rim
    c.rounded_rect(700, 684, 712, 742, 5, (242, 172, 132))

    # --- spilled soil heap with bold ink edge ----------------------------
    heap = [(508, 958), (540, 932), (588, 908), (636, 892), (684, 880), (730, 886),
            (764, 904), (798, 930), (826, 958), (760, 966), (600, 966)]
    c.ink_polygon(heap, SOIL, ow=9)
    # simple furrow marks in the soil (subtle)
    c.polyline([(596, 944), (640, 934), (682, 932)], 7, SOIL_LIGHT)
    c.polyline([(740, 946), (780, 930), (800, 934)], 7, SOIL_LIGHT)
    c.polyline([(534, 946), (560, 936)], 6, SOIL_LIGHT)
    # scattered clumps and crumbs
    for cx, cy, r, col in ((548, 942, 13, SOIL), (600, 944, 9, SOIL_LIGHT),
                           (650, 942, 7, SOIL), (786, 944, 12, SOIL),
                           (838, 940, 9, SOIL_LIGHT), (518, 956, 7, SOIL),
                           (472, 950, 6, SOIL), (884, 946, 7, SOIL),
                           (908, 950, 5, SOIL_LIGHT), (420, 952, 5, SOIL)):
        c.ink_circle(cx, cy, r, col, ow=5)

    # --- plant tossed out upside-down, roots up --------------------------
    # wiggly roots rising from the root ball
    roots = (
        [(668, 850), (636, 828), (626, 796), (644, 770), (668, 758)],
        [(684, 840), (670, 806), (688, 778), (682, 750), (662, 736)],
        [(706, 838), (716, 806), (740, 788), (744, 760), (762, 742)],
        [(724, 854), (744, 830), (770, 822), (780, 796), (800, 780)],
        [(658, 866), (624, 854), (604, 828), (596, 800), (576, 786)],
    )
    for r in roots:
        c.ink_polyline(r, 6, ROOT, ow=5)
    # root ball
    c.ink_ellipse(694, 868, 38, 32, ROOT_BALL, ow=8)
    c.polyline([(672, 858), (690, 872), (712, 860)], 5, (160, 124, 82))
    c.polyline([(684, 884), (704, 878)], 5, (160, 124, 82))
    # stem running down-left from the root ball to the leaves on the table
    c.ink_polyline([(676, 892), (642, 900), (608, 908)], 11, LEAF_DARK, ow=6)
    # splayed leaves lying on the table
    draw_leaf(c, 604, 908, 58, 27, 22)
    draw_leaf(c, 638, 926, 52, 24, -12)
    draw_leaf(c, 580, 874, 46, 22, -38)
    draw_leaf(c, 664, 920, 46, 22, 34)
    draw_leaf(c, 564, 926, 36, 18, 8)


def draw_trowel(c):
    # Handle (left) and pointed steel blade (right), lying on the table.
    c.ink_polygon([(404, 960), (452, 962), (482, 986), (452, 1006), (404, 992)],
                  METAL, ow=8)
    c.polyline([(418, 973), (458, 986)], 5, METAL_LIGHT)
    c.ink_polyline([(322, 984), (400, 972)], 15, WOOD, ow=7)
    c.polyline([(336, 980), (390, 972)], 4, (196, 136, 88))


# -------------------------------------------------------------------- cat ---
def draw_eye(c, cx, cy, rx=36, ry=26):
    """Half-lidded smug eye: heavy top lid, iris shifted away to the right."""
    pts = []
    for i in range(0, 21):
        a = math.pi * i / 20.0
        pts.append((cx + rx * math.cos(a), cy + 6 + ry * 0.92 * math.sin(a)))
    pts += [(cx + rx * 0.55, cy - 6), (cx, cy - 10), (cx - rx * 0.55, cy - 6)]
    c.ink_polygon(pts, EYE_WHITE, ow=7)
    # iris + pupil glancing away up-right
    c.circle(cx + 13, cy + 7, 14, OUTLINE)
    c.circle(cx + 13, cy + 7, 10.5, EYE_IRIS)
    c.circle(cx + 17, cy + 6, 6.5, OUTLINE)
    c.circle(cx + 10, cy + 1, 3.5, WHITE)
    # lazy heavy upper lid
    c.polyline([(cx - rx, cy + 6), (cx - rx * 0.55, cy - 6), (cx, cy - 10),
                (cx + rx * 0.55, cy - 6), (cx + rx, cy + 6)], 9, OUTLINE)


def draw_cat(c):
    # ---------------- tail curled around the trowel ----------------------
    tail = [(196, 866), (158, 902), (138, 948), (160, 988), (214, 1002),
            (280, 1004), (342, 998), (384, 990), (402, 974), (394, 958)]
    c.ink_polyline(tail, 26, CAT, ow=7)
    # tabby bands across the tail
    bands = (((158, 902), (-9.5, 7.5)), ((138, 950), (12.0, -1.2)),
             ((160, 988), (-7.0, 10.0)), ((214, 1002), (0.8, 12.0)),
             ((280, 1004), (0.8, 12.0)), ((342, 998), (2.3, 11.8)),
             ((384, 990), (4.5, 11.0)))
    for (bx, by), (nx, ny) in bands:
        c.polyline([(bx - nx, by - ny), (bx + nx, by + ny)], 11, CAT_DARK)
    # light tail tip
    c.circle(394, 958, 12, CAT_LIGHT)

    # ---------------- torso: sitting tall, chest puffed ------------------
    c.ink_ellipse(350, 700, 168, 230, CAT, ow=10)
    # puffed cream chest patch
    c.ellipse(350, 674, 90, 116, CAT_CREAM)
    # chest fluff tick marks
    c.polyline([(322, 566), (336, 584), (350, 568), (364, 584), (378, 566)], 6, OUTLINE)
    # tabby stripes on both flanks
    stripes = (
        [(208, 688), (248, 698), (278, 686)],
        [(202, 744), (246, 750), (276, 736)],
        [(208, 800), (248, 804), (274, 790)],
        [(492, 688), (452, 698), (422, 686)],
        [(498, 744), (454, 750), (424, 736)],
        [(492, 800), (452, 804), (426, 790)],
    )
    for s in stripes:
        c.polyline(s, 17, CAT_DARK)

    # ---------------- haunches and feet ----------------------------------
    c.ink_ellipse(270, 862, 100, 82, CAT, ow=9)
    c.ink_ellipse(450, 862, 100, 82, CAT, ow=9)
    c.polyline([(236, 846), (262, 858), (290, 848)], 14, CAT_DARK)
    c.polyline([(430, 848), (458, 858), (484, 846)], 14, CAT_DARK)
    for fx in (262, 458):
        c.ink_ellipse(fx, 920, 68, 30, CAT, ow=9)
        for tx in (-22, 0, 22):
            c.polyline([(fx + tx, 916), (fx + tx, 936)], 5, OUTLINE)

    # ---------------- left front leg, planted straight down --------------
    c.ink_polyline([(256, 676), (258, 898)], 46, CAT, ow=9)
    c.polyline([(230, 760), (284, 752)], 14, CAT_DARK)
    c.polyline([(230, 814), (284, 808)], 14, CAT_DARK)
    c.ink_ellipse(258, 920, 44, 28, CAT_LIGHT, ow=9)
    for tx in (-15, 0, 15):
        c.polyline([(258 + tx, 916), (258 + tx, 934)], 5, OUTLINE)

    # ---------------- right paw raised mid-lick ---------------------------
    c.ink_polyline([(432, 672), (492, 628), (514, 562)], 44, CAT, ow=9)
    c.polyline([(444, 656), (488, 634)], 13, CAT_DARK)
    c.ink_ellipse(514, 522, 40, 44, CAT_LIGHT, ow=9)
    # pink paw pads facing us
    c.ink_ellipse(514, 532, 17, 19, PINK, ow=5)
    for px, py in ((491, 498), (514, 488), (538, 498)):
        c.ink_circle(px, py, 9, PINK, ow=5)

    # ---------------- ears (behind the head) -----------------------------
    c.ink_polygon([(236, 302), (262, 172), (342, 258)], CAT, ow=10)
    c.ink_polygon([(262, 284), (277, 208), (316, 256)], PINK, ow=5)
    c.ink_polygon([(364, 258), (440, 168), (476, 302)], CAT, ow=10)
    c.ink_polygon([(388, 252), (431, 204), (451, 282)], PINK, ow=5)

    # ---------------- big head ------------------------------------------
    c.ink_ellipse(350, 372, 162, 138, CAT, ow=10)
    # forehead "M" stripes and cheek stripes
    for s in ([(330, 252), (339, 294)], [(302, 266), (312, 298)],
              [(368, 260), (359, 296)], [(212, 388), (246, 394)],
              [(208, 420), (242, 420)], [(488, 384), (456, 390)],
              [(494, 418), (462, 416)]):
        c.polyline(s, 14, CAT_DARK)

    # muzzle pads and chin
    c.ellipse(338, 438, 40, 27, CAT_CREAM)
    c.ellipse(392, 440, 40, 27, CAT_CREAM)
    c.ellipse(372, 482, 26, 14, CAT_CREAM)

    # eyes: half-lidded, looking away up-right
    draw_eye(c, 296, 360, 36, 26)
    draw_eye(c, 420, 352, 36, 26)

    # pink nose and a small closed, deadpan little mouth
    c.ink_polygon([(360, 408), (398, 406), (379, 430)], PINK, ow=6)
    c.polyline([(379, 430), (379, 446)], 6, OUTLINE)
    c.polyline([(379, 446), (360, 456), (342, 448)], 6, OUTLINE)
    c.polyline([(379, 446), (400, 455), (412, 446)], 6, OUTLINE)

    # whiskers
    for wx in ([(316, 428), (248, 410)], [(314, 444), (240, 446)], [(318, 460), (252, 482)],
               [(430, 424), (486, 404)], [(434, 438), (494, 436)], [(430, 470), (482, 488)]):
        c.polyline(wx, 5, OUTLINE)

    # ---------------- the tell: a leaf stuck on the cat's head -----------
    c.ink_polyline([(376, 248), (372, 210), (378, 178)], 8, LEAF_DARK, ow=5)
    draw_leaf(c, 382, 126, 42, 18, -64, fill=LEAF, ow=7)
    draw_leaf(c, 352, 154, 34, 15, -24, fill=LEAF, ow=6)
    draw_leaf(c, 406, 156, 25, 12, 10, fill=LEAF, ow=6)
    # a couple of soil crumbs caught on the fur
    c.ink_circle(330, 252, 6, SOIL, ow=4)
    c.ink_circle(352, 262, 5, SOIL, ow=4)


# -------------------------------------------------------------- butterfly ---
def draw_butterfly(c):
    # fleeing up-right, away from the scene
    c.ink_leaf(860, 194, 30, 19, -38, WING_ORANGE, ow=7)
    c.ink_leaf(898, 190, 30, 19, 38, WING_ORANGE, ow=7)
    c.ink_leaf(866, 222, 19, 12, -18, WING_YELLOW, ow=5)
    c.ink_leaf(893, 220, 19, 12, 18, WING_YELLOW, ow=5)
    c.polyline([(880, 170), (880, 190)], 5, OUTLINE)
    c.circle(880, 166, 5, OUTLINE)
    c.polyline([(880, 196), (880, 240)], 10, OUTLINE)
    c.polyline([(878, 186), (864, 164)], 4, OUTLINE)
    c.polyline([(882, 186), (896, 164)], 4, OUTLINE)
    # motion dashes trailing back toward the mess
    for d in ([(838, 250), (814, 270)], [(848, 222), (824, 230)],
              [(824, 282), (804, 306)], [(812, 210), (790, 224)]):
        c.polyline(d, 7, OUTLINE)


# ------------------------------------------------------------------ render ---
def render():
    """Compose the whole picture and return PNG bytes."""
    c = Canvas(W, H)
    draw_background(c)
    draw_shadows(c)
    draw_watering_can(c)
    draw_pot_and_mess(c)
    draw_trowel(c)
    draw_cat(c)
    draw_butterfly(c)
    return c.to_png()


def output_path():
    if len(sys.argv) > 1:
        return sys.argv[1]
    env = os.environ.get("ENTRY_OUTPUT")
    if env:
        return env
    return "/output/entry.png"


def write_png(path, data):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


def main():
    path = output_path()
    write_png(path, render())
    print("wrote %s" % path)


if __name__ == "__main__":
    main()
