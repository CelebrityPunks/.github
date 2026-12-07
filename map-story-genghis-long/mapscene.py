"""Genghis Khan (long form, 4 chapters) - map animation. One engraved Eurasia map, a keyframed camera, collage pieces pinned to places."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import math
import numpy as np, cv2
from lib import *
import figures as fg
import atlas
import scene as base     # timing, cue(), pieces, cards, sfx helpers

cue, STARTS, DUR = base.cue, base.STARTS, base.DUR
SFX = []


def sfx(name, at, vol=1.0): SFX.append((name, int(at), vol))


A = atlas
MIPS = YA = YS = None
PAPER = SPECKS = None
P = base.P

# places
ONON = (108.9, 48.9); BURKHAN = (108.65, 48.76); ZHONGDU = (116.4, 39.9); OTRAR = (68.3, 42.85)
BUKH = (64.42, 39.77); SAMK = (66.97, 39.65); KALKA = (37.7, 47.4); XQ = (106.27, 38.47)
KIEV = (30.52, 50.45); BAGHDAD = (44.37, 33.31); YAMEN = (113.1, 22.4); BALAS = (75.2, 42.75); INDUS = (71.6, 33.4)
TATAR = (117.5, 48.0); KERAIT = (106.9, 47.9); MERKIT = (105.8, 51.2); NAIMAN = (91.0, 48.0); TAYICHI = (111.6, 50.2)
DALAN = (110.3, 48.2); ISLAND = (52.6, 37.7); KHWAREZM = (62.0, 38.5)


# ------------------------------------------------------------------ camera
def C(lon, lat, z):
    x, y = A.M(lon, lat); return (x, y, z)


def focus(lon, lat, z, sx=1250, sy=600):
    """Camera that puts (lon, lat) at screen (sx, sy): right of centre, clear of the title card."""
    x, y = A.M(lon, lat); return (x - (sx - W / 2) / z, y - (sy - H / 2) / z, z)


WIDE = C(81, 44, 0.285)
TARGET = [focus(*ONON, 0.62), focus(*ONON, 0.8), focus(114, 48.3, 0.72), focus(*ONON, 0.85), focus(110, 49.5, 0.9),
          focus(106.5, 50.3, 0.82), focus(107.5, 48.6, 0.78), C(103, 48.5, 0.48), focus(109.6, 48.5, 0.82), C(106, 47.5, 0.6),
          focus(114.5, 48.2, 0.72), focus(*KERAIT, 0.85), focus(97, 48.3, 0.6), focus(*ONON, 0.72), C(104, 47, 0.62),
          C(104, 47, 0.64), focus(*ONON, 0.7), focus(*XQ, 0.8), focus(113, 41.5, 0.62), focus(*ZHONGDU, 0.92),
          focus(79, 44, 0.62), C(66, 40, 0.44), focus(*OTRAR, 1.0), focus(67, 41, 0.78), C(70, 42.5, 0.55),
          focus(66, 40.6, 0.95), focus(57, 38.5, 0.62), focus(68, 35, 0.7), focus(*INDUS, 0.95), C(50, 42, 0.5),
          focus(44, 46, 0.62), focus(*XQ, 0.72), focus(*XQ, 0.95), focus(*BURKHAN, 1.1), WIDE,
          C(62, 44, 0.33), C(100, 34, 0.4), WIDE, C(81, 44, 0.3), C(81, 44, 0.31)]
assert len(TARGET) == len(STARTS), (len(TARGET), len(STARTS))


def _keys():
    keys = [(0, TARGET[0])]
    for b in range(1, len(STARTS)):
        a, t = keys[-1][1], TARGET[b]
        s = STARTS[b]
        zmin = min(a[2], t[2])
        far = math.hypot(t[0] - a[0], t[1] - a[1]) * zmin > 2200
        if far:
            mid = ((a[0] + t[0]) / 2, (a[1] + t[1]) / 2, max(0.3, zmin * 0.55))
            keys += [(s - 4, a), (s + 14, mid), (s + 32, t)]
        else:
            keys += [(s - 2, a), (s + 20, t)]
    keys.append((DUR, (TARGET[-1][0], TARGET[-1][1], TARGET[-1][2] * 1.02)))
    return keys


KEYS = _keys()


def cam(f):
    for (f0, a), (f1, b) in zip(KEYS, KEYS[1:]):
        if f0 <= f <= f1:
            t = ease((f - f0) / max(1, f1 - f0))
            z = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * t)
            # move in "zoom-corrected" space so long pans don't swing
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z)
    return KEYS[-1][1]


def S(lon, lat, c, dx=0, dy=0):
    x, y = A.M(lon, lat)
    return ((x - c[0]) * c[2] + W / 2 + dx, (y - c[1]) * c[2] + H / 2 + dy)


def draw_map(cv, c, f):
    cx, cy, z = c
    L = int(min(3, max(0, math.floor(math.log2(1 / z) + 0.15))))
    sL = 0.5 ** L; Az = z / sL
    Mx = np.float32([[Az, 0, W / 2 - cx * z], [0, Az, H / 2 - cy * z]])
    g = cv2.warpAffine(MIPS[L], Mx, (W, H), flags=cv2.INTER_LINEAR, borderValue=255).astype(np.float32) / 255
    cv[:] = BOARD[None, None] * g[..., None] + INK[None, None] * (1 - g[..., None])
    # the Mongol homeland paints yellow, south -> north, on the word "Mongol"
    t0 = cue(0, "mongol", -4)
    if f >= t0:
        My = np.float32([[z * 2, 0, W / 2 - cx * z], [0, z * 2, H / 2 - cy * z]])
        a = cv2.warpAffine(YA, My, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
        if a.max() > 0:
            sh = cv2.warpAffine(YS, My, (W, H), flags=cv2.INTER_LINEAR, borderValue=1)
            p = min(1, (f - t0) / 16)
            if p < 1:
                y_lo = A.M(105, 41.5)[1]; y_hi = A.M(105, 52.2)[1]; thr = y_lo + (y_hi - y_lo) * p
                ys = (np.arange(H, dtype=np.float32) - H / 2) / z + cy
                a = a * np.clip((ys[:, None] - thr) / 40 + 0.5, 0, 1)
            a = (a * 0.9)[..., None]
            col = YEL[None, None] / 255 * sh[..., None]
            cv[:] = cv * (1 - a) + cv * col * a


# ------------------------------------------------------------------ elements
def E(kind, at, **k):
    k.update(kind=kind, at=int(at)); return k


def anchor(el, c):
    if "ll" in el: return S(*el["ll"], c, el.get("dx", 0), el.get("dy", 0))
    return el["x"], el["y"]


def bez_point(pts, t):
    sp = spline(pts, 30); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(sp, axis=0).T))])
    s = t * L[-1]; i = int(np.clip(np.searchsorted(L, s), 1, len(sp) - 1))
    k = (s - L[i - 1]) / max(1e-6, L[i] - L[i - 1]); p = sp[i - 1] + (sp[i] - sp[i - 1]) * k
    d = sp[i] - sp[i - 1]; return p, math.degrees(math.atan2(-d[1], d[0]))


def draw_el(el, cv, f, c):
    at = el["at"]
    if f < at or f >= el.get("until", 10 ** 9): return
    t = f - at; key = el["id"]
    bx, by, br = boil(key, f, el.get("boil", 1.3))
    k = el["kind"]
    if k in ("piece", "sheet", "fig", "clip"):
        x, y = anchor(el, c)
        if x < -500 or x > W + 500 or y < -500 or y > H + 500: return
        if k == "piece": img = P[el["name"]]["img"]
        elif k == "sheet": img = base.plain_sheet(el["w"], el["h"], el.get("seed", 3), el.get("color", "beige"))
        elif k == "clip": img = base.clipping(el["head"], el["dek"], el["body"], el.get("w", 400), el.get("seed", 4))
        else: img = base.fig_tag(el["text"], el.get("size", 24))
        sc = (slap(t) if el.get("slap", True) else 1.0) * el.get("scale", 1.0)
        place(cv, img, x + bx, y + by, el.get("ang", 0) + br, sc)
    elif k == "mover":
        pts = [S(lo, la, c) for lo, la in el["path"]]
        p = ease((f - at) / (el["end"] - at)); pos, ang = bez_point(pts, min(1, p))
        img = P[el["name"]]["img"]
        place(cv, img, pos[0] + bx, pos[1] + by, el.get("ang", 0) + math.sin(t / 3) * 4, slap(t))
    elif k == "title":
        x, y = anchor(el, c); n = int(t * el.get("cps", 1.0)) + 1
        draw_text(cv, el["text"], x, y, el.get("font", "serif"), el["size"], n=n, spacing=el.get("sp", 0), anchor=el.get("anchor", "lt"))
    elif k == "note":
        x, y = anchor(el, c); lines = el["text"].split("\n"); n = int(t * 1.3) + 1
        for i, l in enumerate(lines):
            draw_text(cv, l, x + bx * .5, y + i * el["size"] * 1.05 + by * .5, "marker", el["size"], n=n, ang=el.get("ang", 0))
            n -= len(l)
            if n <= 0: break
    elif k == "ink":
        dur = el.get("dur", 12); frac = min(1.0, (t + 1) / dur)
        if "path" in el:
            pts = [S(lo, la, c) for lo, la in el["path"]]
            st = [spline(pts, 30)]
            if el.get("arrow"): st = arrow_strokes(st[0], el.get("head", 26))
        elif "circle" in el:
            x, y = S(*el["circle"], c, el.get("dx", 0), el.get("dy", 0)); rx, ry = el["r"]
            st = [ellipse_pts(x, y, rx, ry, seed=el.get("seed", 1))]
        elif "cross" in el:
            x, y = S(*el["cross"], c); r = el.get("r", 22)
            st = [np.array([(x - r, y - r), (x + r, y + r)]), np.array([(x + r, y - r), (x - r, y + r)])]
        elif "splash" in el:
            x, y = anchor(el, c); st = []
            for a_ in (-150, -110, -70, -30):
                a = math.radians(a_); st.append(np.array([(x + math.cos(a) * 28, y + math.sin(a) * 22), (x + math.cos(a) * 52, y + math.sin(a) * 40)]))
        else:
            st = [spline(el["pts"], 20)]
        ink(cv, st, frac, f, weight=el.get("w", 5), key=key, color=el.get("color", INK), kind=el.get("style", "marker"), dashed=el.get("dashed", False))
    elif k == "ransom":
        x, y = anchor(el, c)
        ransom(cv, el["text"], x, y, el["size"], f, at, seed=el.get("seed", 3), every=el.get("every", 3))


def card(b, lines, until, h=None, note=None, fig=None):
    """Title card, top-left: a beige sheet with typed serif lines."""
    s = STARTS[b]
    h = h or (90 + len(lines) * 78 + (100 if note else 0))
    els = [E("sheet", s, x=330, y=40 + h / 2, w=560, h=h, seed=80 + b, ang=-1.2, until=until),
           E("fig", s + 2, x=110, y=72, text=fig or f"FIG. {b + 1:02d}", until=until)]
    for i, (text, at) in enumerate(lines):
        els.append(E("title", at, x=78, y=100 + i * 78, text=text, size=68, until=until))
    if note:
        els.append(E("note", note[1], x=90, y=100 + len(lines) * 78 + 4, text=note[0], size=74, ang=-3, until=until))
    return els


def U(b, extra=0):
    return (STARTS[b + 1] if b + 1 < len(STARTS) else DUR + 1) + extra


def tag(b, w, ll, text, dx=0, dy=70, off=2, size=24, until=None, nth=0):
    return E("fig", cue(b, w, off, nth), ll=ll, dx=dx, dy=dy, text=text, size=size, until=until or U(b))


def circ(b, w, ll, r=(46, 36), off=0, seed=3, until=None):
    return E("ink", cue(b, w, off), circle=ll, r=r, seed=seed, w=5, dur=10, until=until or U(b))


def cross(b, w, ll, off=-2, until=None, nth=0):
    return E("ink", cue(b, w, off, nth), cross=ll, r=22, w=7, dur=6, until=until or U(b))


def arrow(b, w, path, off=-4, dashed=False, dur=14, until=None):
    return E("ink", cue(b, w, off), path=path, arrow=True, dashed=dashed, w=5, dur=dur, until=until or U(b))


def piece(b, w, name, ll=None, dx=0, dy=0, x=None, y=None, ang=0, off=-2, until=None):
    k = dict(name=name, ang=ang, until=until or U(b))
    if ll: k.update(ll=ll, dx=dx, dy=dy)
    else: k.update(x=x, y=y)
    return E("piece", cue(b, w, off), **k)


def note(b, w, text, ll=None, dx=0, dy=0, x=None, y=None, size=64, ang=-4, off=2, until=None):
    k = dict(text=text, size=size, ang=ang, until=until or U(b))
    if ll: k.update(ll=ll, dx=dx, dy=dy)
    else: k.update(x=x, y=y)
    return E("note", cue(b, w, off), **k)


def cardw(b, l1, w1, l2=None, w2=None, note_=None):
    lines = [(l1, cue(b, w1, -4) if w1 else STARTS[b] + 4)]
    if l2: lines.append((l2, cue(b, w2, -4) if w2 else STARTS[b] + 10))
    return card(b, lines, U(b), note=note_)


def build():
    global MIPS, YA, YS
    base.build_pieces()
    for name, pic, sc, kw in [("khan_m", fg.khan("stern"), 0.5, {}), ("khan_sad_m", fg.khan("sad"), 0.46, {}),
                              ("father_m", fg.khan("sad"), 0.42, dict(seed=9)),
                              ("horse_m", fg.horse_rider(), 0.42, {}), ("horse_s", fg.horse_rider(), 0.3, {}),
                              ("camel_m", fg.camel(), 0.5, {}), ("cup_m", fg.teacup(), 0.5, {}), ("fish_m", fg.fish(), 0.5, {}),
                              ("treaty_m", fg.declaration(), 0.3, dict(ht=False, tint=CREAM)), ("quill_m", fg.quill(), 0.42, {})]:
        P[name] = base.piece_from(pic, sc, **kw)
    MIPS, YA, YS = atlas.build()
    els = []
    # ================= CHAPTER 1: THE OUTCAST
    els += cardw(0, "c. 1162:", "eleven", "a boy, Temujin.", "temujin")
    els += [E("ransom", cue(0, "eleven", -4), ll=(104, 45.2), text="c.1162", size=110, seed=5, every=4, until=U(0, 8)),
            circ(0, "onon", ONON), tag(0, "river", ONON, "ONON RIVER", dx=150, dy=-56, until=U(2))]
    els += cardw(1, "His father,", "father", "Yesugei.", "yesugei")
    els += [piece(1, "father", "father_m", ONON, dx=360, dy=40), tag(1, "minor", ONON, "YESUGEI, A MINOR CHIEF", dx=360, dy=290)]
    els += cardw(2, "Age nine:", "nine", "poisoned.", "poisoned")
    els += [tag(2, "tatars", TATAR, "TATARS", dx=0, dy=-60), arrow(2, "poisoned", [TATAR, (113.5, 49.6), (ONON[0] + 0.6, ONON[1] + 0.3)], dashed=True),
            piece(2, "meal", "cup_m", ONON, dx=-60, dy=150, ang=-6), note(2, "meal", "poison.", ll=ONON, dx=90, dy=230)]
    els += cardw(3, "Left", None, "behind.", "behind")
    els += [note(3, "left", "abandoned.", ll=ONON, dx=200, dy=110, size=70), piece(3, "fish", "fish_m", ONON, dx=-260, dy=150, ang=4),
            tag(3, "roots", ONON, "ROOTS AND FISH", dx=-260, dy=260)]
    els += cardw(4, "Captured.", "captured", "Escaped.", "escaped")
    els += [tag(4, "rival", TAYICHI, "TAYICHI'UD CLAN", dy=-56), cross(4, "captured", TAYICHI),
            arrow(4, "escaped", [(TAYICHI[0] - 0.4, TAYICHI[1] - 0.3), (110.2, 49.9), (ONON[0] + 0.3, ONON[1] + 0.2)], dashed=True),
            note(4, "escaped", "free.", ll=ONON, dx=160, dy=110)]
    els += cardw(5, "Borte,", "borte", "taken.", "took")
    els += [tag(5, "merkit", MERKIT, "MERKITS", dy=-56),
            arrow(5, "raiders", [MERKIT, (107.6, 50.4), (ONON[0] - 0.3, ONON[1] + 0.3)]), note(5, "borte", "!!", ll=ONON, dx=120, dy=90, size=90)]
    els += cardw(6, "Two allies.", "allies")
    els += [tag(6, "toghrul", KERAIT, "TOGHRUL, KHAN OF THE KERAITS", dx=60, dy=70), tag(6, "jamuka", ONON, "JAMUKHA, BLOOD BROTHER", dx=140, dy=-60),
            arrow(6, "back", [KERAIT, (105.5, 49.4), (MERKIT[0], MERKIT[1] - 0.4)]), arrow(6, "back", [ONON, (107.8, 50.4), (MERKIT[0] + 0.5, MERKIT[1] - 0.2)], off=2),
            note(6, "jamuka", "rescued.", ll=MERKIT, dx=220, dy=-20)]
    # ================= CHAPTER 2: THE UNIFIER
    els += cardw(7, "The steppe:", None, "divided.", "split")
    for i, (ll, nm) in enumerate([(TATAR, "TATARS"), (KERAIT, "KERAITS"), (MERKIT, "MERKITS"), (NAIMAN, "NAIMANS")]):
        els.append(E("fig", cue(7, "rival", -4) + i * 7, ll=ll, dy=-50, text=nm, size=26, until=U(7)))
    els += [note(7, "khan", "khan vs. khan.", x=1300, y=820)]
    els += cardw(8, "Jamukha", "jamuka", "turns on him.", "turned")
    els += [cross(8, "beat", DALAN), tag(8, "battle", DALAN, "DALAN BALJUT, c. 1187", dx=60, dy=70), note(8, "turned", "betrayed.", ll=DALAN, dx=260, dy=-60)]
    els += cardw(9, "The lost", None, "years.", "little")
    els += [E("ink", cue(9, "sources", -2), circle=(108, 48.3), r=(330, 200), seed=21, w=6, dur=12, until=U(9)),
            E("ransom", cue(9, "little", -4), ll=(108, 48.3), dx=420, dy=-120, text="?", size=150, seed=7, until=U(9))]
    els += cardw(10, "1202:", "twelve", "the Tatars.", "tatars")
    els += [arrow(10, "came", [ONON, (113, 49.6), (TATAR[0] - 0.6, TATAR[1] + 0.3)]), cross(10, "crushed", TATAR), tag(10, "tatars", TATAR, "TATARS, 1202", dy=70)]
    els += cardw(11, "1203:", "twelve", "Toghrul.", "toghrul")
    els += [cross(11, "defeated", KERAIT), tag(11, "toghrul", KERAIT, "KERAITS, 1203", dy=70), note(11, "ally", "ex-ally.", ll=KERAIT, dx=230, dy=-40)]
    els += cardw(12, "1204:", "twelve", "the Naimans.", "naimans")
    els += [arrow(12, "naimans", [ONON, (100, 50.2), (NAIMAN[0] + 0.6, NAIMAN[1] + 0.3)]), cross(12, "fell", NAIMAN), tag(12, "fell", NAIMAN, "NAIMANS, 1204", dy=70),
            tag(12, "executed", NAIMAN, "JAMUKHA: CAPTURED, EXECUTED", dx=40, dy=130)]
    els += cardw(13, "1206:", "twelve", "Genghis Khan.", "genghis")
    els += [E("ransom", cue(13, "twelve", -4), ll=(104, 45.2), text="1206", size=120, seed=5, every=4, until=U(13)),
            circ(13, "onon", ONON), piece(13, "named", "khan_m", ONON, dx=360, dy=40), tag(13, "khan", ONON, "TEMUJIN = GENGHIS KHAN", dx=360, dy=300)]
    els += cardw(14, "Units", None, "of ten.", "ten")
    els += [E("sheet", cue(14, "units", -6), x=1000, y=870, w=1660, h=210, seed=55, ang=1.0, until=U(14))]
    for i, (txt, w_, nth, x) in enumerate([("10", "ten", 0, 330), ("100", "hundred", 0, 640), ("1,000", "thousand", 0, 1040), ("10,000", "ten", 1, 1520)]):
        els.append(E("ransom", cue(14, w_, -2, nth), x=x, y=870, text=txt, size=76, seed=10 + i, every=2, until=U(14)))
    els += cardw(15, "Clans,", None, "mixed.", "mixed")
    for i, (a, b_) in enumerate([(TATAR, NAIMAN), (MERKIT, KERAIT), (NAIMAN, TATAR)]):
        mid = ((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2 + (2.5 if i % 2 else -2.5))
        els.append(E("ink", cue(15, "mixed", -4) + i * 5, path=[a, mid, b_], arrow=True, w=5, dur=14, until=U(15)))
    els += [note(15, "loyalties", "one army.", x=1330, y=840, size=74)]
    els += cardw(16, "A law code,", "law", "a script.", "script")
    els += [piece(16, "law", "treaty_m", ONON, dx=380, dy=60, ang=-4), tag(16, "code", ONON, "THE YASSA", dx=380, dy=260),
            piece(16, "scribes", "quill_m", ONON, dx=520, dy=150, ang=18), tag(16, "uyghur", ONON, "UYGHUR SCRIPT -> MONGOLIAN", dx=360, dy=320)]
    # ================= CHAPTER 3: THE CONQUEROR
    els += cardw(17, "1209:", "twelve", "Western Xia.", "western")
    els += [arrow(17, "target", [ONON, (106, 44), (XQ[0] + 0.3, XQ[1] + 0.6)]), circ(17, "xia", XQ), tag(17, "xia", XQ, "WESTERN XIA, 1209", dy=72),
            note(17, "submitted", "submits, 1210.", ll=XQ, dx=260, dy=-40)]
    els += cardw(18, "1211:", "twelve", "the Jin.", "jin")
    els += [arrow(18, "invaded", [ONON, (113, 45.5), (115.0, 41.8)], dashed=True), tag(18, "jin", (118, 43.0), "JIN DYNASTY", dy=-40),
            piece(18, "invaded", "horse_m", (113, 44.5), dx=-120, dy=40, ang=-4)]
    els += cardw(19, "1215:", "four", "Zhongdu falls.", "fell")
    els += [circ(19, "capital", ZHONGDU, r=(50, 38)), cross(19, "fell", ZHONGDU), tag(19, "fell", ZHONGDU, "ZHONGDU, 1215", dx=40, dy=78),
            tag(19, "beijing", ZHONGDU, "TODAY: BEIJING", dx=60, dy=140, size=30)]
    els += cardw(20, "1218:", "twelve", "Qara Khitai.", "kara")
    els += [arrow(20, "jebe", [NAIMAN, (83, 46.8), (BALAS[0] + 0.5, BALAS[1] + 0.4)]), cross(20, "took", BALAS), tag(20, "kara", BALAS, "QARA KHITAI, 1218", dy=70),
            tag(20, "jebe", NAIMAN, "GENERAL JEBE", dy=-56)]
    els += cardw(21, "A new", None, "neighbour.", "neighbour")
    els += [E("ink", cue(21, "khwarazmian", -4), circle=KHWAREZM, r=(330, 190), seed=23, w=6, dur=12, until=U(21)),
            tag(21, "empire", KHWAREZM, "KHWAREZMIAN EMPIRE", dy=-230, size=28)]
    els += cardw(22, "Otrar,", "otrar", "1218.", "otrar")
    els += [E("mover", cue(22, "sent", -2), end=cue(22, "caravan", 6), name="camel_m", path=[(76, 44.5), (72, 43.6), (OTRAR[0] + 1.4, OTRAR[1] + 0.2)], until=U(22)),
            circ(22, "otrar", OTRAR), cross(22, "killed", OTRAR), tag(22, "otrar", OTRAR, "OTRAR", dy=-60),
            note(22, "killed", "big mistake.", ll=OTRAR, dx=-40, dy=110, off=8)]
    els += cardw(23, "Envoys.", "envoys", "One executed.", "executed")
    els += [piece(23, "envoys", "treaty_m", x=1300, y=560, ang=-3), E("ink", cue(23, "executed", -2), cross=None, until=0),
            E("ink", cue(23, "executed", 0), pts=[(1180, 440), (1420, 690)], w=9, dur=6, until=U(23)), E("ink", cue(23, "executed", 2), pts=[(1420, 440), (1180, 690)], w=9, dur=6, until=U(23)),
            note(23, "justice", "an insult.", x=1480, y=760)]
    els += cardw(24, "1219:", "twelve", "invasion.", "invaded")
    for i, (a, b_) in enumerate([((80, 47), (OTRAR[0] + 0.6, OTRAR[1] + 0.4)), ((80, 44), (SAMK[0] + 0.8, SAMK[1] + 0.5)), ((79, 41.5), (BUKH[0] + 1.0, BUKH[1] + 0.2))]):
        els.append(E("ink", cue(24, "mongols", -4) + i * 6, path=[a, ((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2 + 1.2), b_], arrow=True, w=6, dur=14, until=U(24)))
    els += [piece(24, "invaded", "horse_m", (79, 45.5), dx=60, dy=-20)]
    els += cardw(25, "1220:", "twelve", "Bukhara. Samarkand.", "samarkand")
    els += [cross(25, "otrar", OTRAR, off=4), tag(25, "siege", OTRAR, "OTRAR", dy=-60), cross(25, "bukhara", BUKH), tag(25, "bukhara", BUKH, "BUKHARA, 1220", dx=-200, dy=70),
            cross(25, "samarkand", SAMK), tag(25, "samarkand", SAMK, "SAMARKAND, 1220", dx=200, dy=80)]
    els += cardw(26, "The Shah", "shah", "flees.", "fled")
    els += [arrow(26, "fled", [(SAMK[0] - 0.8, SAMK[1]), (60, 37.6), (ISLAND[0] + 1.0, ISLAND[1] + 0.3)], dashed=True, dur=20),
            circ(26, "island", ISLAND, r=(30, 24)), tag(26, "caspian", ISLAND, "DIES ON A CASPIAN ISLAND, 1220/21", dx=60, dy=70)]
    els += cardw(27, "Jalal al-Din:", "jalal", "the Indus.", "indus")
    els += [arrow(27, "fought", [(64.5, 37.2), (68.5, 34.8), (INDUS[0] - 0.5, INDUS[1] + 0.3)], dur=18), cross(27, "beaten", INDUS),
            tag(27, "indus", INDUS, "BATTLE OF THE INDUS, 1221", dx=60, dy=72)]
    els += cardw(28, "He swam", None, "for it.", "swimming")
    els += [E("ink", cue(28, "swimming", -2), ll=INDUS, splash=True, dx=0, dy=0, w=5, dur=8, until=U(28)),
            note(28, "swimming", "splash.", ll=INDUS, dx=150, dy=-60, size=74), piece(28, "escaped", "horse_s", INDUS, dx=170, dy=110, ang=8)]
    els += cardw(29, "The great", None, "raid.", "rode")
    raid = [(60, 37.5), (54, 36.6), (50, 36.8), (47.5, 39.2), (45.6, 42.3), (43.5, 44.8), (40.5, 46.6), (KALKA[0] + 0.6, KALKA[1] + 0.2)]
    els += [E("ink", cue(29, "rode", -4), path=raid, dashed=True, arrow=True, w=5, dur=U(29) - cue(29, "rode", -4), until=U(30)),
            E("mover", cue(29, "rode", -4), end=U(29), name="horse_s", path=raid, until=U(29)),
            tag(29, "jebe", (50, 36.8), "JEBE & SUBUTAI", dy=70)]
    els += cardw(30, "1223:", "twelve", "the Kalka.", "kalka")
    els += [cross(30, "beat", KALKA), tag(30, "kalka", KALKA, "KALKA RIVER, 1223", dx=130, dy=-70),
            arrow(30, "home", [(KALKA[0] + 1, KALKA[1] + 1), (46, 50.5), (55, 51.5)], dashed=True), note(30, "rus", "vs. the Rus.", ll=KALKA, dx=240, dy=90)]
    # ================= CHAPTER 4: THE LEGACY
    els += cardw(31, "Back to", None, "Western Xia.", "western")
    els += [arrow(31, "punish", [ONON, (106, 44), (XQ[0] + 0.3, XQ[1] + 0.6)]), tag(31, "xia", XQ, "WESTERN XIA", dy=72),
            note(31, "refused", "no troops?", ll=XQ, dx=260, dy=-50)]
    els += cardw(32, "August", "august", "1227.", "twelve")
    els += [circ(32, "died", XQ), piece(32, "died", "khan_sad_m", XQ, dx=330, dy=-60, ang=3), tag(32, "unclear", XQ, "DIED 1227, CAUSE UNCLEAR", dx=40, dy=80)]
    els += cardw(33, "The grave:", None, "lost.", "found")
    els += [E("ink", cue(33, "buried", -2), circle=BURKHAN, r=(170, 120), seed=19, w=6, dur=12, until=U(33)),
            E("ransom", cue(33, "never", -4), ll=BURKHAN, dx=290, dy=-10, text="?", size=170, seed=7, until=U(33)),
            tag(33, "found", BURKHAN, "BURKHAN KHALDUN? NOBODY KNOWS", dx=40, dy=170)]
    els += cardw(34, "His heirs", "grandsons", "kept going.", "kept")
    for i, (path_, w_, dest, txt, dx, dy, b_) in enumerate([
            ([ONON, (80, 56.5), (50, 54.0), (KIEV[0] + 1, KIEV[1] + 0.5)], "kiev", KIEV, "KIEV, 1240", 0, -60, 35),
            ([ONON, (85, 40.0), (60, 36.0), (BAGHDAD[0] + 1, BAGHDAD[1] + 0.4)], "baghdad", BAGHDAD, "BAGHDAD, 1258", 0, 60, 35),
            ([ONON, (110, 38.0), (114, 28.0), (YAMEN[0], YAMEN[1] + 0.8)], "song", YAMEN, "SONG FALLS, 1279", 120, 30, 36)]):
        els += [E("ink", cue(b_, w_, -6), path=path_, arrow=True, dashed=True, w=5, dur=14, until=DUR + 1),
                E("fig", cue(b_, w_, 4), ll=dest, dx=dx, dy=dy, text=txt, size=26, until=DUR + 1)]
    els += cardw(35, "Kiev.", "kiev", "Baghdad.", "baghdad")
    els += cardw(36, "Kublai", "kublai", "takes China.", "song")
    els += [tag(36, "kublai", (112, 34), "KUBLAI KHAN, A GRANDSON", dy=-60)]
    els += cardw(37, "By 1279:", "then")
    els += [E("sheet", cue(37, "twenty", -10), x=730, y=905, w=980, h=210, seed=55, ang=1.2, until=DUR + 1),
            E("ransom", cue(37, "twenty", -4), x=730, y=905, text="24,000,000 SQ KM", size=80, seed=4, every=2, until=DUR + 1),
            E("ink", cue(37, "kilometres", 6), pts=[(300, 975), (730, 969), (1160, 977)], w=24, color=YEL, style="highlight", dur=10, until=DUR + 1)]
    els += cardw(38, "A DNA", "study", "question.", "questioned")
    els += [note(38, "eight", "8% of men?", x=1350, y=260, size=80), note(38, "questioned", "...maybe not.", x=1400, y=380, size=60),
            tag(38, "study", (85, 52), "ZERJAL ET AL., 2003", dy=0)]
    els += cardw(39, "Bigger", "bigger", "than any.", "bigger")
    els += [E("sheet", cue(39, "no", -6), x=1420, y=230, w=860, h=230, seed=90, ang=-0.8),
            E("title", cue(39, "no", -2), x=1035, y=150, text="NO LAND EMPIRE IN ONE PIECE", size=38, font="serifb", cps=1.6),
            E("ransom", cue(39, "ever", -4), x=1420, y=262, text="EVER BIGGER.", size=72, seed=6, every=2)]
    els = [e for e in els if e.get("until", 1) > 0 and not (e["kind"] == "ink" and "path" not in e and "circle" not in e and "cross" not in e and "splash" not in e and not e.get("pts"))]
    for i, e in enumerate(els): e["id"] = ("m", i)
    for e in els:
        k, at = e["kind"], e["at"]
        if e.get("silent"): continue
        if k in ("piece", "clip") and e.get("slap", True): sfx("slap", at, 0.45)
        elif k in ("sheet", "fig"): sfx("slap", at, 0.35)
        elif k == "title": sfx("type", at, 0.45)
        elif k == "note": sfx("marker", at, 0.55)
        elif k == "ink": sfx("scribble" if e.get("style") == "highlight" else "marker", at, 0.35 if e.get("style") == "highlight" else 0.45)
        elif k == "mover": sfx("slide", at, 0.5)
        elif k == "ransom":
            for i, ch in enumerate(e["text"]):
                if ch not in " .,": sfx("slap", at + i * e.get("every", 3), 0.38)
    for (f0, a), (f1, b) in zip(KEYS, KEYS[1:]):
        if a != b and f1 - f0 < 40: sfx("slide", f0, 0.35)
    sfx("scribble", cue(0, "mongol", -4), 0.4)
    return els


ELS = []


def frame(f):
    global PAPER, SPECKS, ELS
    if PAPER is None:
        PAPER = make_paper(); SPECKS = [make_specks(s) for s in (1, 2, 3)]
    sf = (f // 2) * 2
    c = cam(sf)
    cv = np.empty((H, W, 3), np.float32)
    draw_map(cv, c, sf)
    for el in ELS: draw_el(el, cv, sf, c)
    cv *= PAPER[..., None]
    cv *= SPECKS[(f // 8) % 3][..., None] * 0.35 + 0.65
    return np.clip(cv, 0, 255).astype(np.uint8)


def setup():
    global ELS
    ELS = build()
