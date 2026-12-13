# SPDX-License-Identifier: MIT
"""It Was Already Open - one flat-art picture, pure stdlib.

A plump grey cat sits very politely, staring straight at the viewer,
beside a big opened tuna can licked mirror-clean. The single clue:
one pink flake of tuna stuck on its nose.
"""
import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = H = 1024     # final size
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)


def put(x, y, c):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < CW and 0 <= y < CH and a > 0:
        i = (y * CW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * S), int(y1 * S)):
        base = y * CW * 3
        for x in range(int(x0 * S), int(x1 * S)):
            i = base + x * 3
            buf[i], buf[i + 1], buf[i + 2] = c


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    if rot == 0.0:  # fast scanline path
        for y in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            v = (y / S - cy) / ry
            if abs(v) > 1.0:
                continue
            half = rx * math.sqrt(1.0 - v * v)
            x0, x1 = int((cx - half) * S), int((cx + half) * S)
            base = y * CW * 3
            for x in range(x0, x1 + 1):
                if 0 <= x < CW and 0 <= y < CH:
                    i = base + x * 3
                    buf[i], buf[i + 1], buf[i + 2] = c
        return
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry) + 2
    for y in range(int((cy - R) * S), int((cy + R) * S)):
        py = y / S - cy
        for x in range(int((cx - R) * S), int((cx + R) * S)):
            px = x / S - cx
            u = (px * cr + py * sr) / rx
            v = (-px * sr + py * cr) / ry
            if u * u + v * v <= 1.0:
                put(x, y, c)


def poly(pts, c):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        py = y / S
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
            if (y0 <= py < y1) or (y1 <= py < y0):
                nodes.append(x0 + (py - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[k] * S), int(nodes[k + 1] * S) + 1):
                put(x, y, c)


def line(x0, y0, x1, y1, w, c):
    d = max(abs(x1 - x0), abs(y1 - y0))
    steps = max(2, int(d * S))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, w / 2, c)


def curve(pts, w, c):
    # Catmull-Rom through pts
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(p) - 3):
        for j in range(41):
            t = j / 40; t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p[i + 1][0]) + (-p[i][0] + p[i + 2][0]) * t
                       + (2 * p[i][0] - 5 * p[i + 1][0] + 4 * p[i + 2][0] - p[i + 3][0]) * t2
                       + (-p[i][0] + 3 * p[i + 1][0] - 3 * p[i + 2][0] + p[i + 3][0]) * t3)
            y = 0.5 * ((2 * p[i + 1][1]) + (-p[i][1] + p[i + 2][1]) * t
                       + (2 * p[i][1] - 5 * p[i + 1][1] + 4 * p[i + 2][1] - p[i + 3][1]) * t2
                       + (-p[i][1] + 3 * p[i + 1][1] - 3 * p[i + 2][1] + p[i + 3][1]) * t3)
            ellipse(x, y, w / 2, w / 2, c)


def ring(cx, cy, rx, ry, w, c, a0=0.0, a1=2 * math.pi):
    steps = 220
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], w, c)
        prev = pt


# palette
WALL = (250, 238, 214)
WALL2 = (244, 224, 188)
FLOOR = (222, 168, 116)
FLOOR2 = (205, 148, 96)
INK = (58, 52, 66)
GREY = (140, 148, 165)
GREY_D = (105, 114, 134)
GREY_L = (178, 186, 202)
CREAM = (248, 243, 233)
PINK = (244, 140, 160)
PINK_D = (225, 105, 135)
TUNA = (250, 160, 140)
BLUE = (38, 110, 180)
BLUE_D = (26, 82, 140)
SILVER = (205, 212, 220)
SILVER_D = (150, 160, 175)
WHITE = (255, 255, 255)

# ---- kitchen: warm wall, tiled band, wooden floor ----
rect(0, 0, W, 700, WALL)
rect(0, 470, W, 700, WALL2)
for gx in range(0, W + 1, 128):          # tile grout
    line(gx, 470, gx, 700, 4, (232, 208, 168))
line(0, 585, W, 585, 4, (232, 208, 168))
rect(0, 700, W, H, FLOOR)
for i, gy in enumerate(range(742, H, 64)):
    line(0, gy, W, gy, 5, FLOOR2)
for gx in range(90, W, 210):
    line(gx, 700, gx - 60, H, 5, FLOOR2)
# window with daylight, upper left
rect(78, 84, 356, 368, WHITE)
rect(94, 100, 340, 352, (186, 226, 240))
ellipse(272, 158, 40, 40, (255, 214, 92))
ellipse(160, 150, 62, 26, WHITE)
ellipse(210, 138, 48, 22, WHITE)
line(217, 100, 217, 352, 10, WHITE)
line(94, 226, 340, 226, 10, WHITE)
rect(64, 368, 370, 388, (214, 180, 138))
# hanging pan + shelf, upper right (quiet kitchen cues)
rect(660, 150, 968, 168, (190, 140, 92))
for jx, jc in ((712, (232, 120, 90)), (792, (120, 180, 150)), (872, (240, 200, 100))):
    rect(jx - 30, 92, jx + 30, 150, jc)
    rect(jx - 34, 80, jx + 34, 94, INK)
