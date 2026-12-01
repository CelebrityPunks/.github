#!/usr/bin/env python3
"""Grim Tales After Dark: horror-story video renderer.

Art style: boiling ink drawings (redrawn with jitter 12x a second, like hand-drawn
animation on twos), a slow breathing warp, 1-bit ordered dithering, and a 3-colour
palette: aged paper, ink, dried blood. Narration: Kokoro TTS, pitched down and
reverberated. Score and sound effects are synthesised.

Usage: python3 render.py episodes/thirteenth_step.py [out.mp4]
"""
import importlib.util
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 960, 540              # drawing resolution (upscaled 2x, nearest, for chunky pixels)
OW, OH = 1920, 1080
ANIM_FPS, OUT_FPS = 12, 24   # drawn on twos
PAPER = np.array([222, 210, 182], np.uint8)
INK = np.array([12, 9, 9], np.uint8)
RED = np.array([150, 18, 22], np.uint8)
SR = 48000

FONT_DIR = os.path.join(HERE, "fonts")
_fc = {}


def font(name, size):
    if (name, size) not in _fc:
        _fc[(name, size)] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    return _fc[(name, size)]


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ wobbly ink helpers
def densify(pts, step=14, closed=False):
    out = []
    seq = pts + ([pts[0]] if closed else [])
    for (x0, y0), (x1, y1) in zip(seq, seq[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n):
            out.append((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n))
    out.append(seq[-1])
    return out


def wob(pts, rng, amt):
    return [(x + rng.uniform(-amt, amt), y + rng.uniform(-amt, amt)) for x, y in pts]


class Canvas:
    def __init__(self, fi, t_scene, dur, sentences):
        self.g = Image.new("L", (W, H), 0)        # ink/paper tone (0 = ink, 255 = paper)
        self.r = Image.new("L", (W, H), 0)        # blood-red mask
        self.dg = ImageDraw.Draw(self.g)
        self.dr = ImageDraw.Draw(self.r)
        self.rng = random.Random(fi * 7919)       # changes every drawn frame -> boil
        self.t, self.dur = t_scene, dur
        self.sentences = sentences                # [(local_start, local_end, text)]
        self.warp = 2.5
        self.no_subs = False

    def line(self, pts, v, width=3, amt=1.6, red=False, closed=False):
        p = wob(densify(pts, closed=closed), self.rng, amt)
        (self.dr if red else self.dg).line(p, fill=v if not red else 255, width=width, joint="curve")

    def poly(self, pts, v, amt=1.6, red=False):
        p = wob(densify(pts, closed=True), self.rng, amt)
        (self.dr if red else self.dg).polygon(p, fill=v if not red else 255)

    def ellipse(self, cx, cy, rx, ry, v, amt=1.2, red=False, outline=None, width=3, rot=0.0):
        pts = []
        for i in range(36):
            a = 2 * math.pi * i / 36
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
        p = wob(pts, self.rng, amt)
        d = self.dr if red else self.dg
        if v is not None:
            d.polygon(p, fill=v if not red else 255)
        if outline is not None:
            d.line(p + [p[0]], fill=outline if not red else 255, width=width, joint="curve")

    def text(self, xy, s, f, v, anchor="mm", amt=1.5, red=False, per_letter=True):
        d = self.dr if red else self.dg
        if not per_letter:
            d.text((xy[0] + self.rng.uniform(-amt, amt), xy[1] + self.rng.uniform(-amt, amt)), s,
                   font=f, fill=255 if red else v, anchor=anchor)
            return
        total = f.getlength(s)
        x = xy[0] - (total / 2 if anchor[0] == "m" else 0)
        for ch in s:
            d.text((x + self.rng.uniform(-amt, amt), xy[1] + self.rng.uniform(-amt, amt)), ch,
                   font=f, fill=255 if red else v, anchor="l" + anchor[1])
            x += f.getlength(ch)

    def gradient(self, top, bottom):
        col = np.linspace(top, bottom, H, dtype=np.float32)[:, None].repeat(W, 1)
        self.g = Image.fromarray(col.astype(np.uint8))
        self.dg = ImageDraw.Draw(self.g)


# ------------------------------------------------------------------ scenes
def v_title(c, t, dur, p):
    c.gradient(8, 22)
    a = ease((t - 0.3) / 1.2)
    c.text((W / 2, 200), "GRIM TALES", font("IMFellSC-Regular.ttf", 104), int(225 * a), amt=2.5)
    c.text((W / 2, 290), "AFTER  DARK", font("IMFellSC-Regular.ttf", 60), int(200 * a), amt=2)
    # a red smear with drips
    if t > 1.0:
        k = ease((t - 1.0) / 1.0)
        c.line([(300, 345), (300 + 360 * k, 342)], 255, width=7, amt=2.5, red=True)
        rr = random.Random(3)
        for i in range(7):
            x = 320 + rr.random() * 330
            if x < 300 + 360 * k:
                ln = min(1, (t - 1.4 - i * 0.15) / 2.5) * rr.uniform(20, 90)
                if ln > 0:
                    c.line([(x, 344), (x, 344 + ln)], 255, width=4, amt=1, red=True)
    if t > 2.8:
        c.text((W / 2, 430), p.get("episode", ""), font("IMFell-Italic.ttf", 40),
               int(190 * ease((t - 2.8) / 1.0)), amt=1.2)


def _tree(c, x, y, ang, ln, depth, v):
    if depth == 0 or ln < 6:
        return
    x2, y2 = x + ln * math.cos(ang), y - ln * math.sin(ang)
    c.line([(x, y), (x2, y2)], v, width=max(1, depth), amt=1.2)
    rr = random.Random(int(x * 13 + y * 7 + depth))
    for k in range(2):
        _tree(c, x2, y2, ang + rr.uniform(-0.8, 0.8), ln * rr.uniform(0.6, 0.78), depth - 1, v)


def v_house(c, t, dur, p):
    night = p.get("night")
    c.gradient(12 if night else 26, 34 if night else 70)
    s = 1 + 0.05 * t / dur
    T = lambda x, y: (480 + (x - 480) * s, 300 + (y - 300) * s)  # noqa: E731
    mx, my = T(760, 110)
    c.ellipse(mx, my, 52 * s, 52 * s, 215 if not night else 150)
    c.ellipse(mx - 14, my - 8, 10, 8, 170 if not night else 110)
    c.ellipse(mx + 18, my + 14, 7, 6, 180 if not night else 120)
    if night:
        c.ellipse(mx, my, 52 * s, 52 * s, None, red=True, outline=255, width=4)
    hill = [T(-50, 430)] + [T(x, 410 + 18 * math.sin(x / 140)) for x in range(0, 1020, 60)] + [T(1010, 600), T(-50, 600)]
    c.poly(hill, 0)
    lean = 0.10
    base = [(330, 420), (330, 250), (480, 140), (640, 245), (640, 420)]
    house = [T(x + (420 - y) * lean, y) for x, y in base]
    c.poly(house, 4)
    c.line(house, 150, width=3, closed=True)
    # windows: one is an eye
    for (wx, wy) in ((390, 290), (560, 290)):
        x0, y0 = T(wx + (420 - wy) * lean, wy)
        if (wx, wy) == (560, 290):
            open_ = 0.25 + 0.75 * abs(math.sin(t * 0.4)) if not night else 1.0
            c.ellipse(x0, y0, 34 * s, 20 * s * open_, 200)
            c.ellipse(x0, y0, 9 * s, 9 * s * open_, 0)
            if night:
                c.ellipse(x0, y0, 9 * s, 9 * s * open_, None, red=True, outline=255, width=6)
        else:
            c.poly([(x0 - 26 * s, y0 - 30 * s), (x0 + 26 * s, y0 - 30 * s), (x0 + 26 * s, y0 + 30 * s),
                    (x0 - 26 * s, y0 + 30 * s)], 40 if night else 190)
            c.line([(x0, y0 - 30 * s), (x0, y0 + 30 * s)], 0, width=3)
    # basement window glowing
    bx, by = T(480 + 15 * lean, 405)
    c.poly([(bx - 40, by - 9), (bx + 40, by - 9), (bx + 40, by + 9), (bx - 40, by + 9)], 255, red=True)
    tx, ty = T(150, 430)
    _tree(c, tx, ty, math.pi / 2 + 0.1, 110 * s, 7, 0)


def v_door(c, t, dur, p):
    c.gradient(70, 40)
    for x in range(0, W, 46):           # wallpaper stripes
        c.line([(x, 0), (x + 6, H)], 55, width=10, amt=2)
    c.poly([(360, 40), (600, 40), (600, 560), (360, 560)], 24)
    gap = 18 + 70 * ease(t / dur)
    c.poly([(380, 60), (580 - gap, 70), (580 - gap, 550), (380, 560)], 95)
    c.line([(380, 60), (580 - gap, 70), (580 - gap, 550), (380, 560)], 160, width=3, closed=True)
    c.poly([(580 - gap, 60), (580, 60), (580, 560), (580 - gap, 560)], 0)
    c.ellipse(550 - gap, 320, 9, 9, 200)
    if t > dur * 0.62:                   # something watching through the gap
        k = ease((t - dur * 0.62) / 1.5)
        ex = 580 - gap / 2
        for dy in (0, 26):
            c.ellipse(ex, 440 + dy, 6 * k, 3 * k, None, red=True, outline=255, width=4)


def _stairs(c, count, t, deep=False, bulb_v=235):
    vp = (480 + 6 * math.sin(t * 0.7), 250 + 5 * math.sin(t * 0.9))
    c.gradient(0, 30)
    r = 0.80 if count < 20 else 0.88
    # walls
    for side in (-1, 1):
        c.line([(480 + side * 560, 560), (vp[0] + side * 38, vp[1])], 70, width=4, amt=2)
        c.line([(480 + side * 560, -20), (vp[0] + side * 38, vp[1] - 40)], 45, width=3, amt=2)
    for k in range(count, -1, -1):
        f = r ** k
        f2 = r ** (k + 1)
        y = vp[1] + (560 - vp[1]) * f
        y2 = vp[1] + (560 - vp[1]) * f2
        half = 40 + 520 * f
        half2 = 40 + 520 * f2
        shade = int(40 + 160 * f ** 0.6)
        ym = y2 + (y - y2) * 0.45                  # tread (lit) above, riser (dark) below
        c.poly([(480 - half2, y2), (480 + half2, y2), (480 + half, ym), (480 - half, ym)], shade, amt=1.4)
        c.poly([(480 - half, ym), (480 + half, ym), (480 + half, y), (480 - half, y)], int(shade * 0.35), amt=1.4)
        c.line([(480 - half, ym), (480 + half, ym)], min(255, shade + 50), width=2, amt=1.6)
    # the bulb at the bottom
    bf = 1.0 if not deep else 0.45
    rad = (14 if count < 20 else 7) * bf + 2
    c.ellipse(vp[0], vp[1] - 10, rad * 3, rad * 3, 40)
    c.ellipse(vp[0], vp[1] - 10, rad, rad, int(bulb_v * bf))
    return vp


def v_stairs(c, t, dur, p):
    n = p["count"]
    shown = n - 1 if (p.get("creak") and t < 2.4) else n
    vp = _stairs(c, shown, t, deep=p.get("deep"))
    f = font("IMFellSC-Regular.ttf", 120)
    glitch = p.get("creak") and 2.4 < t < 2.9
    c.text((820, 120), str(shown), f, 225, amt=4 if glitch else 1.8, red=glitch)
    c.line([(760, 190), (880, 186)], 255, width=5, amt=2, red=True)
    if p.get("deep") and t > dur * 0.78:
        k = ease((t - dur * 0.78) / 1.2)
        for dx in (-7, 7):
            c.ellipse(vp[0] + dx, vp[1] + 6, 3 * k, 2 * k, None, red=True, outline=255, width=3)


def _tally_marks(c, n0, n, x0, y0, v, width=3):
    for i in range(n0, n):
        g, k = divmod(i, 5)
        row, col = divmod(g, 7)
        gx, gy = x0 + col * 104, y0 + row * 96
        if k < 4:
            x = gx + k * 16
            c.line([(x, gy), (x + 3, gy + 66)], v, width=width, amt=1.8)
        else:
            c.line([(gx - 10, gy + 50), (gx + 62, gy + 12)], v, width=width, amt=1.8)


def v_tally(c, t, dur, p):
    c.gradient(38, 26)
    for row in range(0, H, 36):          # bricks
        off = 0 if (row // 36) % 2 else 40
        for x in range(-80 + off, W, 80):
            c.line([(x, row), (x + 78, row), (x + 78, row + 34)], 50, width=2, amt=1.2)
    a, b = p["from"], p["to"]
    if p.get("old"):
        _tally_marks(c, 0, 40, 120, 300, 105, width=3)            # his marks, faded
        k = ease((t - 0.5) / (dur * 0.5))
        _tally_marks(c, 0, int(a + (b - a) * k), 120, 40, 225)
        if t > c.sentences[-1][0] - 0.2 if c.sentences else dur * 0.8:
            kk = ease((t - (c.sentences[-1][0] - 0.2)) / 0.8)
            c.text((620, 500), "YOUR TURN", font("IMFellSC-Regular.ttf", 54), int(225 * kk), amt=2.2)
    else:
        k = ease((t - 0.5) / (dur * 0.8))
        _tally_marks(c, 0, int(a + (b - a) * k), 120, 80, 225)


def v_bulb(c, t, dur, p):
    c.gradient(0, 8)
    ang = 0.32 * math.sin(t * 1.25)
    bx, by = 480 + 250 * math.sin(ang), 250 * math.cos(ang)
    c.line([(480, 0), (bx, by)], 120, width=2, amt=0.8)
    shrink = 1 - 0.45 * ease(t / dur)
    for spread, v in ((300, 40), (210, 70), (130, 105)):
        sp = spread * shrink
        c.poly([(bx - 8, by), (bx + 8, by), (bx + sp + 220 * math.sin(ang), 560), (bx - sp + 220 * math.sin(ang), 560)], v,
               amt=2)
    c.ellipse(bx, by + 6, 18 * shrink + 4, 22 * shrink + 4, 245)
    if t > dur * 0.45:                    # a tall shape at the edge of the light
        k = ease((t - dur * 0.45) / 2)
        sx = 180
        c.poly([(sx - 18, 560), (sx - 12, 300), (sx, 260), (sx + 12, 300), (sx + 18, 560)], 0, amt=2.5)
        c.ellipse(sx, 250, 14, 18, 0)
        for dx in (-5, 5):
            c.ellipse(sx + dx, 246, 2.5 * k, 1.5 * k, None, red=True, outline=255, width=2)


def v_eyes(c, t, dur, p):
    c.gradient(0, 6)
    rr = random.Random(11)
    final = p.get("final")
    n = 14 if not final else 22
    for i in range(n):
        x, y = rr.uniform(70, 890), rr.uniform(60, 480)
        size = rr.uniform(14, 40)
        start = rr.uniform(0.2, dur * 0.7)
        blink = abs(math.sin(t * rr.uniform(0.6, 1.4) + i)) > 0.06
        op = ease((t - start) / 0.8) * (1 if blink else 0.1)
        if final and t > dur - 2.2:
            op *= 1 - ease((t - (dur - 2.2)) / 1.2)
        if op <= 0.02:
            continue
        c.ellipse(x, y, size * 1.7, size * 0.7 * op, 200, amt=1.4)
        c.ellipse(x, y, size * 0.5, size * 0.5 * min(1, op * 1.2), None, red=True, outline=255, width=max(2, int(size / 5)))
        c.ellipse(x, y, size * 0.22, size * 0.22 * op, 0, amt=0.6)
    if final:
        k = ease((t - 0.6) / 2.5) * (1 - ease((t - (dur - 2.2)) / 1.2))
        if k > 0.02:
            c.ellipse(480, 280, 230, 95 * k, 215, amt=2.5)
            c.ellipse(480, 280, 80, 80 * k, None, red=True, outline=255, width=20)
            c.ellipse(480, 280, 34, 34 * k, 0, amt=1)


def v_neighbor(c, t, dur, p):
    c.gradient(45, 30)
    tilt = 0.10 * math.sin(t * 0.35) + 0.15 * ease(t / dur)
    face = Image.new("L", (W, H), 0)
    fm = Image.new("L", (W, H), 0)
    cg, cr = c.g, c.r
    c.g, c.r = face, Image.new("L", (W, H), 0)
    c.dg, c.dr = ImageDraw.Draw(face), ImageDraw.Draw(c.r)
    for i in range(40):                       # hair
        x = 340 + i * 7
        c.line([(480, 70), (x - 20, 150), (x - 40 + i, 520)], 160, width=2, amt=2)
    c.ellipse(480, 290, 108, 205, 205, amt=1.8)
    look_down = 22 * ease((t - dur * 0.72) / 1.5)
    for ex in (402, 558):                      # tiny eyes, too far apart
        c.ellipse(ex, 225, 13, 7, 235)
        c.ellipse(ex, 225 + look_down * 0.25, 4, 4, 0, amt=0.6)
        c.line([(ex - 20, 205), (ex + 18, 210)], 120, width=2)
    c.line([(480, 240), (474, 330), (488, 336)], 140, width=2)
    smile = 18 * math.sin(t * 0.6)
    c.line([(400, 400), (480, 404 + smile * 0.2), (560, 398)], 30, width=4, amt=1.4)
    for k in range(5):                          # stitches over the mouth
        x = 418 + k * 32
        c.line([(x, 390), (x + 4, 414)], 40, width=2, amt=1)
    for y in (300, 330, 460):
        c.line([(420, y), (450, y + 6)], 165, width=2)
    rf = c.r
    c.g, c.r, c.dg, c.dr = cg, cr, ImageDraw.Draw(cg), ImageDraw.Draw(cr)
    deg = math.degrees(tilt)
    face_r = face.rotate(deg, resample=Image.BICUBIC, center=(480, 290))
    mask = face_r.point(lambda v: 255 if v > 8 else 0)
    c.g.paste(face_r, (0, 0), mask)
    c.r.paste(rf.rotate(deg, center=(480, 290)), (0, 0), mask)
    # screen-door mesh
    for x in range(0, W, 7):
        c.dg.line([(x, 0), (x, H)], fill=18, width=1)
    for y in range(0, H, 7):
        c.dg.line([(0, y), (W, y)], fill=18, width=1)


def v_figure(c, t, dur, p):
    near = p.get("near")
    if not near:
        vp = _stairs(c, 40, t, deep=True, bulb_v=120)
        fx, fy = vp[0], vp[1] + 60
        s = 1.0 + 0.25 * ease(t / dur)
        body = [(fx - 9 * s, fy + 10), (fx - 5 * s, fy - 150 * s), (fx + 5 * s, fy - 150 * s), (fx + 9 * s, fy + 10)]
        c.poly(body, 190, amt=2.5)
        jerk = math.floor(t * 2) / 2
        tilt = 0.9 + 0.3 * math.sin(jerk * 1.7)
        hx, hy = fx, fy - 160 * s
        c.ellipse(hx, hy, 11 * s, 15 * s, 200, rot=tilt)
        for dx in (-4, 4):
            c.ellipse(hx + dx * s, hy - 2 * s, 2.5 * s, 3.5 * s, 0, amt=0.4)
        for side in (-1, 1):                     # arms far too long, reaching up the stairs
            reach = 0.4 + 0.6 * ease(t / dur)
            pts = [(fx + side * 6 * s, fy - 130 * s), (fx + side * 70 * s, fy - 60 * s),
                   (fx + side * (120 + 220 * reach) * s, fy + 90 * reach * s)]
            c.line(pts, 190, width=3, amt=2.5)
            ex, ey = pts[-1]
            for k in range(4):
                c.line([(ex, ey), (ex + side * (16 + 4 * k), ey + 10 + k * 7)], 190, width=2, amt=1.5)
    else:
        c.gradient(0, 0)
        s = 1 + 0.35 * ease(t / dur)
        jerk = math.floor(t * 2) / 2
        rot = 0.25 + 0.15 * math.sin(jerk * 2.3)
        c.ellipse(480, 300, 160 * s, 230 * s, 190, amt=3.2, rot=rot)
        for dx in (-55, 55):
            ex = 480 + dx * s * math.cos(rot)
            ey = 250 + dx * s * math.sin(rot)
            c.ellipse(ex, ey, 34 * s, 46 * s, 0, amt=2.5, rot=rot)
            c.ellipse(ex, ey, 4 * s, 4 * s, None, red=True, outline=255, width=3)
        open_ = 0.2 + 0.8 * abs(math.sin(t * 0.9))
        c.ellipse(480 - 40 * s * math.sin(rot), 400 * (1 + 0.1 * (s - 1)), 70 * s, 26 * s * open_, None,
                  red=True, outline=255, width=8, rot=rot)
        c.warp = 4.5


def v_letter(c, t, dur, p):
    c.gradient(198, 172)
    rr = random.Random(5)
    for i in range(9):                          # stains
        c.ellipse(rr.uniform(0, W), rr.uniform(0, H), rr.uniform(30, 120), rr.uniform(20, 80), 150 + rr.randint(0, 25),
                  amt=4)
    f = font("IMFell-Italic.ttf", 30)
    y = 70
    for (s0, s1, text) in c.sentences:
        if t < s0:
            break
        words, line_ = text.split(), ""
        shown = text[: int((t - s0) / max(0.4, s1 - s0) * len(text) * 1.15) + 1]
        lines, cur = [], ""
        for w in shown.split(" "):
            if f.getlength(cur + " " + w) > 760:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        lines.append(cur)
        for ln in lines:
            c.text((100, y), ln, f, 25, anchor="lm", amt=0.8, per_letter=False)
            y += 40
        y += 14
    c.ellipse(830, 470, 34, 44, None, red=True, outline=255, width=6, rot=0.4)   # a thumbprint
    c.ellipse(830, 470, 20, 28, None, red=True, outline=255, width=4, rot=0.4)
    c.no_subs = True
    c.warp = 1.5


def v_endcard(c, t, dur, p):
    c.gradient(4, 14)
    a = ease((t - 0.4) / 1.2)
    c.text((W / 2, 220), "GRIM TALES", font("IMFellSC-Regular.ttf", 84), int(215 * a), amt=2.2)
    c.text((W / 2, 295), "AFTER  DARK", font("IMFellSC-Regular.ttf", 48), int(190 * a), amt=1.8)
    if t > 2.0:
        c.text((W / 2, 400), "Leave the light on.", font("IMFell-Italic.ttf", 36),
               int(200 * ease((t - 2) / 1.2)), amt=1, red=False)


VISUALS = {"title": v_title, "house": v_house, "door": v_door, "stairs": v_stairs, "tally": v_tally,
           "bulb": v_bulb, "eyes": v_eyes, "neighbor": v_neighbor, "figure": v_figure, "letter": v_letter,
           "endcard": v_endcard}

# ------------------------------------------------------------------ post: warp, grain, dither
_b = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38],
               [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
               [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]], np.float32)
