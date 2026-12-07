"""Genghis Khan - map animation. One engraved Eurasia map, a keyframed camera, collage pieces pinned to places."""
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
KIEV = (30.52, 50.45); BAGHDAD = (44.37, 33.31); HANGZHOU = (120.16, 30.27)


# ------------------------------------------------------------------ camera
def C(lon, lat, z):
    x, y = A.M(lon, lat); return (x, y, z)


HOME0 = C(103.5, 46.4, 0.58); HOME = C(104, 46.8, 0.7)
WIDE = C(81, 44, 0.285); WIDE2 = C(81, 44, 0.3)
CHINA = C(110.5, 42.2, 0.95); MIDC = C(92, 44, 0.42)
OTR = C(64.5, 42.6, 1.05); BUK = C(62.5, 40.6, 1.12)
RAID = C(47, 44.2, 0.56); XIA = C(102.5, 40.4, 0.95); MIDX = C(75, 44, 0.36)
GRAVE = C(105.5, 48.0, 1.2)

KEYS = [(0, HOME0), (STARTS[1], HOME), (STARTS[2] + 4, HOME), (STARTS[2] + 30, WIDE), (STARTS[3], WIDE),
        (STARTS[3] + 24, CHINA), (STARTS[4], CHINA), (STARTS[4] + 12, MIDC), (STARTS[4] + 30, OTR), (STARTS[5], OTR),
        (STARTS[5] + 18, BUK), (STARTS[6], BUK), (STARTS[6] + 24, RAID), (STARTS[7], RAID), (STARTS[7] + 14, MIDX),
        (STARTS[7] + 34, XIA), (STARTS[8], XIA), (STARTS[8] + 20, GRAVE), (STARTS[9], GRAVE), (STARTS[9] + 30, WIDE),
        (DUR, WIDE2)]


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