ellipse(880, 300, 74, 74, (96, 104, 118))
ellipse(880, 300, 56, 56, (128, 138, 154))
line(880, 228, 880, 182, 16, INK)

# soft rug under the scene
ellipse(512, 884, 430, 108, (196, 84, 78))
ellipse(512, 884, 392, 92, (214, 108, 98))
ellipse(512, 884, 330, 72, (226, 138, 122))

# ---- THE CAN: big, tipped toward viewer, licked mirror-clean ----
# shadow
ellipse(756, 912, 216, 34, (176, 122, 82))
# body: squat cylinder leaning, drawn as stacked bands
can_x, can_y = 752, 806
ellipse(can_x, can_y + 78, 168, 46, BLUE_D)          # bottom rim
rect(can_x - 168, can_y - 58, can_x + 168, can_y + 78, BLUE)
ellipse(can_x, can_y + 78, 168, 46, BLUE)
rect(can_x - 168, can_y - 58, can_x + 168, can_y - 34, BLUE_D)
rect(can_x - 168, can_y + 44, can_x + 168, can_y + 62, BLUE_D)
# white fish silhouette on the label (a picture, not text)
fx, fy = can_x - 6, can_y + 4
ellipse(fx, fy, 92, 34, WHITE)
poly([(fx + 78, fy), (fx + 138, fy - 40), (fx + 138, fy + 40)], WHITE)
ellipse(fx - 58, fy - 8, 9, 9, BLUE)
curve([(fx - 18, fy - 26), (fx + 2, fy), (fx - 18, fy + 26)], 7, BLUE)
# open mouth: bright empty interior, polished shine
ellipse(can_x, can_y - 58, 168, 50, SILVER_D)
ellipse(can_x, can_y - 58, 148, 40, (238, 243, 247))
ellipse(can_x - 52, can_y - 66, 62, 15, WHITE)
# peeled-back lid, bent up on its hinge, shiny underside
poly([(can_x - 168, can_y - 62), (can_x - 238, can_y - 196),
      (can_x - 118, can_y - 238), (can_x - 34, can_y - 96)], SILVER)
poly([(can_x - 160, can_y - 76), (can_x - 216, can_y - 188),
      (can_x - 124, can_y - 218), (can_x - 52, can_y - 96)], (232, 238, 244))
line(can_x - 196, can_y - 196, can_x - 140, can_y - 110, 9, WHITE)
# one last drop of oil escaping down the label
ellipse(can_x + 128, can_y + 6, 11, 17, (250, 208, 110))
ellipse(can_x + 128, can_y + 30, 7, 10, (250, 208, 110))

# ---- THE CAT: plump, upright, extremely polite ----
cx = 348
ellipse(cx, 918, 238, 36, (176, 122, 82))            # shadow
# tail curling round the front, tip resting neatly
curve([(cx + 196, 846), (cx + 262, 900), (cx + 150, 936), (cx + 20, 930)], 52, GREY_D)
curve([(cx + 196, 846), (cx + 262, 900), (cx + 150, 936), (cx + 20, 930)], 38, GREY)
for tx in (cx + 210, cx + 150, cx + 84):
    line(tx, 908, tx - 14, 940, 13, GREY_D)
# haunches + big seated body
ellipse(cx - 168, 824, 104, 118, GREY)
ellipse(cx + 168, 824, 104, 118, GREY)
ellipse(cx, 742, 212, 216, GREY)
ellipse(cx, 786, 138, 158, CREAM)                    # cream bib/belly
# tabby stripes on the back sides
for sx, sy, ln in ((-196, 640, 56), (-208, 712, 62), (196, 640, 56), (208, 712, 62)):
    curve([(cx + sx, sy), (cx + sx * 0.9, sy + ln * 0.5), (cx + sx * 0.78, sy + ln)], 15, GREY_D)
# front legs straight down together, paws side by side: good posture
for sgn in (-1, 1):
    ellipse(cx + sgn * 58, 828, 44, 104, GREY)
    ellipse(cx + sgn * 58, 920, 54, 30, CREAM)
    line(cx + sgn * 58 - 18, 908, cx + sgn * 58 - 18, 930, 6, GREY_D)
    line(cx + sgn * 58 + 18, 908, cx + sgn * 58 + 18, 930, 6, GREY_D)