BAYER = (np.tile((_b + 0.5) / 64.0, (H // 8 + 1, W // 8 + 1))[:H, :W] * 255).astype(np.float32)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1.25 - 0.85 * (((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2), 0.15, 1.0)


def post(g, r, t, amp, fade, glitch):
    g = np.asarray(g, np.float32)
    r = np.asarray(r, np.float32)
    # breathing warp
    dx = amp * np.sin(YY / 37.0 + t * 1.7) + amp * 0.6 * np.sin(YY / 11.0 - t * 2.3)
    dy = amp * 0.7 * np.sin(XX / 53.0 + t * 1.3)
    xi = np.clip((XX + dx).astype(np.int32), 0, W - 1)
    yi = np.clip((YY + dy).astype(np.int32), 0, H - 1)
    g, r = g[yi, xi], r[yi, xi]
    rng = np.random.default_rng(int(t * ANIM_FPS) + 1)
    flicker = 1.0 + rng.uniform(-0.06, 0.04)
    g = g * VIG * flicker * fade + rng.normal(0, 16, (H, W)).astype(np.float32)
    r = r * fade
    if glitch:
        g = 255 - g
        for _ in range(6):
            y0 = int(rng.integers(0, H - 40))
            h = int(rng.integers(4, 40))
            g[y0:y0 + h] = np.roll(g[y0:y0 + h], int(rng.integers(-60, 60)), axis=1)
    ink = g > BAYER
    red = (r > BAYER * 0.9) & (r > 20)
    out = np.where(ink[..., None], PAPER, INK)
    out = np.where(red[..., None], RED, out)
    return out


# ------------------------------------------------------------------ timeline
def build_timeline(story, clips, lead=0.9, gap=0.85):
    """clips: {(scene_idx, sent_idx): seconds}. Returns scenes [(start, end, visual, params, sents)], subs."""
    scenes, subs, t = [], [], 0.0
    for si, (vis, params, sents, pause) in enumerate(story):
        start = t
        local, ss = lead, []
        if not sents:
            dur = 6.5 if vis == "title" else 9.0
        else:
            for k, text in enumerate(sents):
                d = clips[(si, k)]
                ss.append((local, local + d, text))
                subs.append((start + local, start + local + d, text, si))
                local += d + gap
            dur = local + pause + 0.3
        scenes.append((start, start + dur, vis, params, ss))
        t += dur
    return scenes, subs, t


STINGERS = ("something at the bottom said, forty.", "Your turn.", "That's me now.", "It was ahead.")


class Episode:
    def __init__(self, story, title, clips):
        self.story = story
        self.title = title
        self.scenes, self.subs, self.duration = build_timeline(story, clips)
        self.glitches = [s for (s, e, txt, si) in self.subs if txt in STINGERS]


EP = None


def render_frame(fi):
    t = fi / ANIM_FPS
    for (s, e, vis, params, sents) in EP.scenes:
        if s <= t < e:
            break
    lt, dur = t - s, e - s
    c = Canvas(fi, lt, dur, sents)
    p = dict(params)
    p.setdefault("episode", EP.title)
    VISUALS[vis](c, lt, dur, p)
    fade = ease(lt / 0.7) * (1 - ease((lt - (dur - 0.7)) / 0.7))
    glitch = any(0 <= t - gt < 0.25 for gt in EP.glitches)
    arr = post(c.g, c.r, t, c.warp, fade, glitch)
    img = Image.fromarray(arr.astype(np.uint8)).resize((OW, OH), Image.NEAREST)
    if not c.no_subs:
        for (a, b, text, si) in EP.subs:
            if a - 0.1 <= t < b + 0.35:
                d = ImageDraw.Draw(img)
                f = font("IMFell-Italic.ttf", 50)
                d.text((OW / 2, OH - 110), text, font=f, fill=tuple(int(x) for x in PAPER), anchor="mm",
                       stroke_width=5, stroke_fill=tuple(int(x) for x in INK))
                break
    return img.tobytes()


# ------------------------------------------------------------------ audio
def synth_voice(story, voice, speed, cache):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "anti-ai-channel", "episodes"))
    from kokoro_onnx import Kokoro
    model = os.environ.get("KOKORO_DIR", "/home/user/tts-models")
    k = Kokoro(os.path.join(model, "kokoro-v1.0.onnx"), os.path.join(model, "voices-v1.0.bin"))
    os.makedirs(cache, exist_ok=True)
    clips, audio = {}, {}
    for si, (_, _, sents, _) in enumerate(story):
        for j, text in enumerate(sents):
            path = os.path.join(cache, f"{si:02d}_{j:02d}_{voice}_{speed:.2f}.wav")
            if not os.path.exists(path):
                s, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
                sf.write(path, s, sr)
            s, sr = sf.read(path, dtype="float32")
            audio[(si, j)] = (s, sr)
            clips[(si, j)] = len(s) / sr
    return clips, audio


def make_score(ep, out_wav, work):
    n = int(ep.duration * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(7)
    # low dissonant drone, minor-second beating, swelling toward the end
    swell = 0.6 + 0.4 * np.clip(t / ep.duration, 0, 1) ** 2
    drone = (0.22 * np.sin(2 * np.pi * 41.2 * t) + 0.18 * np.sin(2 * np.pi * 43.65 * t)
             + 0.07 * np.sin(2 * np.pi * 61.7 * t + 0.4 * np.sin(2 * np.pi * 0.07 * t))
             + 0.04 * np.sin(2 * np.pi * 349.2 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.031 * t))) * swell
    # wind: brown noise with a slow gust envelope
    white = rng.normal(0, 1, n).astype(np.float32)
    brown = np.cumsum(white)
    brown = brown - np.convolve(brown, np.ones(4801) / 4801, mode="same")
    brown /= np.max(np.abs(brown)) + 1e-6
    wind = 0.18 * brown * (0.4 + 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t + 1)))
    mix = drone + wind

    def add(sig, at):
        a = int(at * SR)
        b = min(n, a + len(sig))
        if a < n:
            mix[a:b] += sig[: b - a]

    def creak(dur=0.9):
        tt = np.arange(int(dur * SR)) / SR
        f = 150 - 70 * tt / dur
        ph = 2 * np.pi * np.cumsum(f) / SR
        rough = (np.sin(2 * np.pi * 31 * tt) > 0).astype(np.float32) * 0.6 + 0.4
        return (0.35 * np.sign(np.sin(ph)) * rough * np.exp(-2.5 * tt) * np.sin(np.pi * tt / dur)).astype(np.float32)

    def boom(dur=3.0):
        tt = np.arange(int(dur * SR)) / SR
        return (0.9 * np.sin(2 * np.pi * (55 - 25 * tt / dur) * tt) * np.exp(-1.6 * tt)
                + 0.3 * rng.normal(0, 1, len(tt)) * np.exp(-9 * tt)).astype(np.float32)

    def thump(at):
        tt = np.arange(int(0.35 * SR)) / SR
        th = (0.8 * np.sin(2 * np.pi * 52 * tt) * np.exp(-14 * tt)).astype(np.float32)
        add(th, at)
        add(th * 0.6, at + 0.28)

    for (s, e, vis, params, sents) in ep.scenes:
        if vis == "title":
            add(boom(), s + 1.0)
        if vis == "stairs":
            for (a, b, txt) in sents:
                add(creak(), s + a - 0.4)
        if vis == "figure":
            beat = s + 0.3
            while beat < e:
                thump(beat)
                beat += 0.86 if not params.get("near") else 0.7
    for gt in ep.glitches:
        add(boom(2.2) * 0.9, gt)
    mix /= max(1.0, float(np.max(np.abs(mix))) / 0.9)
    sf.write(out_wav, np.stack([mix, mix], 1), SR)


