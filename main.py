#!/usr/bin/env python3
"""One wordless image: a dog pretending it never touched the sofa.

The dog sits bolt upright on the rug, chin high, eyes sliding sideways,
one paw raised in protest. Behind it the sofa tells another story: a
dog-shaped dent in the middle cushion, a trail of muddy paw prints
crossing every seat and ending at the dog's own muddy paw, shed fur,
a dragged blanket, a fallen cushion, and a bone tucked between the
cushions.

Pure standard library. A scanline rasteriser draws flat shapes and a
zlib PNG writer saves the single 1024x1024 illustration.
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024

# Palette
WALL = (246, 231, 205)
WALL_SHADE = (238, 218, 184)
FLOOR = (188, 138, 94)
FLOOR_LINE = (164, 114, 74)
RUG = (84, 138, 140)
RUG_RING = (66, 116, 120)
SOFA = (198, 96, 62)
SOFA_DARK = (168, 76, 48)
SOFA_LIGHT = (216, 118, 78)
CUSHION = (224, 132, 88)
DENT = (184, 92, 58)
PILLOW = (240, 196, 96)
PILLOW2 = (96, 150, 148)
BLANKET = (245, 222, 170)
BLANKET_STRIPE = (198, 96, 62)
DOG = (176, 124, 74)
DOG_LIGHT = (226, 190, 140)
DOG_DARK = (122, 80, 44)
CREAM = (250, 238, 214)
INK = (52, 38, 30)
MUD = (104, 72, 46)
WHITE = (255, 252, 246)
PINK = (232, 140, 140)
GOLD = (244, 196, 84)


class Canvas:
    def __init__(self, width=W, height=H, bg=WALL):
        self.w, self.h = width, height
        self.px = bytearray(bytes(bg) * (width * height))

    def span(self, y, x1, x2, color):
        if y < 0 or y >= self.h:
            return
        x1 = max(0, int(round(x1)))
        x2 = min(self.w - 1, int(round(x2)))
        if x2 < x1:
            return
        start = (y * self.w + x1) * 3
        self.px[start:start + (x2 - x1 + 1) * 3] = bytes(color) * (x2 - x1 + 1)

    def rect(self, x1, y1, x2, y2, color):
        for y in range(int(y1), int(y2) + 1):
            self.span(y, x1, x2, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, color)

    def rounded_rect(self, x1, y1, x2, y2, r, color):
        for y in range(int(y1), int(y2) + 1):
            if y < y1 + r:
                dy = y1 + r - y
                inset = r - math.sqrt(max(0, r * r - dy * dy))
            elif y > y2 - r:
                dy = y - (y2 - r)
                inset = r - math.sqrt(max(0, r * r - dy * dy))
            else:
                inset = 0
            self.span(y, x1 + inset, x2 - inset, color)

    def polygon(self, points, color):
        ys = [p[1] for p in points]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color)

    def thick_line(self, p1, p2, width, color):
        dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        steps = max(2, int(dist / 3))
        r = width / 2
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(p1[0] + (p2[0] - p1[0]) * t,
                         p1[1] + (p2[1] - p1[1]) * t, r, r, color)

    def curve(self, p0, p1, p2, width, color):
        prev = p0
        for i in range(1, 41):
            t = i / 40
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            self.thick_line(prev, (x, y), width, color)
            prev = (x, y)

    def arc(self, cx, cy, rx, ry, a1, a2, width, color):
        prev = None
        for i in range(41):
            a = math.radians(a1 + (a2 - a1) * i / 40)
            pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.thick_line(prev, pt, width, color)
            prev = pt

    def paw(self, cx, cy, scale, angle_deg, color):
        """A muddy paw print: one pad plus four toes, rotated as a group."""
        a = math.radians(angle_deg)
        ca, sa = math.cos(a), math.sin(a)

        def place(dx, dy):
            return (cx + (dx * ca - dy * sa) * scale,
                    cy + (dx * sa + dy * ca) * scale)

        x, y = place(0, 8)
        self.ellipse(x, y, 15 * scale, 12 * scale, color)
        for dx, dy, r in ((-24, -6, 6.5), (-9, -17, 7.5), (9, -17, 7.5), (24, -6, 6.5)):
            x, y = place(dx, dy)
            self.ellipse(x, y, r * scale, r * 1.25 * scale, color)

    def save_png(self, path):
        raw = b"".join(
            b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
            for y in range(self.h)
        )

        def chunk(tag, data):
            body = tag + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 9))
               + chunk(b"IEND", b""))
        parent = os.path.dirname(os.path.abspath(path))
        os.makedirs(parent, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(png)
        return len(png)


def draw_room(c):
    c.rect(0, 0, W - 1, 700, WALL)
    c.rect(0, 700, W - 1, H - 1, FLOOR)
    for x in range(-200, W, 170):  # floorboards in perspective-ish stripes
        c.thick_line((x, 700), (x - 90, H), 5, FLOOR_LINE)
    c.thick_line((0, 700), (W, 700), 8, WALL_SHADE)
    # Crooked picture of a bone, knocked askew (no words anywhere).
    c.polygon([(96, 92), (268, 66), (292, 224), (120, 252)], DOG_DARK)
    c.polygon([(114, 106), (254, 84), (274, 210), (134, 234)], CREAM)
    for cx, cy in ((168, 138), (168, 168), (226, 128), (226, 158)):
        c.ellipse(cx, cy, 17, 17, PILLOW)
    c.thick_line((168, 153), (226, 143), 26, PILLOW)
    # Wall dots / wallpaper
    for x in range(60, W, 120):
        for y in (60, 300):
            if not (80 < x < 320 and y < 300):
                c.ellipse(x, y, 7, 7, WALL_SHADE)
    # Rug
    c.ellipse(512, 884, 452, 118, RUG_RING)
    c.ellipse(512, 884, 420, 102, RUG)
    c.ellipse(512, 884, 330, 74, RUG_RING)
    c.ellipse(512, 884, 300, 62, RUG)


def draw_sofa(c):
    # Legs and shadow
    c.ellipse(512, 728, 380, 30, (168, 120, 82))
    for x in (196, 796):
        c.rounded_rect(x, 682, x + 34, 748, 10, DOG_DARK)
    # Backrest
    c.rounded_rect(150, 292, 874, 586, 64, SOFA_DARK)
    c.rounded_rect(164, 304, 860, 574, 56, SOFA)
    # Back cushions
    for i, x in enumerate((196, 402, 608)):
        c.rounded_rect(x, 332, x + 188, 548, 38, SOFA_LIGHT if i != 1 else CUSHION)
        c.rounded_rect(x + 14, 346, x + 174, 534, 30, CUSHION if i != 1 else SOFA_LIGHT)
    # The dog-shaped dent pressed into the middle cushion
    c.ellipse(452, 478, 84, 62, DENT)
    c.ellipse(452, 420, 48, 44, DENT)
    c.ellipse(406, 448, 19, 42, DENT)   # floppy-ear dents
    c.ellipse(498, 448, 19, 42, DENT)
    c.ellipse(452, 446, 28, 19, DENT)   # snout dent
    c.arc(452, 478, 92, 70, 15, 165, 7, SOFA_DARK)
    # Seat cushions
    for i, x in enumerate((188, 398, 608)):
        c.rounded_rect(x, 540, x + 196, 640, 30, SOFA_DARK)
        c.rounded_rect(x + 8, 532, x + 188, 626, 28, CUSHION if i != 1 else SOFA_LIGHT)
    c.ellipse(452, 584, 90, 30, DENT)  # seat still holding the shape
    # Arms
    c.rounded_rect(118, 428, 232, 692, 52, SOFA_DARK)
    c.rounded_rect(130, 416, 224, 680, 48, SOFA)
    c.rounded_rect(792, 428, 906, 692, 52, SOFA_DARK)
    c.rounded_rect(800, 416, 894, 680, 48, SOFA)
    c.ellipse(177, 452, 46, 30, SOFA_LIGHT)
    c.ellipse(847, 452, 46, 30, SOFA_LIGHT)
    # Base
    c.rounded_rect(150, 624, 874, 706, 30, SOFA_DARK)
    c.rounded_rect(164, 632, 860, 694, 24, SOFA)
    # Askew pillows
    c.polygon([(244, 486), (340, 458), (364, 566), (268, 594)], PILLOW)
    c.polygon([(260, 498), (330, 478), (348, 554), (278, 576)], (246, 210, 122))
    c.polygon([(700, 452), (792, 492), (758, 588), (668, 546)], PILLOW2)
    # Blanket dragged halfway off the left arm onto the floor
    c.polygon([(116, 446), (232, 424), (252, 540), (238, 656), (206, 642),
               (174, 660), (142, 644), (112, 656), (108, 540)], BLANKET)
    for y in (512, 584):
        c.curve((116, y), (178, y + 24), (244, y - 8), 12, BLANKET_STRIPE)
    c.curve((176, 442), (182, 548), (174, 648), 7, (232, 204, 152))
    # Bone tucked between the right cushions, sticking up guiltily
    for cx, cy in ((322, 618), (326, 644), (388, 600), (392, 626)):
        c.ellipse(cx, cy, 16, 16, CREAM)
    c.thick_line((324, 631), (390, 613), 24, CREAM)
    # Shed fur tufts all over the seats
    for x, y in ((560, 536), (700, 548)):
        c.ellipse(x, y, 20, 9, CREAM)
        c.ellipse(x - 12, y - 6, 12, 8, CREAM)
        c.ellipse(x + 13, y - 5, 11, 7, CREAM)
    # Muddy paw prints: across the seats, down the right arm, to the rug
    prints = [
        (282, 424, 1.0, 38), (352, 540, 1.05, 86), (452, 560, 1.05, 98),
        (548, 588, 1.05, 80), (648, 554, 1.0, 96), (744, 590, 0.95, 78),
        (848, 488, 0.95, 30), (856, 628, 1.0, 168), (822, 728, 1.05, 192),
        (776, 824, 1.1, 210),
    ]
    for x, y, s, a in prints:
        c.paw(x, y, s, a, MUD)
    # Fallen cushion on the floor, far left
    c.polygon([(58, 806), (238, 776), (272, 868), (92, 902)], PILLOW)
    c.polygon([(82, 812), (226, 788), (250, 856), (104, 884)], (246, 210, 122))
    c.ellipse(168, 838, 12, 9, PILLOW)
    c.paw(120, 826, 0.85, 24, MUD)


def draw_dog(c):
    cx = 662  # sitting on the rug, squarely in front of the evidence
    # Tail wagging behind, betraying everything
    c.curve((cx + 118, 868), (cx + 236, 856), (cx + 252, 742), 40, DOG)
    c.curve((cx + 118, 868), (cx + 236, 856), (cx + 252, 742), 18, DOG_LIGHT)
    c.ellipse(cx + 252, 736, 30, 38, CREAM)
    # Haunches and body, sitting bolt upright
    c.ellipse(cx - 104, 866, 78, 58, DOG)
    c.ellipse(cx + 104, 866, 78, 58, DOG)
    c.polygon([(cx - 108, 896), (cx - 78, 640), (cx + 78, 640), (cx + 108, 896)], DOG)
    c.ellipse(cx, 660, 92, 66, DOG)
    c.ellipse(cx, 798, 66, 104, DOG_LIGHT)  # chest
    # Hind paws splayed innocently
    c.ellipse(cx - 142, 912, 56, 28, DOG_LIGHT)
    c.ellipse(cx + 142, 912, 56, 28, DOG_LIGHT)
    for dx in (-162, -140, -118, 118, 140, 162):
        c.thick_line((cx + dx, 896), (cx + dx, 922), 6, DOG_DARK)
    # Left front leg planted; its paw is caked in mud
    c.rounded_rect(cx - 66, 724, cx - 22, 904, 22, DOG)
    c.thick_line((cx - 64, 740), (cx - 64, 892), 7, DOG_DARK)
    c.ellipse(cx - 44, 908, 40, 26, DOG_LIGHT)
    c.paw(cx - 44, 902, 1.05, 180, MUD)
    # Right front paw raised: "wasn't me"
    c.curve((cx + 62, 712), (cx + 150, 680), (cx + 168, 584), 46, DOG)
    c.ellipse(cx + 172, 560, 44, 52, DOG_LIGHT)
    for dx, dy in ((-30, -34), (-10, -46), (12, -46), (32, -32)):
        c.ellipse(cx + 172 + dx, 560 + dy, 15, 20, DOG_LIGHT)
    c.ellipse(cx + 172, 568, 22, 17, PINK)  # pad facing the viewer
    for dx, dy in ((-30, -36), (-10, -48), (12, -48), (32, -34)):
        c.ellipse(cx + 172 + dx, 560 + dy, 8, 10, PINK)
    # Collar with a tag
    c.arc(cx, 622, 84, 58, 18, 162, 24, (72, 120, 168))
    c.ellipse(cx, 686, 17, 17, GOLD)
    c.ellipse(cx, 686, 8, 8, (214, 164, 56))
    # Head turned sharply away from the sofa, chin high
    hx, hy = cx - 26, 500
    c.ellipse(hx - 96, hy + 6, 42, 92, DOG_DARK)   # floppy ears
    c.ellipse(hx + 92, hy - 2, 40, 86, DOG_DARK)
    c.ellipse(hx - 96, hy + 22, 24, 66, DOG)
    c.ellipse(hx + 92, hy + 14, 22, 60, DOG)
    c.ellipse(hx, hy, 112, 100, DOG)
    c.ellipse(hx - 34, hy - 62, 58, 40, DOG_LIGHT)  # forehead blaze
    # Muzzle pointing left, away from the scene of the crime
    c.ellipse(hx - 72, hy + 44, 62, 44, DOG_LIGHT)
    c.ellipse(hx - 126, hy + 30, 26, 21, INK)      # nose
    c.ellipse(hx - 134, hy + 22, 8, 6, WHITE)
    c.arc(hx - 76, hy + 52, 34, 24, 8, 96, 7, INK)  # tight little mouth
    c.ellipse(hx - 44, hy + 84, 20, 13, PINK)       # tongue tip, nervous
    # Eyes sliding sideways, brows raised in innocence
    for ex in (hx - 52, hx + 38):
        c.ellipse(ex, hy - 22, 27, 31, WHITE)
        c.ellipse(ex - 13, hy - 28, 13, 16, INK)
        c.ellipse(ex - 17, hy - 34, 5, 6, WHITE)
        c.arc(ex, hy - 52, 30, 20, 196, 336, 9, DOG_DARK)
    c.ellipse(hx - 88, hy + 62, 24, 14, PINK)  # blush
    c.ellipse(hx + 72, hy + 58, 22, 13, PINK)
    # A tilted halo: innocence, performed
    c.arc(hx - 6, hy - 128, 66, 20, 0, 360, 11, GOLD)
    # One nervous sweat drop
    c.polygon([(hx + 152, hy - 116), (hx + 136, hy - 72), (hx + 168, hy - 72)],
              (140, 196, 226))
    c.ellipse(hx + 152, hy - 70, 17, 15, (140, 196, 226))
    c.ellipse(hx + 146, hy - 76, 6, 6, WHITE)


def main(argv):
    out = argv[1] if len(argv) > 1 else (
        "/output/entry.png" if os.path.isdir("/output") else "entry.png")
    c = Canvas()
    draw_room(c)
    draw_sofa(c)
    draw_dog(c)
    size = c.save_png(out)
    print(f"wrote {out} ({W}x{H}, {size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
