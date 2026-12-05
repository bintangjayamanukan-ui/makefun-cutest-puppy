#!/usr/bin/env python3
"""Draw the Cutest Puppy — procedural puppy portrait, pure stdlib.

Draws one cute cartoon puppy (big head, floppy ears, huge eyes, tiny
tongue, red bandana) sitting on a rug, and writes a 1024x1024 PNG to
/output/entry.png. No network, no third-party libraries: the PNG is
encoded by hand with zlib + struct.
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2  # supersampling factor for smooth edges

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def _blend(i, r, g, b, a):
    if a <= 0:
        return
    if a >= 1.0:
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b
    else:
        buf[i] = int(buf[i] + (r - buf[i]) * a)
        buf[i + 1] = int(buf[i + 1] + (g - buf[i + 1]) * a)
        buf[i + 2] = int(buf[i + 2] + (b - buf[i + 2]) * a)


def paint(x0, y0, x1, y1, fn, color):
    """Paint pixels whose subpixel coverage fn(px, py) returns (0..1)."""
    r, g, b = color
    x0 = max(0, int(math.floor(x0)))
    y0 = max(0, int(math.floor(y0)))
    x1 = min(W, int(math.ceil(x1)))
    y1 = min(H, int(math.ceil(y1)))
    step = 1.0 / SS
    for y in range(y0, y1):
        base = y * W * 3
        for x in range(x0, x1):
            cov = 0.0
            for sy in range(SS):
                py = y + (sy + 0.5) * step
                for sx in range(SS):
                    cov += fn(x + (sx + 0.5) * step, py)
            if cov:
                _blend(base + x * 3, r, g, b, cov / (SS * SS))


def _in_disc(px, py, cx, cy, r):
    return 1.0 if (px - cx) ** 2 + (py - cy) ** 2 <= r * r else 0.0


def _in_ellipse(px, py, cx, cy, rx, ry, rot=0.0):
    dx, dy = px - cx, py - cy
    c, s = math.cos(rot), math.sin(rot)
    lx = dx * c + dy * s
    ly = -dx * s + dy * c
    return 1.0 if (lx / rx) ** 2 + (ly / ry) ** 2 <= 1.0 else 0.0


def _in_poly(px, py, pts):
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > py) != (yj > py)) and (
            px < (xj - xi) * (py - yi) / (yj - yi) + xi
        ):
            inside = not inside
        j = i
    return 1.0 if inside else 0.0


def _in_rrect(px, py, x, y, w, h, r):
    qx = abs(px - (x + w / 2)) - (w / 2 - r)
    qy = abs(py - (y + h / 2)) - (h / 2 - r)
    ax, ay = max(qx, 0.0), max(qy, 0.0)
    d = math.hypot(ax, ay) + min(max(qx, qy), 0.0) - r
    return 1.0 if d <= 0 else 0.0


def disc(cx, cy, r, color, alpha=1.0):
    paint(cx - r, cy - r, cx + r, cy + r,
          lambda px, py: _in_disc(px, py, cx, cy, r) * alpha, color)


def ellipse(cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
    span = max(rx, ry)
    paint(cx - span, cy - span, cx + span, cy + span,
          lambda px, py: _in_ellipse(px, py, cx, cy, rx, ry, rot) * alpha,
          color)


def poly(pts, color, alpha=1.0):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    paint(min(xs), min(ys), max(xs), max(ys),
          lambda px, py: _in_poly(px, py, pts) * alpha, color)


def rrect(x, y, w, h, r, color, alpha=1.0):
    paint(x, y, x + w, y + h,
          lambda px, py: _in_rrect(px, py, x, y, w, h, r) * alpha, color)


def soft_disc(cx, cy, r, color, max_alpha):
    """A disc whose alpha fades smoothly to zero at its rim."""
    def fn(px, py):
        d = math.hypot(px - cx, py - cy)
        if d >= r:
            return 0.0
        t = 1.0 - d / r
        return max_alpha * t * t

    paint(cx - r, cy - r, cx + r, cy + r, fn, color)


def stroke(points, r, color):
    """A thick polyline drawn as overlapping discs."""
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / (r * 0.6)) + 1)
        for s in range(steps + 1):
            t = s / steps
            disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)


def bezier(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def heart(cx, cy, s, color, alpha=1.0):
    disc(cx - s * 0.32, cy - s * 0.18, s * 0.36, color, alpha)
    disc(cx + s * 0.32, cy - s * 0.18, s * 0.36, color, alpha)
    poly([(cx - s * 0.62, cy - s * 0.05), (cx + s * 0.62, cy - s * 0.05),
          (cx, cy + s * 0.75)], color, alpha)


def paw(cx, cy, s, color, alpha=1.0):
    """A tiny paw print: one pad plus three toes."""
    ellipse(cx, cy + s * 0.28, s * 0.42, s * 0.32, color, alpha=alpha)
    for dx, dy in ((-0.42, -0.28), (0.0, -0.42), (0.42, -0.28)):
        disc(cx + dx * s, cy + dy * s, s * 0.17, color, alpha)


# ---------------------------------------------------------------- palette
CREAM = (255, 240, 214)
FUR = (226, 168, 98)        # golden tan
FUR_DARK = (198, 138, 74)
EAR = (124, 80, 46)         # floppy-ear brown
EAR_IN = (160, 110, 66)
BROWN = (94, 60, 34)
DARK = (46, 30, 22)         # eyes / nose
PINK = (244, 150, 160)      # blush
TONGUE = (240, 128, 146)
RED = (214, 74, 74)
RED_DARK = (178, 52, 52)
WHITE = (255, 255, 255)


def draw():
    # --- background: warm vertical gradient, peach top to cream bottom
    top = (255, 226, 192)
    bot = (255, 246, 228)
    for y in range(H):
        t = y / (H - 1)
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        buf[y * W * 3:(y + 1) * W * 3] = bytes((r, g, b)) * W

    # soft sun glow, upper left
    soft_disc(240, 190, 330, (255, 214, 150), 0.55)
    soft_disc(240, 190, 200, (255, 226, 170), 0.45)

    # drifting clouds
    for cx, cy, s in ((830, 130, 90), (150, 330, 70), (880, 300, 60)):
        disc(cx, cy, s * 0.55, WHITE, 0.75)
        disc(cx - s * 0.5, cy + s * 0.12, s * 0.38, WHITE, 0.75)
        disc(cx + s * 0.5, cy + s * 0.12, s * 0.38, WHITE, 0.75)

    # floating hearts and paw prints, faint
    heart(905, 470, 34, PINK, 0.5)
    heart(120, 560, 26, PINK, 0.45)
    paw(905, 640, 34, (232, 170, 150), 0.5)
    paw(115, 760, 30, (232, 170, 150), 0.45)

    # --- rug
    ellipse(512, 880, 340, 92, (228, 168, 148))
    ellipse(512, 880, 300, 74, (238, 192, 172))
    ellipse(512, 880, 258, 58, (244, 210, 190))

    # soft shadow under the puppy
    ellipse(512, 905, 210, 34, (120, 80, 50), alpha=0.18)

    # --- tail, wagging up behind the body (right side)
    tail_pts = [(668, 830), (716, 800), (748, 748), (752, 692)]
    for i, (tx, ty) in enumerate(tail_pts):
        disc(tx, ty, 34 - i * 3, FUR)
    disc(752, 686, 30, CREAM)  # cream tip

    # --- body, sitting
    ellipse(512, 792, 188, 168, FUR)
    ellipse(512, 818, 118, 112, CREAM)  # belly patch

    # hind paws at the sides
    ellipse(352, 892, 58, 34, FUR)
    ellipse(672, 892, 58, 34, FUR)
    ellipse(352, 896, 44, 24, CREAM)
    ellipse(672, 896, 44, 24, CREAM)

    # front legs and paws
    ellipse(446, 872, 56, 74, FUR)
    ellipse(578, 872, 56, 74, FUR)
    ellipse(446, 922, 52, 30, CREAM)
    ellipse(578, 922, 52, 30, CREAM)
    # toe lines on the front paws
    for cx in (446, 578):
        stroke([(cx - 16, 906), (cx - 16, 930)], 3, FUR_DARK)
        stroke([(cx + 16, 906), (cx + 16, 930)], 3, FUR_DARK)

    # --- bandana
    poly([(452, 668), (572, 668), (512, 762)], RED)
    disc(512, 664, 24, RED_DARK)  # knot
    for dx, dy in ((-32, 22), (30, 26), (0, 52), (-52, 8), (52, 8)):
        disc(512 + dx, 668 + dy, 7, WHITE, 0.9)

    # --- head
    disc(512, 468, 206, FUR)
    # forehead tuft
    disc(492, 276, 26, FUR_DARK)
    disc(518, 268, 28, FUR_DARK)
    disc(542, 280, 22, FUR_DARK)
    disc(512, 282, 20, CREAM)

    # --- floppy ears, hanging beside the face
    ellipse(322, 512, 64, 152, EAR, rot=0.42)
    ellipse(702, 512, 64, 152, EAR, rot=-0.42)
    ellipse(330, 520, 34, 108, EAR_IN, rot=0.42)
    ellipse(694, 520, 34, 108, EAR_IN, rot=-0.42)

    # --- muzzle
    ellipse(512, 578, 126, 80, CREAM)
    disc(512, 606, 46, CREAM)

    # --- eyes: big, round, glossy
    for cx in (432, 592):
        disc(cx, 446, 46, DARK)
        disc(cx - 15, 428, 16, WHITE)
        disc(cx + 16, 462, 7, WHITE)
    # eyebrows
    stroke([(398, 384), (432, 372), (466, 384)], 6, FUR_DARK)
    stroke([(558, 384), (592, 372), (626, 384)], 6, FUR_DARK)
    # tiny lashes at the outer corners of the eyes
    stroke([(392, 420), (378, 408)], 4, DARK)
    stroke([(396, 442), (380, 438)], 4, DARK)
    stroke([(632, 420), (646, 408)], 4, DARK)
    stroke([(628, 442), (644, 438)], 4, DARK)

    # a little bone resting on the rug, left of the puppy
    disc(296, 918, 16, CREAM)
    disc(308, 930, 16, CREAM)
    disc(392, 918, 16, CREAM)
    disc(380, 930, 16, CREAM)
    rrect(300, 914, 88, 22, 11, CREAM)

    # --- blush
    ellipse(366, 548, 40, 24, PINK, alpha=0.55)
    ellipse(658, 548, 40, 24, PINK, alpha=0.55)

    # --- nose
    ellipse(512, 542, 44, 30, DARK)
    disc(498, 532, 9, WHITE, 0.85)

    # --- mouth: smile curves from the nose down
    stroke([(512, 570), (512, 586)], 5, BROWN)
    stroke(bezier((512, 586), (486, 612), (462, 592)), 5, BROWN)
    stroke(bezier((512, 586), (538, 612), (562, 592)), 5, BROWN)

    # --- tongue, peeking out
    ellipse(512, 622, 34, 40, TONGUE)
    stroke([(512, 600), (512, 648)], 3, (214, 96, 112))


# ------------------------------------------------------------------- PNG
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path, w, h, rgb):
    raw = b"".join(b"\x00" + bytes(rgb[y * w * 3:(y + 1) * w * 3])
                   for y in range(h))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(raw, 6)) + _chunk(b"IEND", b""))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(png)
    return len(png)


def main():
    draw()
    out_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    size = write_png(out_dir / "entry.png", W, H, buf)
    print(f"Wrote {out_dir / 'entry.png'} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
