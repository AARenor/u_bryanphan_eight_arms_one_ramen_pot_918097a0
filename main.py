#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot.

Draws a 1024x1024 illustration of a focused octopus chef in a hachimaki
headband running a busy ramen kitchen: eight arms multitasking across a
steaming counter under warm paper lanterns. Pure standard library.
Writes /output/entry.png (or MAKEFUN_OUTPUT_DIR/entry.png).
"""
import zlib
import struct
import math
import os

W, H = 1024, 1024

# ---- Palette: warm izakaya night ----
WALL_DK = (52, 32, 22)
WALL_MD = (78, 50, 32)
WALL_LT = (102, 68, 44)
WOOD_DK = (72, 42, 24)
WOOD_MD = (108, 64, 36)
WOOD_LT = (142, 90, 52)
WOOD_HI = (176, 120, 70)
LANTERN_RED = (206, 56, 38)
LANTERN_RED_DK = (156, 38, 26)
LANTERN_GLOW = (255, 190, 84)
LANTERN_CORE = (255, 238, 176)
LANTERN_RIB = (128, 30, 20)
OCTO = (212, 82, 60)
OCTO_LT = (236, 124, 96)
OCTO_HI = (248, 164, 136)
OCTO_DK = (168, 56, 40)
OCTO_DK2 = (130, 40, 30)
SUCKER = (246, 182, 158)
SUCKER_DK = (216, 144, 122)
HEADBAND = (248, 242, 230)
HEADBAND_SH = (216, 208, 192)
HB_RED = (220, 50, 38)
EYE_W = (255, 255, 255)
EYE_IRIS = (54, 26, 14)
EYE_PUPIL = (12, 6, 3)
BROW = (98, 32, 22)
BLUSH = (240, 144, 124)
MOUTH = (124, 38, 28)
BROTH = (230, 176, 88)
BROTH_LT = (246, 210, 134)
BROTH_DK = (194, 140, 64)
NOODLE = (244, 224, 160)
NOODLE_DK = (216, 192, 128)
EGG_W = (252, 248, 238)
EGG_YOLK = (255, 200, 52)
EGG_YOLK_LT = (255, 224, 114)
NORI = (30, 48, 38)
NORI_LT = (50, 74, 58)
GONION = (100, 192, 92)
GONION_DK = (66, 152, 62)
NARUTO = (248, 242, 234)
NARUTO_PINK = (240, 150, 162)
STEAM = (214, 216, 226)
STEAM_LT = (240, 240, 246)
BOWL_RED = (184, 46, 32)
BOWL_RED_DK = (140, 32, 22)
BOWL_RED_LT = (214, 76, 58)
BOWL_IN = (238, 228, 208)
BOWL_IN_DK = (206, 194, 172)
CHOPSTICK = (214, 174, 114)
CHOPSTICK_DK = (178, 138, 84)
METAL = (190, 194, 204)
METAL_LT = (224, 228, 236)
METAL_DK = (142, 146, 158)
KNIFE_H = (58, 38, 24)
SHELL = (240, 230, 210)
SHELL_DK = (208, 196, 174)
TEXT = (248, 236, 210)
TEXT_DK = (202, 182, 150)
MOTION = (255, 240, 200)
POT = (60, 64, 72)
POT_LT = (92, 98, 108)
POT_DK = (38, 40, 46)
NOREN_BG = (40, 48, 88)
NOREN_DK = (26, 32, 64)
NOREN_LT = (56, 68, 116)

COUNTER_Y = 680


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        row = bytes((r, g, b)) * w
        for y in range(h):
            self.px[y * w * 3:(y + 1) * w * 3] = row

    def set(self, x, y, color):
        x = int(x); y = int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def blend(self, x, y, color, alpha):
        x = int(x); y = int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - alpha) + color[k] * alpha)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        x0 = max(0, int(cx - rx))
        x1 = min(self.w, int(cx + rx) + 1)
        y0 = max(0, int(cy - ry))
        y1 = min(self.h, int(cy + ry) + 1)
        for y in range(y0, y1):
            dy = (y - cy) / ry
            dy2 = dy * dy
            if dy2 > 1.0:
                continue
            dx_max = rx * math.sqrt(1.0 - dy2)
            xa = max(0, int(cx - dx_max))
            xb = min(self.w, int(cx + dx_max) + 1)
            if xb > xa:
                base = (y * self.w) * 3
                self.px[base + xa * 3:base + xb * 3] = bytes(color) * (xb - xa)

    def fill_circle(self, cx, cy, r, color):
        self.fill_ellipse(cx, cy, r, r, color)

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, int(x0)); x1 = min(self.w, int(x1))
        y0 = max(0, int(y0)); y1 = min(self.h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            base = (y * self.w + x0) * 3
            self.px[base:base + len(row)] = row

    def fill_poly(self, pts, color):
        if not pts:
            return
        ys = [p[1] for p in pts]
        y_min = max(0, int(min(ys)))
        y_max = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y_min, y_max + 1):
            nodes = []
            j = n - 1
            for i in range(n):
                yi = pts[i][1]; yj = pts[j][1]
                if (yi < y <= yj) or (yj < y <= yi):
                    t = (y - yi) / (yj - yi)
                    nodes.append(int(pts[i][0] + t * (pts[j][0] - pts[i][0])))
                j = i
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                xa = max(0, nodes[k])
                xb = min(self.w, nodes[k + 1] + 1)
                if xb > xa:
                    base = (y * self.w + xa) * 3
                    self.px[base:base + (xb - xa) * 3] = bytes(color) * (xb - xa)

    def draw_line(self, x0, y0, x1, y1, color, width=1):
        x0 = int(x0); y0 = int(y0); x1 = int(x1); y1 = int(y1)
        dx = abs(x1 - x0); dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        half = width // 2
        while True:
            for ox in range(-half, half + 1):
                for oy in range(-half, half + 1):
                    self.set(x + ox, y + oy, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy; x += sx
            if e2 < dx:
                err += dx; y += sy

    def draw_thick_curve(self, pts, color, w_start, w_end):
        n = len(pts) - 1
        for seg in range(n):
            p0 = pts[seg]
            p1 = pts[seg + 1]
            steps = max(24, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 3))
            for i in range(steps + 1):
                t = i / steps
                gt = (seg + t) / n
                wd = int(w_start + (w_end - w_start) * gt)
                x = int(p0[0] + (p1[0] - p0[0]) * t)
                y = int(p0[1] + (p1[1] - p0[1]) * t)
                half = max(1, wd // 2)
                for ox in range(-half, half + 1):
                    for oy in range(-half, half + 1):
                        if ox * ox + oy * oy <= half * half + 1:
                            self.set(x + ox, y + oy, color)

    def outline_ellipse(self, cx, cy, rx, ry, color, width=3):
        steps = max(64, int((rx + ry) * 2))
        for i in range(steps):
            a = 2 * math.pi * i / steps
            x = int(cx + rx * math.cos(a))
            y = int(cy + ry * math.sin(a))
            for ox in range(-width // 2, width // 2 + 1):
                for oy in range(-width // 2, width // 2 + 1):
                    self.set(x + ox, y + oy, color)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            return c

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c0, c1, t):
    return (int(lerp(c0[0], c1[0], t)), int(lerp(c0[1], c1[1], t)), int(lerp(c0[2], c1[2], t)))


def draw_steam_wisp(c, x, y_base, height, width, phase):
    """A soft rising S-curve of steam, very subtle."""
    segs = 20
    for i in range(segs):
        t = i / segs
        y = y_base - height * t
        sway = math.sin(t * 4.0 + phase) * width * (0.2 + t * 1.1)
        x_pos = x + sway
        r = max(2, int(width * (0.3 + t * 0.6) * (1.0 - t * 0.5)))
        alpha = 0.07 * (1.0 - t * 0.7)
        for oy in range(-r, r + 1):
            for ox in range(-r, r + 1):
                if ox * ox + oy * oy <= r * r:
                    c.blend(x_pos + ox, y + oy, STEAM_LT, alpha)


def draw_lantern(c, cx, cy, rx, ry, body_color):
    """A glowing paper lantern with ribs and a warm halo."""
    for gr in range(int(rx * 2.4), int(rx * 0.9), -3):
        t = 1.0 - (gr - rx * 0.9) / (rx * 1.5)
        col = lerp_color(WALL_MD, LANTERN_GLOW, max(0.0, t * 0.30))
        c.fill_ellipse(cx, cy, gr, int(gr * ry / rx), col)
    c.fill_ellipse(cx, cy, rx, ry, body_color)
    c.fill_ellipse(cx - rx * 0.2, cy - ry * 0.15, rx * 0.55, ry * 0.6,
                   lerp_color(body_color, LANTERN_CORE, 0.5))
    for i in range(-3, 4):
        c.draw_line(cx - rx, cy + i * ry * 0.22, cx + rx, cy + i * ry * 0.22,
                    LANTERN_RIB, 2)
    c.fill_rect(cx - rx * 0.3, cy - ry - 8, cx + rx * 0.3, cy - ry + 2, WOOD_DK)
    c.fill_rect(cx - rx * 0.3, cy + ry - 2, cx + rx * 0.3, cy + ry + 8, WOOD_DK)
    c.draw_line(cx, 0, cx, cy - ry - 8, WOOD_DK, 3)


def draw_noren(c, x0, y0, x1, y1):
    """A fabric noren curtain with wave motifs and RAMEN text."""
    c.fill_rect(x0, y0, x1, y1, NOREN_BG)
    c.fill_rect(x0, y0, x1, y0 + 6, NOREN_DK)
    panels = 3
    pw = (x1 - x0) / panels
    for i in range(1, panels):
        px = int(x0 + i * pw)
        c.fill_rect(px - 2, y0, px + 2, y1, NOREN_DK)
    for i in range(panels):
        px = x0 + i * pw + pw / 2
        c.fill_circle(int(px), int(y0 + (y1 - y0) * 0.30), int(pw * 0.16), NOREN_LT)
        c.fill_circle(int(px), int(y0 + (y1 - y0) * 0.30), int(pw * 0.09), TEXT)
    draw_text(c, int(x0 + (x1 - x0) * 0.5), int(y0 + (y1 - y0) * 0.62), "RAMEN", TEXT, 2, center=True)


def draw_text(c, cx, cy, text, color, scale=2, center=False):
    """Tiny 5x7 pixel font for short labels."""
    FONT = {
        'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
        'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
        'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
        'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
        'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
        'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
        'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
        'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
        'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
        '5': ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
        '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
        ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    }
    cw = 6 * scale
    total = len(text) * cw
    start_x = cx - total // 2 if center else cx
    for ci, ch in enumerate(text):
        glyph = FONT.get(ch.upper())
        if not glyph:
            continue
        gx = start_x + ci * cw
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == '1':
                    c.fill_rect(gx + col_i * scale, cy + row_i * scale,
                                gx + (col_i + 1) * scale, cy + (row_i + 1) * scale, color)


def draw_background(c):
    """Dark wood wall, warm gradient, lanterns, noren, shelves with bottles."""
    for y in range(0, COUNTER_Y):
        t = y / float(COUNTER_Y)
        col = lerp_color(WALL_DK, WALL_MD, t)
        c.fill_rect(0, y, W, y + 1, col)
    for x in range(0, W, 128):
        c.fill_rect(x, 0, x + 3, COUNTER_Y, WALL_DK)
    c.fill_rect(0, 0, W, 16, WALL_DK)
    draw_lantern(c, 150, 120, 48, 62, LANTERN_RED)
    draw_lantern(c, 874, 120, 48, 62, LANTERN_RED)
    draw_lantern(c, 512, 80, 36, 46, (230, 124, 42))
    draw_noren(c, 352, 195, 672, 300)
    # Left shelf with bowls and bottles
    c.fill_rect(30, 330, 270, 342, WOOD_DK)
    c.fill_rect(30, 330, 270, 334, WOOD_LT)
    for i, bx in enumerate([60, 115, 170, 225]):
        c.fill_ellipse(bx, 318, 20, 9, BOWL_IN)
        c.fill_ellipse(bx, 314, 20, 7, BOWL_RED if i % 2 == 0 else BOWL_IN_DK)
    for i, bx in enumerate([65, 120, 175, 230]):
        bh = 30 + (i % 3) * 10
        col = [(70, 100, 70), (120, 80, 50), (60, 80, 110), (100, 60, 60)][i]
        c.fill_rect(bx - 8, 330 - bh, bx + 8, 330, col)
        c.fill_rect(bx - 8, 330 - bh, bx + 8, 330 - bh + 4, lerp_color(col, (255, 255, 255), 0.3))
        c.fill_rect(bx - 4, 330 - bh - 6, bx + 4, 330 - bh, col)
    # Right shelf with jars
    c.fill_rect(754, 330, 994, 342, WOOD_DK)
    c.fill_rect(754, 330, 994, 334, WOOD_LT)
    for i, bx in enumerate([790, 850, 910, 970]):
        bh = 26 + (i % 2) * 12
        col = [(140, 90, 50), (80, 110, 80), (120, 70, 70), (90, 90, 120)][i]
        c.fill_rect(bx - 12, 330 - bh, bx + 12, 330, col)
        c.fill_rect(bx - 12, 330 - bh, bx + 12, 330 - bh + 4, lerp_color(col, (255, 255, 255), 0.3))
        c.fill_rect(bx - 14, 330 - bh - 5, bx + 14, 330 - bh, WOOD_DK)


def draw_counter(c):
    """Wooden counter across the foreground."""
    c.fill_rect(0, COUNTER_Y, W, H, WOOD_MD)
    for y in range(COUNTER_Y, H):
        t = (y - COUNTER_Y) / float(H - COUNTER_Y)
        col = lerp_color(WOOD_MD, WOOD_DK, t * 0.55)
        c.fill_rect(0, y, W, y + 1, col)
    c.fill_rect(0, COUNTER_Y, W, COUNTER_Y + 12, WOOD_HI)
    c.fill_rect(0, COUNTER_Y + 12, W, COUNTER_Y + 18, WOOD_LT)
    for x in range(0, W, 170):
        c.fill_rect(x, COUNTER_Y + 18, x + 4, H, WOOD_DK)
    c.fill_rect(0, COUNTER_Y, W, COUNTER_Y + 4, (192, 132, 78))


def draw_tentacle(c, pts, w_start, w_end, sucker_side=1):
    """A thick tapering octopus arm with suction cups along one edge."""
    c.draw_thick_curve(pts, OCTO_DK2, w_start + 8, w_end + 5)
    c.draw_thick_curve(pts, OCTO_DK, w_start + 4, w_end + 2)
    c.draw_thick_curve(pts, OCTO, w_start, w_end)
    n = len(pts) - 1
    total_segs = n * 14
    for si in range(3, total_segs - 2, 2):
        gt = si / total_segs
        seg = min(n - 1, int(gt * n))
        lt = gt * n - seg
        p0 = pts[seg]; p1 = pts[seg + 1]
        bx = lerp(p0[0], p1[0], lt)
        by = lerp(p0[1], p1[1], lt)
        dx = p1[0] - p0[0]; dy = p1[1] - p0[1]
        ln = math.hypot(dx, dy) or 1
        nx = -dy / ln * sucker_side
        ny = dx / ln * sucker_side
        wd = lerp(w_start, w_end, gt) * 0.5
        sx = int(bx + nx * wd * 0.65)
        sy = int(by + ny * wd * 0.65)
        sr = max(2, int(lerp(w_start, w_end, gt) * 0.16))
        c.fill_circle(sx, sy, sr, SUCKER_DK)
        c.fill_circle(sx, sy, max(1, sr - 1), SUCKER)


def draw_octopus_head(c):
    """Mantle dome with hachimaki headband and a focused, determined face."""
    cx, cy = 512, 300
    c.fill_ellipse(cx, cy + 16, 165, 150, OCTO_DK)
    c.fill_ellipse(cx, cy, 160, 145, OCTO)
    c.fill_ellipse(cx - 26, cy - 36, 115, 95, OCTO_LT)
    c.fill_ellipse(cx - 44, cy - 54, 70, 52, OCTO_HI)
    for sx, sy, sr in [(-105, 70, 12), (-80, 105, 9), (95, 80, 11), (125, 45, 8), (-125, 25, 7)]:
        c.fill_circle(cx + sx, cy + sy, sr, OCTO_DK)
        c.fill_circle(cx + sx - 2, cy + sy - 2, sr - 3, OCTO_LT)
    # Headband
    c.fill_rect(cx - 165, cy - 82, cx + 165, cy - 38, HEADBAND_SH)
    c.fill_rect(cx - 163, cy - 85, cx + 163, cy - 41, HEADBAND)
    c.fill_rect(cx - 163, cy - 85, cx + 163, cy - 79, (255, 253, 246))
    c.fill_circle(cx, cy - 63, 19, HB_RED)
    c.fill_circle(cx, cy - 63, 12, (240, 84, 64))
    # Headband tails
    for kx, dirn in [(cx - 163, -1), (cx + 151, 1)]:
        c.fill_poly([(kx, cy - 85), (kx + 12 * dirn, cy - 85), (kx + 22 * dirn, cy - 50), (kx + 10 * dirn, cy - 38), (kx, cy - 41)], HEADBAND)
        c.fill_poly([(kx, cy - 41), (kx + 10 * dirn, cy - 38), (kx + 16 * dirn, cy - 12), (kx + 5 * dirn, cy - 4), (kx - 2 * dirn, cy - 14)], HEADBAND_SH)
    # Eyes
    eye_y = cy + 8
    for ex in [cx - 62, cx + 62]:
        c.fill_ellipse(ex, eye_y, 38, 44, EYE_W)
        c.outline_ellipse(ex, eye_y, 38, 44, OCTO_DK2, 3)
        look_x = ex + (7 if ex < cx else -7)
        c.fill_circle(look_x, eye_y + 4, 20, EYE_IRIS)
        c.fill_circle(look_x, eye_y + 4, 11, EYE_PUPIL)
        c.fill_circle(look_x - 5, eye_y - 3, 5, EYE_W)
        c.fill_circle(look_x + 4, eye_y + 9, 2, EYE_W)
    # Determined eyebrows angling down toward center
    c.draw_line(cx - 100, eye_y - 56, cx - 30, eye_y - 42, BROW, 7)
    c.draw_line(cx + 100, eye_y - 56, cx + 30, eye_y - 42, BROW, 7)
    # Blush
    c.fill_ellipse(cx - 105, eye_y + 48, 20, 11, BLUSH)
    c.fill_ellipse(cx + 105, eye_y + 48, 20, 11, BLUSH)
    # Mouth: small determined "o" with tongue tip (concentration)
    c.fill_ellipse(cx, eye_y + 64, 20, 13, MOUTH)
    c.fill_ellipse(cx, eye_y + 61, 15, 7, (62, 18, 14))
    c.fill_ellipse(cx, eye_y + 73, 11, 5, (230, 124, 114))


def draw_ramen_bowl(c, cx, cy, scale=1.0, steam_phase=0.0):
    """A steaming bowl of ramen with egg, nori, naruto and green onion."""
    rx = int(78 * scale)
    ry = int(32 * scale)
    depth = int(42 * scale)
    c.fill_ellipse(cx, cy + depth, rx, ry, BOWL_RED_DK)
    c.fill_poly([(cx - rx, cy), (cx + rx, cy), (cx + rx - 8, cy + depth), (cx - rx + 8, cy + depth)], BOWL_RED)
    c.fill_ellipse(cx, cy, rx, ry, BOWL_RED_LT)
    c.fill_ellipse(cx, cy, rx - 6, ry - 4, BOWL_IN)
    c.fill_ellipse(cx, cy + 2, rx - 12, ry - 8, BROTH)
    c.fill_ellipse(cx - 10, cy, rx - 26, ry - 13, BROTH_LT)
    for nx in range(-3, 4):
        nx_pos = cx + nx * int(15 * scale)
        c.draw_line(nx_pos, cy - 4, nx_pos + 6, cy + 9, NOODLE, max(2, int(3 * scale)))
        c.draw_line(nx_pos + 3, cy - 2, nx_pos + 9, cy + 11, NOODLE_DK, max(1, int(2 * scale)))
    ex = cx - int(30 * scale)
    c.fill_circle(ex, cy - 2, int(17 * scale), EGG_W)
    c.fill_circle(ex, cy - 2, int(9 * scale), EGG_YOLK)
    c.fill_circle(ex - 2, cy - 4, int(3 * scale), EGG_YOLK_LT)
    nx2 = cx + int(32 * scale)
    c.fill_rect(nx2 - int(15 * scale), cy - int(22 * scale), nx2 + int(15 * scale), cy + int(4 * scale), NORI)
    c.fill_rect(nx2 - int(15 * scale), cy - int(22 * scale), nx2 + int(15 * scale), cy - int(17 * scale), NORI_LT)
    for gx in range(-2, 3):
        c.fill_circle(cx + gx * int(9 * scale), cy - int(9 * scale), max(2, int(3 * scale)), GONION)
    nmx = cx + int(4 * scale)
    c.fill_circle(nmx, cy + int(3 * scale), int(11 * scale), NARUTO)
    c.fill_circle(nmx, cy + int(3 * scale), int(6 * scale), NARUTO_PINK)
    c.fill_circle(nmx, cy + int(3 * scale), int(2 * scale), NARUTO)
    c.fill_rect(cx - rx, cy - 2, cx - rx + 6, cy + depth - 4, BOWL_RED_DK)
    c.fill_rect(cx + rx - 6, cy - 2, cx + rx, cy + depth - 4, BOWL_RED_DK)
    c.fill_rect(cx - rx + 4, cy + 4, cx - rx + 10, cy + depth - 8, BOWL_RED_LT)
    for i in range(3):
        draw_steam_wisp(c, cx - 22 + i * 22, cy - 12, int(100 * scale), int(11 * scale), steam_phase + i * 2.1)


def draw_pot(c, cx, cy, scale=1.0, lid=False, steam_phase=0.0):
    """A large stock pot, optionally with lid ajar and steam escaping."""
    rx = int(85 * scale)
    ry = int(28 * scale)
    depth = int(75 * scale)
    c.fill_ellipse(cx, cy + depth, rx, ry, POT_DK)
    c.fill_poly([(cx - rx, cy), (cx + rx, cy), (cx + rx - 6, cy + depth), (cx - rx + 6, cy + depth)], POT)
    c.fill_rect(cx - rx, cy, cx - rx + 12, cy + depth, POT_LT)
    c.fill_ellipse(cx, cy, rx, ry, POT_LT)
    c.fill_ellipse(cx, cy, rx - 6, ry - 4, POT_DK)
    c.fill_ellipse(cx, cy + 2, rx - 12, ry - 8, BROTH_DK)
    c.fill_ellipse(cx - 8, cy, rx - 28, ry - 13, BROTH)
    c.fill_rect(cx - rx - 16, cy - 6, cx - rx + 2, cy + 6, POT_DK)
    c.fill_rect(cx + rx - 2, cy - 6, cx + rx + 16, cy + 6, POT_DK)
    if lid:
        c.fill_ellipse(cx + 12, cy - 16, rx - 4, ry - 2, METAL)
        c.fill_ellipse(cx + 12, cy - 18, rx - 10, ry - 6, METAL_LT)
        c.fill_circle(cx + 12, cy - 24, 9, METAL_DK)
        c.fill_circle(cx + 12, cy - 26, 6, METAL_LT)
        for i in range(4):
            draw_steam_wisp(c, cx - 34 + i * 24, cy - 22, 120, 13, steam_phase + i * 1.7)
    else:
        for i in range(3):
            draw_steam_wisp(c, cx - 26 + i * 26, cy - 8, 110, 12, steam_phase + i * 2.3)


def draw_chopsticks_lifting_noodles(c, hx, hy):
    """Chopsticks lifting a tangle of noodles, steam rising."""
    c.draw_line(hx - 34, hy + 24, hx + 44, hy - 56, CHOPSTICK_DK, 6)
    c.draw_line(hx - 30, hy + 28, hx + 48, hy - 52, CHOPSTICK, 5)
    c.draw_line(hx - 22, hy + 18, hx + 40, hy - 44, CHOPSTICK, 4)
    for i in range(6):
        nx = hx + 34 + i * 6
        ny = hy - 44 + i * 3
        c.draw_line(nx, ny, nx - 10 - i * 2, ny + 56 + i * 8, NOODLE, 4)
        c.draw_line(nx + 2, ny + 2, nx - 6 - i * 2, ny + 54 + i * 8, NOODLE_DK, 2)
    draw_steam_wisp(c, hx + 24, hy - 34, 70, 9, 1.0)
    draw_steam_wisp(c, hx + 46, hy - 22, 58, 8, 3.0)


def draw_ladle_pouring(c, hx, hy, target_x, target_y):
    """A ladle tipping a stream of broth into a pot below."""
    c.draw_line(hx, hy, hx + 34, hy + 44, METAL_DK, 7)
    c.draw_line(hx, hy, hx + 34, hy + 44, METAL, 5)
    c.fill_ellipse(hx + 40, hy + 54, 25, 16, METAL_DK)
    c.fill_ellipse(hx + 40, hy + 52, 23, 14, METAL)
    c.fill_ellipse(hx + 40, hy + 52, 16, 9, METAL_LT)
    c.fill_ellipse(hx + 40, hy + 53, 12, 6, BROTH_LT)
    steps = 14
    for i in range(steps):
        t = i / steps
        sx = int(lerp(hx + 44, target_x, t))
        sy = int(lerp(hy + 62, target_y, t * t))
        c.fill_circle(sx, sy, max(2, int(6 * (1 - t * 0.5))), BROTH_LT)
    c.fill_ellipse(target_x, target_y, 18, 7, BROTH_LT)
    c.fill_ellipse(target_x, target_y - 2, 12, 5, BROTH)
    for i in range(4):
        c.fill_circle(target_x - 12 + i * 8, target_y - 10 - i * 5, 3, BROTH_LT)


def draw_egg_crack(c, hx, hy, bowl_x, bowl_y):
    """An arm cracking an egg over a bowl — shell halves, yolk dropping."""
    c.fill_ellipse(hx - 16, hy, 20, 15, SHELL)
    c.fill_ellipse(hx - 16, hy - 2, 16, 11, (252, 246, 232))
    c.fill_poly([(hx - 32, hy - 4), (hx - 25, hy - 13), (hx - 20, hy - 6), (hx - 13, hy - 15), (hx - 8, hy - 6), (hx - 2, hy - 11), (hx, hy - 2)], SHELL_DK)
    c.fill_ellipse(hx + 18, hy + 4, 18, 13, SHELL)
    c.fill_poly([(hx + 4, hy), (hx + 11, hy - 9), (hx + 15, hy - 2), (hx + 22, hy - 11), (hx + 26, hy - 2), (hx + 33, hy - 7), (hx + 35, hy + 2)], SHELL_DK)
    c.fill_circle(hx + 2, hy + 34, 11, EGG_W)
    c.fill_circle(hx + 2, hy + 34, 7, EGG_YOLK)
    c.fill_circle(hx, hy + 32, 2, EGG_YOLK_LT)
    c.draw_line(hx + 2, hy + 45, hx + 2, bowl_y - 12, EGG_W, 5)
    c.fill_circle(hx + 2, bowl_y - 10, 6, EGG_YOLK)
    for i in range(3):
        c.fill_circle(hx - 22 + i * 20, hy + 56 + i * 6, 2, SHELL_DK)


def draw_knife_slicing(c, hx, hy, target_x, target_y):
    """A knife slicing naruto fish cake on a cutting board."""
    c.draw_line(hx, hy, target_x, target_y, KNIFE_H, 9)
    c.draw_line(hx, hy, target_x, target_y, (88, 60, 38), 6)
    bx = target_x
    by = target_y
    c.fill_poly([(bx, by), (bx + 56, by - 9), (bx + 60, by + 5), (bx + 4, by + 11)], METAL)
    c.fill_poly([(bx + 2, by + 1), (bx + 54, by - 7), (bx + 56, by - 1), (bx + 4, by + 7)], METAL_LT)
    c.fill_ellipse(bx + 78, by + 24, 34, 11, WOOD_LT)
    c.fill_ellipse(bx + 78, by + 22, 34, 9, WOOD_HI)
    for i in range(3):
        sx = bx + 60 + i * 18
        c.fill_circle(sx, by + 16, 10, NARUTO)
        c.fill_circle(sx, by + 16, 6, NARUTO_PINK)
        c.fill_circle(sx, by + 16, 2, NARUTO)
    c.fill_circle(bx + 60, by + 16, 10, NARUTO)
    c.fill_circle(bx + 60, by + 16, 6, NARUTO_PINK)
    c.draw_line(bx + 54, by + 2, bx + 64, by + 14, METAL_LT, 2)
    for i in range(2):
        c.draw_line(bx + 90 + i * 10, by - 12 - i * 6, bx + 102 + i * 10, by - 24 - i * 6, MOTION, 3)


def draw_stirring_spoon(c, hx, hy, pot_x, pot_y):
    """A long wooden spoon stirring a pot, with motion arcs."""
    c.draw_line(hx, hy, pot_x, pot_y, WOOD_DK, 8)
    c.draw_line(hx, hy, pot_x, pot_y, WOOD_LT, 5)
    c.fill_ellipse(pot_x, pot_y, 18, 11, WOOD_DK)
    c.fill_ellipse(pot_x, pot_y - 2, 16, 9, WOOD_LT)
    for i in range(3):
        a0 = i * 2.1
        for s in range(14):
            a = a0 + s * 0.14
            ax = int(pot_x + 34 * math.cos(a))
            ay = int(pot_y - 12 + 14 * math.sin(a))
            c.set(ax, ay, MOTION)
            c.set(ax + 1, ay, MOTION)


def draw_waving_arm(c, hx, hy):
    """An arm tip split into a cheerful wave, with motion lines."""
    for i in range(3):
        a = -0.7 + i * 0.55
        ex = int(hx + 44 * math.cos(a))
        ey = int(hy + 44 * math.sin(a))
        c.draw_line(hx, hy, ex, ey, OCTO_DK, 10)
        c.draw_line(hx, hy, ex, ey, OCTO, 7)
        c.draw_line(hx, hy, ex, ey, OCTO_LT, 3)
        c.fill_circle(ex, ey, 7, OCTO_LT)
    for i in range(3):
        c.draw_line(hx + 56 + i * 8, hy - 34 + i * 16, hx + 78 + i * 8, hy - 46 + i * 16, MOTION, 3)


def draw_octopus_arms(c):
    """Eight thick arms spreading from a wide base, each multitasking."""
    # Arm bases spread wide across the bottom of the mantle
    # Arm 1: far left, raised high — chopsticks lifting noodles
    draw_tentacle(c, [(370, 400), (245, 380), (150, 320), (110, 250)], 44, 16, sucker_side=-1)
    draw_chopsticks_lifting_noodles(c, 100, 230)
    # Arm 2: left — ladle pouring broth into pot on counter
    draw_tentacle(c, [(395, 425), (265, 470), (180, 555), (150, 640)], 42, 16, sucker_side=-1)
    draw_ladle_pouring(c, 145, 645, 110, 730)
    draw_pot(c, 100, 745, 0.62, lid=False, steam_phase=1.0)
    # Arm 3: left, lower — sliding a fresh bowl onto the counter
    draw_tentacle(c, [(425, 445), (315, 535), (250, 620), (235, 695)], 40, 15, sucker_side=-1)
    draw_ramen_bowl(c, 215, 720, 0.82, steam_phase=0.5)
    c.draw_line(165, 695, 135, 685, MOTION, 3)
    c.draw_line(175, 713, 140, 707, MOTION, 3)
    # Arm 4: left-center — cracking an egg over a bowl
    draw_tentacle(c, [(460, 455), (400, 555), (380, 640), (390, 715)], 38, 14, sucker_side=1)
    draw_egg_crack(c, 395, 725, 415, 805)
    draw_ramen_bowl(c, 420, 820, 0.68, steam_phase=3.0)
    # Arm 5: right-center — slicing naruto with a knife on a board
    draw_tentacle(c, [(564, 455), (624, 555), (644, 640), (634, 715)], 38, 14, sucker_side=-1)
    draw_knife_slicing(c, 630, 725, 685, 765)
    # Arm 6: right, lower — lifting a pot lid, steam bursting out
    draw_tentacle(c, [(599, 445), (709, 535), (774, 620), (789, 695)], 40, 15, sucker_side=1)
    draw_pot(c, 855, 720, 0.68, lid=True, steam_phase=2.0)
    c.draw_line(795, 685, 825, 675, METAL, 6)
    # Arm 7: right — stirring a pot with a long spoon
    draw_tentacle(c, [(629, 425), (759, 470), (844, 555), (869, 640)], 42, 16, sucker_side=1)
    draw_stirring_spoon(c, 875, 645, 925, 730)
    draw_pot(c, 935, 745, 0.58, lid=False, steam_phase=4.0)
    # Arm 8: far right, raised high — enthusiastic wave
    draw_tentacle(c, [(654, 400), (779, 380), (874, 320), (914, 250)], 44, 16, sucker_side=1)
    draw_waving_arm(c, 920, 230)
    # Central prep station: cutting board with ingredients between arm 4 and 5
    c.fill_ellipse(512, 780, 70, 18, WOOD_LT)
    c.fill_ellipse(512, 776, 70, 16, WOOD_HI)
    c.fill_rect(462, 770, 562, 776, WOOD_DK)
    for i, ix in enumerate([480, 510, 540]):
        c.fill_circle(ix, 766, 10, [GONION, NARUTO, EGG_W][i])
        c.fill_circle(ix, 766, 5, [GONION_DK, NARUTO_PINK, EGG_YOLK][i])
    c.fill_rect(490, 750, 534, 762, NORI)
    c.fill_rect(490, 750, 534, 754, NORI_LT)


def draw_foreground_bowls(c):
    """Three large ramen bowls front and center on the counter."""
    draw_ramen_bowl(c, 355, 920, 1.1, steam_phase=1.0)
    draw_ramen_bowl(c, 512, 955, 1.25, steam_phase=2.5)
    draw_ramen_bowl(c, 669, 920, 1.1, steam_phase=4.0)


def draw_ambient_steam(c):
    """Extra steam wisps drifting across the scene."""
    for sx, sy, h, ph in [
        (70, 670, 140, 0.0), (290, 650, 120, 1.5), (512, 630, 160, 3.0),
        (734, 650, 130, 4.5), (954, 670, 150, 6.0), (50, 460, 100, 2.0),
        (974, 460, 110, 5.0), (190, 540, 90, 3.5), (834, 540, 95, 1.0),
    ]:
        draw_steam_wisp(c, sx, sy, h, 14, ph)


def draw_motion_lines(c):
    """Speed lines emphasizing the bustle."""
    for x0, y0, x1, y1 in [
        (75, 205, 35, 185), (65, 230, 25, 220),
        (949, 205, 989, 185), (959, 230, 999, 220),
        (305, 500, 265, 480), (719, 500, 759, 480),
        (330, 660, 290, 650), (694, 660, 734, 650),
    ]:
        c.draw_line(x0, y0, x1, y1, MOTION, 3)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    c = Canvas(W, H, WALL_DK)
    draw_background(c)
    draw_counter(c)
    draw_ambient_steam(c)
    draw_octopus_arms(c)
    draw_octopus_head(c)
    draw_foreground_bowls(c)
    draw_motion_lines(c)
    size = c.save_png(path)
    print(f"Wrote {path} ({size} bytes, {size / 1024:.0f} KiB)")


main()