def build():
    global MIPS, YA, YS
    base.build_pieces()
    for name, pic, sc, kw in [("khan_m", fg.khan("stern"), 0.56, {}), ("khan_sad_m", fg.khan("sad"), 0.46, {}),
                              ("horse_m", fg.horse_rider(), 0.42, {}), ("horse_s", fg.horse_rider(), 0.3, {}),
                              ("camel_m", fg.camel(), 0.6, {}), ("bag_m", fg.money_bag(False), 0.42, {}),
                              ("coin_m", fg.coin(), 0.45, {})]:
        P[name] = base.piece_from(pic, sc, **kw)
    MIPS, YA, YS = atlas.build()
    els = []
    # ---- beat 1: 1206, the clans choose one ruler
    e1 = STARTS[1]
    els += card(0, [("The steppe,", 4), ("1206.", cue(0, "twelve", -4))], e1)
    els += [
        E("ransom", cue(0, "twelve", -4), ll=(104, 44.0), text="1206", size=130, seed=5, every=4, until=e1 + 8),
        E("ink", cue(0, "onon", 2), circle=ONON, r=(44, 34), seed=3, w=5, dur=10, until=STARTS[2]),
        E("fig", cue(0, "river", 0), ll=ONON, dx=150, dy=-56, text="ONON RIVER", size=24, until=STARTS[2]),
        E("ink", cue(0, "mongol", 16), pts=[(72, 250), (300, 245), (330, 252)], w=30, color=YEL, style="highlight", dur=8, until=e1),
        E("note", cue(0, "ruler", 0), ll=ONON, dx=240, dy=120, text="one ruler.", size=70, ang=-5, until=e1),
    ]
    # ---- beat 2: Temujin -> Genghis Khan
    e2 = STARTS[2]; s2 = STARTS[1]
    els += card(1, [("Temujin", cue(1, "temujin", -4)), ("= Genghis Khan.", cue(1, "genghis", -4))], e2)
    els += [
        E("piece", cue(1, "name", -2), name="khan_m", ll=ONON, dx=380, dy=30, ang=-3, until=STARTS[2] + 10),
        E("fig", cue(1, "temujin", 2), ll=ONON, dx=380, dy=300, text="TEMUJIN, BORN c. 1162", size=24, until=STARTS[2] + 10),
        E("note", cue(1, "khan", -2), ll=ONON, dx=-260, dy=190, text="\"universal\nruler\"?", size=58, ang=-4, until=e2),
        E("ink", cue(1, "genghis", 6), pts=[(72, 252), (420, 246), (480, 254)], w=30, color=YEL, style="highlight", dur=8, until=e2),
    ]
    # ---- beat 3: 17 years later, 5,000 km west
    e3 = STARTS[3]; s3 = STARTS[2]
    arc = [ONON, (95, 53.5), (75, 55.0), (58, 53.0), (45, 50.0), (KALKA[0] + 1.2, KALKA[1] + 0.6)]
    els += card(2, [("17 years later:", s3 + 6), ("the far west.", cue(2, "west", -6))], e3)
    els += [
        E("ink", cue(2, "riders", -2), path=arc, dashed=True, w=5, dur=cue(2, "west", 2) - cue(2, "riders", -2), arrow=True, until=e3),
        E("fig", cue(2, "five", -2), ll=(75, 55.0), dy=-50, text="c. 5,100 KM", size=26, until=e3),
        E("ink", cue(2, "west", 2), cross=KALKA, r=20, w=7, dur=6, until=e3),
        E("note", cue(2, "west", 8), ll=(58, 53.0), dx=-60, dy=70, text="a long ride.", size=64, ang=3, until=e3),
    ]
    # ---- beat 4: northern China, 1215, Zhongdu falls (today Beijing)
    e4 = STARTS[4]; s4 = STARTS[3]
    ride = [ONON, (112, 46.5), (114.5, 43.0), (ZHONGDU[0] - 0.4, ZHONGDU[1] + 0.9)]
    els += card(3, [("First:", s4 + 6), ("northern China.", cue(3, "northern", -4))], e4)
    els += [
        E("ink", s4 + 20, path=ride, arrow=True, w=5, dur=18, until=e4),
        E("mover", s4 + 20, end=s4 + 46, name="horse_m", path=ride, until=cue(3, "capital", 0)),
        E("ink", cue(3, "capital", 0), circle=ZHONGDU, r=(50, 38), seed=11, w=5, dur=10, until=e4),
        E("fig", cue(3, "twelve", -2), ll=ZHONGDU, dx=40, dy=78, text="ZHONGDU, JIN CAPITAL, 1215", size=24, until=e4),
        E("ink", cue(3, "fell", -2), cross=ZHONGDU, r=24, w=7, dur=6, until=e4),
        E("fig", cue(3, "beijing", -4), ll=ZHONGDU, dx=60, dy=150, text="TODAY: BEIJING", size=30, until=e4),
        E("piece", cue(3, "fell", 2), name="horse_s", ll=ZHONGDU, dx=-300, dy=170, ang=4, until=e4),
    ]
    # ---- beat 5: Otrar, the caravan
    e5 = STARTS[5]; s5 = STARTS[4]
    els += card(4, [("Otrar,", cue(4, "otrar", -4)), ("1218.", cue(4, "otrar", 4))], e5, h=330, note=("big mistake.", cue(4, "merchants", 0)))
    els += [
        E("ink", cue(4, "otrar", 0), circle=OTRAR, r=(46, 36), seed=13, w=5, dur=10, until=e5),
        E("fig", cue(4, "otrar", 4), ll=OTRAR, dx=0, dy=-70, text="OTRAR", size=24, until=STARTS[6]),
        E("piece", cue(4, "caravan", -4), name="camel_m", ll=OTRAR, dx=330, dy=120, ang=-3, until=e5),
        E("piece", cue(4, "merchants", -4), name="bag_m", ll=OTRAR, dx=560, dy=170, ang=8, until=e5),
        E("ink", cue(4, "killed", -2), cross=OTRAR, r=22, w=7, dur=6, until=e5),
        E("fig", cue(4, "merchants", 2), ll=OTRAR, dx=420, dy=290, text="A MONGOL TRADE CARAVAN", size=24, until=e5),
    ]
    # ---- beat 6: war; Bukhara and Samarkand fall, 1220
    e6 = STARTS[6]; s6 = STARTS[5]
    els += card(5, [("Answer:", s6 + 6), ("war.", cue(5, "war", -4))], e6)
    for (place_, word, dx, dy, txt) in [(BUKH, "bukhara", -230, 70, "BUKHARA 1220"), (SAMK, "samarkand", 190, 80, "SAMARKAND 1220")]:
        els += [E("ink", cue(5, word, -10), path=[(OTRAR[0] + 0.3, OTRAR[1] - 0.6), ((OTRAR[0] + place_[0]) / 2 + 0.5, (OTRAR[1] + place_[1]) / 2 + 0.4),
                                                    (place_[0] + 0.4, place_[1] + 0.5)], arrow=True, w=5, dur=12, until=e6),
                E("ink", cue(5, word, 2), cross=place_, r=20, w=7, dur=6, until=e6),
                E("fig", cue(5, word, 6), ll=place_, dx=dx, dy=dy, text=txt, size=24, until=e6)]
    els += [E("piece", cue(5, "war", -2), name="horse_m", ll=OTRAR, dx=330, dy=-30, ang=-4, until=e6)]
    # ---- beat 7: around the Caspian to the Kalka, 1223
    e7 = STARTS[7]; s7 = STARTS[6]
    raid = [(SAMK[0] - 0.5, SAMK[1] - 0.3), (58, 37.0), (51, 36.6), (47.5, 39.2), (45.6, 42.3), (43.5, 44.8), (40.5, 46.6), (KALKA[0] + 0.6, KALKA[1] + 0.2)]
    els += card(6, [("Around the", s7 + 6), ("Caspian.", cue(6, "caspian", -4))], e7)
    els += [
        E("ink", cue(6, "rode", -4), path=raid, dashed=True, arrow=True, w=5, dur=cue(6, "kalka", 0) - cue(6, "rode", -4), until=e7),
        E("mover", cue(6, "rode", -4), end=cue(6, "kalka", -2), name="horse_s", path=raid, until=cue(6, "kalka", 4)),
        E("ink", cue(6, "kalka", 0), cross=KALKA, r=22, w=7, dur=6, until=e7),
        E("fig", cue(6, "kalka", 4), ll=KALKA, dx=130, dy=-70, text="KALKA RIVER 1223", size=26, until=e7),
        E("note", cue(6, "rus", -2), ll=KALKA, dx=240, dy=90, text="vs. the Rus.", size=62, ang=-4, until=e7),
    ]
    # ---- beat 8: died 1227, Western Xia
    e8 = STARTS[8]; s8 = STARTS[7]
    els += card(7, [("1227:", cue(7, "twelve", -4)), ("the last war.", cue(7, "war", -4))], e8)
    els += [
        E("ink", cue(7, "died", -2), circle=XQ, r=(46, 36), seed=17, w=5, dur=10, until=e8),
        E("fig", cue(7, "western", -4), ll=XQ, dx=40, dy=80, text="WESTERN XIA 1227", size=26, until=e8),
        E("piece", cue(7, "died", 2), name="khan_sad_m", ll=XQ, dx=330, dy=-60, ang=3, until=e8),
    ]
    # ---- beat 9: grave never found
    e9 = STARTS[9]; s9 = STARTS[8]
    els += card(8, [("The grave:", s9 + 4)], e9, h=320, note=("still lost.", cue(8, "found", -2)))
    els += [
        E("ink", cue(8, "grave", -2), circle=BURKHAN, r=(170, 120), seed=19, w=6, dur=12, until=e9),
        E("ransom", cue(8, "never", -4), ll=BURKHAN, dx=280, dy=-10, text="?", size=170, seed=7, every=3, until=e9),
        E("fig", cue(8, "found", 0), ll=BURKHAN, dx=40, dy=170, text="BURKHAN KHALDUN? NOBODY KNOWS", size=24, until=e9),
    ]
    # ---- beat 10: grandsons kept going; by 1279 ~24 million sq km
    e10 = STARTS[10]; s10 = STARTS[9]
    els += card(9, [("His grandsons", s10 + 6), ("kept going.", cue(9, "kept", -4))], DUR + 1)
    for i, (dest, path_, txt, dx, dy) in enumerate([
            (KIEV, [ONON, (80, 56.5), (50, 54.0), (KIEV[0] + 1, KIEV[1] + 0.5)], "KIEV 1240", 0, -60),
            (BAGHDAD, [ONON, (85, 40.0), (60, 36.0), (BAGHDAD[0] + 1, BAGHDAD[1] + 0.4)], "BAGHDAD 1258", 0, -50),
            (HANGZHOU, [ONON, (115, 42.0), (119, 35.0), (HANGZHOU[0], HANGZHOU[1] + 0.8)], "SONG FALLS 1279", 120, 30)]):
        at = cue(9, "going", -6) + i * 8
        els += [E("ink", at, path=path_, arrow=True, dashed=True, w=5, dur=14),
                E("fig", at + 10, ll=dest, dx=dx, dy=dy, text=txt, size=26)]
    els += [
        E("sheet", cue(9, "twenty", -10), x=730, y=905, w=980, h=210, seed=55, ang=1.2),
        E("ransom", cue(9, "twenty", -4), x=730, y=905, text="24,000,000 SQ KM", size=80, seed=4, every=2),
        E("ink", cue(9, "kilometres", 6), pts=[(300, 975), (730, 969), (1160, 977)], w=24, color=YEL, style="highlight", dur=10),
    ]
    # ---- beat 11: no connected land empire has ever been bigger
    s11 = STARTS[10]
    els += [
        E("sheet", cue(10, "no", -6), x=1420, y=230, w=860, h=230, seed=90, ang=-0.8),
        E("title", cue(10, "no", -2), x=1035, y=150, text="NO LAND EMPIRE IN ONE PIECE", size=38, font="serifb", cps=1.6),
        E("ransom", cue(10, "ever", -4), x=1420, y=262, text="EVER BIGGER.", size=72, seed=6, every=2),
    ]
    els = [e for e in els if e.get("until", 1) > 0]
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