# head: big round, ears up, cheeks wide
hy = 428
poly([(cx - 168, hy - 96), (cx - 196, hy - 248), (cx - 58, hy - 168)], GREY)
poly([(cx + 168, hy - 96), (cx + 196, hy - 248), (cx + 58, hy - 168)], GREY)
poly([(cx - 150, hy - 118), (cx - 168, hy - 214), (cx - 80, hy - 156)], PINK)
poly([(cx + 150, hy - 118), (cx + 168, hy - 214), (cx + 80, hy - 156)], PINK)
ellipse(cx, hy, 208, 178, GREY)
ellipse(cx - 128, hy + 62, 84, 74, GREY)             # cheeks
ellipse(cx + 128, hy + 62, 84, 74, GREY)
ellipse(cx, hy + 96, 118, 84, CREAM)                 # muzzle patch
# forehead tabby M
for dx in (-64, 0, 64):
    curve([(cx + dx, hy - 170), (cx + dx * 0.94, hy - 138), (cx + dx * 0.88, hy - 116)], 14, GREY_D)
# eyes: huge, round, looking straight at you. Innocent.
for sgn in (-1, 1):
    ex = cx + sgn * 88
    ellipse(ex, hy - 18, 47, 54, WHITE)
    ellipse(ex, hy - 14, 34, 42, (74, 160, 110))
    ellipse(ex, hy - 12, 17, 30, INK)
    ellipse(ex - 12, hy - 34, 11, 13, WHITE)
    ellipse(ex + 13, hy + 8, 6, 7, WHITE)
    curve([(ex - 44, hy - 40), (ex, hy - 64), (ex + 44, hy - 40)], 8, INK)  # lid line
# raised brows: who, me?
curve([(cx - 134, hy - 96), (cx - 88, hy - 118), (cx - 42, hy - 98)], 9, GREY_D)
curve([(cx + 42, hy - 98), (cx + 88, hy - 118), (cx + 134, hy - 96)], 9, GREY_D)
# nose + small satisfied mouth, tongue just peeking
poly([(cx - 24, hy + 52), (cx + 24, hy + 52), (cx, hy + 78)], PINK_D)
curve([(cx, hy + 78), (cx, hy + 92)], 7, INK)
curve([(cx, hy + 92), (cx - 30, hy + 112), (cx - 56, hy + 100)], 8, INK)
curve([(cx, hy + 92), (cx + 30, hy + 112), (cx + 56, hy + 100)], 8, INK)
ellipse(cx + 34, hy + 118, 24, 30, PINK, rot=0.35)   # tongue tip
line(cx + 30, hy + 100, cx + 40, hy + 132, 5, PINK_D)
# whiskers, neat and symmetrical
for sgn in (-1, 1):
    for i, dy in enumerate((-6, 20, 46)):
        curve([(cx + sgn * 84, hy + 66 + dy * 0.4),
               (cx + sgn * 176, hy + 52 + dy),
               (cx + sgn * 258, hy + 40 + dy * 1.5)], 6, (120, 126, 140))

# ---- THE CLUE: one big pink flake of tuna, stuck on the nose ----
nx, ny = cx + 46, hy + 46
poly([(nx - 48, ny + 8), (nx - 22, ny - 32), (nx + 20, ny - 40),
      (nx + 54, ny - 10), (nx + 42, ny + 28), (nx - 8, ny + 38),
      (nx - 42, ny + 30)], TUNA)
poly([(nx - 32, ny + 2), (nx - 8, ny - 22), (nx + 24, ny - 20),
      (nx + 38, ny + 8), (nx + 4, ny + 22), (nx - 28, ny + 18)], (252, 186, 166))
line(nx - 24, ny - 6, nx + 22, ny - 16, 7, (238, 128, 112))
line(nx - 14, ny + 12, nx + 28, ny + 2, 7, (238, 128, 112))
# a second tiny crumb on the whisker, echoing the first
ellipse(cx + 196, hy + 92, 15, 11, TUNA, rot=0.5)

# sparkle of innocence above the head (he would never)
for sx, sy, r in ((cx - 238, 210, 20), (cx + 246, 176, 15)):
    poly([(sx, sy - r), (sx + r * 0.28, sy - r * 0.28), (sx + r, sy),
          (sx + r * 0.28, sy + r * 0.28), (sx, sy + r),
          (sx - r * 0.28, sy + r * 0.28), (sx - r, sy),
          (sx - r * 0.28, sy - r * 0.28)], (250, 206, 96))

# ---- downsample 2x (box) and write PNG ----
raw = bytearray()
for y in range(H):
    raw.append(0)
    for x in range(W):
        r = g = b = 0
        for dy in range(S):
            base = ((y * S + dy) * CW + x * S) * 3
            for dx in range(S):
                i = base + dx * 3
                r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
        raw += bytes((r // 4, g // 4, b // 4))


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))

for path in ("/output/entry.png", "entry.png"):
    try:
        d = os.path.dirname(path)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)
    except OSError:
        pass