def make_voice_track(ep, audio, out_wav):
    n = int(ep.duration * 24000)
    track = np.zeros(n, np.float32)
    for (a, b, text, si) in ep.subs:
        j = [x[2] for x in ep.scenes[si][4]].index(text)
        s, sr = audio[(si, j)]
        i0 = int(a * sr)
        track[i0:i0 + len(s)] += s[: max(0, n - i0)]
    sf.write(out_wav, track, 24000)


def mix_audio(ep, audio, work, out_wav):
    vo = os.path.join(work, "vo_dry.wav")
    score = os.path.join(work, "score.wav")
    make_voice_track(ep, audio, vo)
    make_score(ep, score, work)
    # chilling voice: ~2 semitones down (tempo kept), an octave-down shadow, reverb, ducked score
    fc = (
        "[0:a]asetrate=24000*0.89,aresample=48000,atempo=1.1236,highpass=f=70,lowpass=f=7500,asplit=2[v1][v2];"
        "[v2]asetrate=48000*0.5,aresample=48000,atempo=2.0,lowpass=f=900,volume=0.22[shadow];"
        "[v1][shadow]amix=inputs=2:normalize=0,aecho=0.85:0.55:70|140|260:0.28|0.18|0.10,"
        "pan=stereo|c0=c0|c1=c0,asplit=2[voice][sc];"
        "[1:a]volume=0.5[bed];[bed][sc]sidechaincompress=threshold=0.04:ratio=5:attack=15:release=500[duck];"
        "[voice][duck]amix=inputs=2:normalize=0[out]"
    )
    raw = os.path.join(work, "mix_raw.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-i", score, "-filter_complex", fc,
                    "-map", "[out]", "-ar", "48000", raw], check=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    integrated = float(r.stderr[r.stderr.rfind("Summary:"):].split("I:")[1].split("LUFS")[0])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                    f"volume={-14.0 - integrated:.2f}dB,alimiter=limit=0.84:level=false", out_wav], check=True)


