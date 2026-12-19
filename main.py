#!/usr/bin/env python3
"""Night Shift Operator - a retro-futuristic mission patch.

Pure-stdlib rasteriser: draws one 1024x1024 emblem card to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
Design: a cream-ringed circular patch on midnight navy. Inside, an
owl-eyed robot operator (the autonomous night shift) sits before a
big amber crescent, an orbit ring with a tiny satellite sweeps past,
retro horizon stripes glow below, and the lettering rides the ring
band: NIGHT SHIFT on top, OPERATOR below, N-07 on a chest tab.
Mid-century screen-print palette: navy, cyan, amber, cream, rust.
Rendered at 2x and box-downsampled for clean edges.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = 1024 * S
buf = bytearray(W * W * 3)

NAVY = (9, 24, 42)
NAVY2 = (13, 38, 62)
FIELD = (16, 52, 82)
FIELD2 = (10, 34, 58)
CREAM = (244, 233, 216)
CYAN = (0, 213, 232)
CYAN_D = (0, 140, 170)
AMBER = (255, 176, 0)
ORANGE = (244, 114, 32)
RUST = (214, 64, 40)
INK = (6, 16, 28)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < W:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(W, y1)):
        i = (y * W + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def circle(cx, cy, r, c):
    cx, cy, r = cx * S, cy * S, r * S
    y0, y1 = int(cy - r), int(cy + r) + 1
    for y in range(max(0, y0), min(W, y1)):
        dy = y + 0.5 - cy
        dx = math.sqrt(max(0.0, r * r - dy * dy))
        x0, x1 = int(cx - dx), int(cx + dx) + 1
        row = bytes(c) * max(0, x1 - x0)
        i = (y * W + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def ring(cx, cy, r_out, r_in, c):
    cx, cy = cx * S, cy * S
    ro, ri = r_out * S, r_in * S
    for y in range(max(0, int(cy - ro)), min(W, int(cy + ro) + 1)):
        dy = y + 0.5 - cy
        if abs(dy) > ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        spans = [(cx - dxo, cx + dxo)]
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            spans = [(cx - dxo, cx - dxi), (cx + dxi, cx + dxo)]
        for a, b in spans:
            x0, x1 = int(a), int(b) + 1
            row = bytes(c) * max(0, x1 - x0)
            i = (y * W + max(0, x0)) * 3
            buf[i:i + len(row)] = row


def polygon(pts, c):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(W, int(max(ys)) + 1)):
        yy = y + 0.5
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            x0, x1 = int(xs[k]), int(xs[k + 1]) + 1
            row = bytes(c) * max(0, x1 - x0)
            i = (y * W + max(0, x0)) * 3
            buf[i:i + len(row)] = row


def capsule(x1, y1, x2, y2, r, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def star4(cx, cy, r, c, waist=0.22):
    pts = []
    for i in range(8):
        ang = -math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * waist
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, c)


def star5(cx, cy, r, c, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        ang = rot + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, c)


def clip_circle(cx, cy, r, draw):
    """Run draw(), then restore everything outside the circle from a save."""
    saved = bytes(buf)
    draw()
    cx, cy, r = cx * S, cy * S, r * S
    for y in range(W):
        dy = y + 0.5 - cy
        if abs(dy) >= r:
            spans = [(0, W)]
        else:
            dx = math.sqrt(r * r - dy * dy)
            spans = [(0, int(cx - dx)), (int(cx + dx) + 1, W)]
        for a, b in spans:
            a, b = max(0, a), min(W, b)
            if b > a:
                i = (y * W + a) * 3
                buf[i:i + (b - a) * 3] = saved[i:i + (b - a) * 3]


# ---- stroke lettering (clean retro sans, drawn as capsules) --------
def _arc_pts(cx0, cy0, rx, ry, a0, a1, n=14):
    return [(cx0 + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy0 + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


STROKES = {
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.64), (0.76, 0.64)]],
    "E": [[(0.85, 0), (0.1, 0), (0.1, 1), (0.85, 1)], [(0.1, 0.5), (0.7, 0.5)]],
    "F": [[(0.85, 0), (0.1, 0), (0.1, 1)], [(0.1, 0.48), (0.68, 0.48)]],
    "G": [_arc_pts(0.52, 0.5, 0.44, 0.5, -0.7, 4.2) ,
          [(0.55, 0.55), (0.96, 0.55), (0.96, 0.82)]],
    "H": [[(0.08, 0), (0.08, 1)], [(0.92, 0), (0.92, 1)],
          [(0.08, 0.5), (0.92, 0.5)]],
    "I": [[(0.5, 0), (0.5, 1)], [(0.18, 0), (0.82, 0)],
          [(0.18, 1), (0.82, 1)]],
    "N": [[(0.08, 1), (0.08, 0), (0.92, 1), (0.92, 0)]],
    "O": [_arc_pts(0.5, 0.5, 0.44, 0.5, 0, 2 * math.pi, 20)],
    "P": [[(0.1, 1), (0.1, 0), (0.68, 0)] + _arc_pts(0.68, 0.24, 0.26, 0.24, -math.pi / 2, math.pi / 2, 8) + [(0.1, 0.48)]],
    "R": [[(0.1, 1), (0.1, 0), (0.68, 0)] + _arc_pts(0.68, 0.24, 0.26, 0.24, -math.pi / 2, math.pi / 2, 8) + [(0.1, 0.48)],
          [(0.48, 0.48), (0.92, 1)]],
    "S": [[(0.88, 0.14), (0.62, 0.02), (0.28, 0.06), (0.12, 0.26),
           (0.26, 0.44), (0.74, 0.56), (0.88, 0.74), (0.72, 0.94),
           (0.38, 1.0), (0.12, 0.86)]],
    "T": [[(0.02, 0), (0.98, 0)], [(0.5, 0), (0.5, 1)]],
    "0": [_arc_pts(0.5, 0.5, 0.4, 0.5, 0, 2 * math.pi, 20),
          [(0.28, 0.78), (0.72, 0.22)]],
    "7": [[(0.05, 0), (0.95, 0), (0.38, 1)]],
    "-": [[(0.15, 0.5), (0.85, 0.5)]],
    " ": [],
}


def glyph_quad(cx, cy, ang, cell, c, ch):
    """One stroke glyph centred at (cx,cy), rotated by ang.
    Glyph box is 5 cells wide, 7 cells tall."""
    ca, sa = math.cos(ang), math.sin(ang)

    def tf(p):
        lx = (p[0] - 0.5) * 5 * cell
        ly = (p[1] - 0.5) * 7 * cell
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)

    for stroke in STROKES[ch]:
        pts = [tf(p) for p in stroke]
        for a, b in zip(pts, pts[1:]):
            capsule(a[0], a[1], b[0], b[1], cell * 0.66, c)


def arc_text(text, cx, cy, radius, centre_ang, cell, c, flip=False):
    step = (6.4 * cell) / radius
    total = step * (len(text) - 1)
    for i, ch in enumerate(text):
        off = -total / 2 + i * step
        ang = centre_ang - off if flip else centre_ang + off
        x = cx + radius * math.cos(ang)
        y = cy + radius * math.sin(ang)
        rot = ang - math.pi / 2 if flip else ang + math.pi / 2
        glyph_quad(x, y, rot, cell, c, ch)


def flat_text(text, cx, cy, cell, c):
    w = len(text) * 6.4 * cell
    for i, ch in enumerate(text):
        glyph_quad(cx - w / 2 + (i + 0.5) * 6.4 * cell, cy, 0.0, cell, c, ch)


# ---- the patch -------------------------------------------------------
def draw():
    rect(0, 0, 1024, 1024, NAVY)
    # faint stars on the card outside the patch
    seed = 7
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = seed % 1024
        if math.hypot(x - 512, y - 512) > 486:
            circle(x, y, 2.2, (70, 110, 145))

    cx = cy = 512
    circle(cx, cy, 478, CREAM)          # stitched outer rim
    ring(cx, cy, 478, 466, ORANGE)
    circle(cx, cy, 466, NAVY2)          # lettering band
    ring(cx, cy, 466, 458, CREAM)
    circle(cx, cy, 356, FIELD)          # inner field
    ring(cx, cy, 356, 348, CREAM)

    def field_art():
        # deep-space gradient bands (screen-print steps)
        for i, col in enumerate((FIELD, (14, 46, 74), (12, 40, 66), FIELD2)):
            rect(156, 156 + i * 178, 868, 156 + (i + 1) * 178, col)
        # stars
        seed = 41
        for _ in range(130):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            x = 170 + seed % 684
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            y = 170 + seed % 560
            r = 1.6 + (seed % 3)
            circle(x, y, r, (150, 200, 225) if seed % 4 else CREAM)
        star4(268, 300, 20, CREAM)
        star4(770, 262, 15, CYAN)
        star4(726, 560, 12, CREAM)
        star4(292, 596, 11, AMBER)

        # big amber crescent behind the operator, horns up-right
        circle(452, 452, 252, AMBER)
        circle(540, 398, 228, (12, 42, 70))
        # crater dots on the crescent limb
        for x, y, r in ((268, 380, 13), (238, 486, 17), (292, 584, 11),
                        (352, 656, 9)):
            circle(x, y, r, ORANGE)

        # retro horizon stripes
        stripes = [(716, AMBER, 15), (742, ORANGE, 13), (766, RUST, 11),
                   (788, (150, 44, 52), 9)]
        for y, col, h in stripes:
            rect(156, y, 868, y + h, col)

        # ---- the operator: owl-eyed robot bust ----
        # shoulders / suit
        polygon([(356, 812), (392, 690), (632, 690), (668, 812)], NAVY2)
        polygon([(356, 812), (392, 690), (632, 690), (668, 812)], NAVY2)
        capsule(392, 692, 632, 692, 6, CYAN_D)
        capsule(392, 692, 362, 806, 10, CYAN_D)
        capsule(632, 692, 662, 806, 10, CYAN_D)
        # chest panel with gauges and a name tab
        rrect(452, 716, 572, 796, 14, CREAM)
        circle(486, 748, 17, NAVY2)
        circle(486, 748, 11, CYAN)
        capsule(486, 748, 494, 738, 3.5, INK)
        circle(538, 748, 17, NAVY2)
        circle(538, 748, 11, AMBER)
        capsule(538, 748, 530, 738, 3.5, INK)
        rrect(464, 770, 560, 794, 6, RUST)
        flat_text("N-07", 512, 782, 3.1, CREAM)
        # collar
        polygon([(448, 692), (576, 692), (548, 648), (476, 648)], ORANGE)
        # neck
        rect(484, 612, 540, 656, CYAN_D)
        rect(484, 626, 540, 634, NAVY2)
        rect(484, 642, 540, 650, NAVY2)

        # ear dials
        circle(378, 500, 34, ORANGE)
        circle(378, 500, 20, NAVY2)
        circle(378, 500, 9, AMBER)
        circle(646, 500, 34, ORANGE)
        circle(646, 500, 20, NAVY2)
        circle(646, 500, 9, AMBER)

        # head shell
        rrect(386, 356, 638, 632, 92, CREAM)
        rrect(386, 356, 638, 632, 92, CREAM)
        # brow shade line
        capsule(430, 404, 594, 404, 7, ORANGE)
        # visor
        rrect(420, 428, 604, 560, 58, INK)
        # owl eyes: big cyan rings, dark pupils, cream glints
        for ex in (474, 550):
            circle(ex, 494, 34, CYAN)
            circle(ex, 494, 21, INK)
            circle(ex + 8, 482, 7, CREAM)
        # beak-like nose light between/below the eyes
        polygon([(512, 522), (496, 546), (528, 546)], AMBER)
        # mouth grille
        for i in range(5):
            capsule(478 + i * 17, 578, 478 + i * 17, 600, 5, NAVY2)
        # cheek bolts
        circle(424, 592, 8, ORANGE)
        circle(600, 592, 8, ORANGE)

        # antenna with a star beacon
        capsule(512, 356, 512, 286, 8, CREAM)
        circle(512, 356, 15, ORANGE)
        star5(512, 252, 40, AMBER)
        star5(512, 252, 40, AMBER)

        # orbit ring sweeping in front, with a tiny satellite
        for i in range(240):
            t = i / 240 * 2 * math.pi
            x = 512 + 318 * math.cos(t)
            y = 520 + 118 * math.sin(t) - 44 * math.cos(t)
            if math.sin(t) > -0.15:      # front arc only, tapered ends
                taper = min(1.0, (math.sin(t) + 0.15) / 0.45)
                circle(x, y, 2 + 5.5 * taper, CYAN)
        # satellite riding the orbit, upper right: body + solar wings
        def rpoly(cx0, cy0, w, h, ang, col):
            ca, sa = math.cos(ang), math.sin(ang)
            pts = []
            for ox, oy in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)):
                pts.append((cx0 + ox*ca - oy*sa, cy0 + ox*sa + oy*ca))
            polygon(pts, col)
        sang = -0.6
        rpoly(778, 368, 104, 40, sang, CYAN)
        rpoly(778, 368, 104, 10, sang, CYAN_D)
        rpoly(778, 368, 46, 58, sang, CREAM)
        circle(778, 368, 12, RUST)
        capsule(778, 368, 818, 322, 5, CREAM)
        circle(822, 318, 8, AMBER)

    clip_circle(cx, cy, 348, field_art)
    ring(cx, cy, 356, 348, CREAM)

    # lettering on the band
    arc_text("NIGHT SHIFT", cx, cy, 408, -math.pi / 2, 10.5, CREAM)
    arc_text("OPERATOR", cx, cy, 408, math.pi / 2, 10.5, AMBER, flip=True)
    star5(cx - 408, cy, 26, ORANGE)
    star5(cx + 408, cy, 26, ORANGE)
    # stitch dashes just inside the rim
    for i in range(72):
        t = i / 72 * 2 * math.pi
        x = cx + 472 * math.cos(t)
        y = cy + 472 * math.sin(t)
        circle(x, y, 3.2, NAVY)


def write_png(path):
    out = bytearray()
    for y in range(1024):
        out.append(0)
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = S * S
            out += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(out), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    os.chmod(path, 0o644)
    print(f"wrote {path}: 1024x1024, {size} bytes")


if __name__ == "__main__":
    main()