# ------------------------------------------------------------------ main
def load_episode(path):
    spec = importlib.util.spec_from_file_location("ep", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def prepare(ep_path, voice="bm_george", speed=0.78):
    global EP
    mod = load_episode(ep_path)
    name = os.path.splitext(os.path.basename(ep_path))[0]
    work = os.path.join(HERE, "out", f"{name}_work")
    clips, audio = synth_voice(mod.STORY, voice, speed, os.path.join(work, "vo"))
    EP = Episode(mod.STORY, mod.TITLE, clips)
    return EP, audio, work, name


def main():
    ep_path = sys.argv[1]
    voice = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--voice=")), "bm_george")
    ep, audio, work, name = prepare(ep_path, voice)
    out = next((a for a in sys.argv[2:] if not a.startswith("--")), os.path.join(HERE, "out", f"{name}.mp4"))
    print(f"duration {ep.duration / 60:.2f} min, {len(ep.scenes)} scenes, {len(ep.subs)} lines", flush=True)
    wav = os.path.join(work, "mix.wav")
    mix_audio(ep, audio, work, wav)
    n = int(ep.duration * ANIM_FPS)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}",
           "-r", str(ANIM_FPS), "-i", "-", "-i", wav, "-r", str(OUT_FPS),
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    batch = ANIM_FPS * 2
    with Pool() as pool:
        for start in range(0, n, batch):
            for fr in pool.map(render_frame, range(start, min(n, start + batch)), chunksize=4):
                p.stdin.write(fr)
            if start % (ANIM_FPS * 15) == 0:
                print(f"  {start // ANIM_FPS:>3}s / {int(ep.duration)}s", flush=True)
    p.stdin.close()
    p.wait()
    print("done:", out)


if __name__ == "__main__":
    main()
