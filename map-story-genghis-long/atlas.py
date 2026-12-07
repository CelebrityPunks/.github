"""A big engraved map of Eurasia in the 1200s, centred on the steppe: the Black Sea on the left,
the Mongol homeland in the middle-right, the Pacific on the right. No modern borders (none existed
in this form); period names only. Coastlines: Natural Earth 1:50m (public domain), simplified."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import math, json
import numpy as np, cv2
from PIL import Image, ImageDraw
from lib import INK, BOARD, YEL, font

LON0, LON1, LAT0, LAT1 = -5.0, 180.0, 0.0, 78.0
COS = math.cos(math.radians(45))
K = 58.0                                              # px per degree latitude
MW = int(round((LON1 - LON0) * COS * K)); MH = int(round((LAT1 - LAT0) * K))
SEAM = (180 - LON0) * COS * K


def wrap(lon):
    return lon


def M(lon, lat):
    return ((wrap(lon) - LON0) * COS * K, (LAT1 - lat) * K)


CITIES = {"balasagun": (75.2, 42.75), "indus": (71.6, 33.4), "kiev": (30.52, 50.45), "baghdad": (44.37, 33.31),
          "yamen": (113.1, 22.4), "onon": (108.9, 48.9), "zhongdu": (116.4, 39.9), "otrar": (68.3, 42.85), "bukhara": (64.42, 39.77),
          "samarkand": (66.97, 39.65), "kalka": (37.7, 47.4), "xingqing": (106.27, 38.47)}


def _rings(holes=False):
    land = json.load(open(os.path.join(HERE, "geo/ne_50m_land.geojson")))
    out = []
    for ft in land["features"]:
        g = ft["geometry"]; polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            for ring in (poly[1:] if holes else poly[:1]):
                ring = np.array(ring, np.float64)
                if ring[:, 1].max() < LAT0 - 5 or ring[:, 0].max() < LON0 - 20: continue
                x = (ring[:, 0] - LON0) * COS * K; y = (LAT1 - ring[:, 1]) * K
                if x.max() < -50 or x.min() > MW + 50: continue
                out.append(np.stack([x, y], 1))
    return out


def _lakes():
    """Large inland water (Caspian, Aral, Baikal, Balkhash) carved out of the land."""
    lk = json.load(open(os.path.join(HERE, "geo/ne_50m_lakes.geojson")))
    out = []
    for ft in lk["features"]:
        if (ft["properties"].get("scalerank") or 9) > 1: continue
        g = ft["geometry"]; polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            ring = np.array(poly[0], np.float64)
            if ring[:, 0].min() < LON0 or ring[:, 0].max() > LON1: continue
            out.append(np.stack([(ring[:, 0] - LON0) * COS * K, (LAT1 - ring[:, 1]) * K], 1))
    return out


def _homeland():
    """Featured region: the Mongol homeland, approximated by the outline of present-day Mongolia."""
    c = json.load(open(os.path.join(HERE, "geo/ne_50m_admin_0_countries.geojson")))
    g = [f for f in c["features"] if f["properties"]["ADMIN"] == "Mongolia"][0]["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    return [np.stack([(np.array(p[0])[:, 0] - LON0) * COS * K, (LAT1 - np.array(p[0])[:, 1]) * K], 1) for p in polys]


def build(cache=None):
    cache = cache or os.path.join(HERE, "atlas_cache")
    os.makedirs(cache, exist_ok=True)
    f0 = f"{cache}/map0.png"
    if os.path.exists(f0):
        return load(cache)
    w, h = MW, MH
    rings = _rings(); hl = _rings(True); lakes = _lakes()
    land = Image.new("L", (w, h), 0); d = ImageDraw.Draw(land)
    for r in rings: d.polygon([tuple(p) for p in r], fill=255)
    for r in hl + lakes: d.polygon([tuple(p) for p in r], fill=0)
    land = np.asarray(land) > 127
    al = Image.new("L", (w, h), 0); d = ImageDraw.Draw(al)
    for r in _homeland(): d.polygon([tuple(p) for p in r], fill=255)
    col = (np.asarray(al) > 127) & land
    inkm = np.zeros((h, w), np.float32)
    dist = cv2.distanceTransform((~land).astype(np.uint8), cv2.DIST_L2, 5)
    for d0, wd in [(8, 2.2), (19, 1.8), (32, 1.5), (48, 1.3)]:
        inkm = np.maximum(inkm, np.clip(1 - np.abs(dist - d0) / wd, 0, 1) * 0.85)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wav = np.abs(((yy + 4 * np.sin(xx / 46)) % 22) - 11) < 1.1
    inkm = np.maximum(inkm, wav * (dist > 64) * 0.42); del wav, dist
    h1 = np.abs(((xx + yy) % 13) - 6.5) < 1.2
    inkm = np.maximum(inkm, col * h1 * 0.7); del h1
    h2 = np.abs(((xx - yy) % 13) - 6.5) < 1.1
    inkm = np.maximum(inkm, col * h2 * 0.45); del h2
    inkm = np.maximum(inkm, (land & ~col) * (np.abs(((xx + yy * 0.3) % 22) - 11) < 1.0) * 0.38)
    del xx, yy
    im = Image.fromarray((inkm * 255).astype(np.uint8)); del inkm
    d = ImageDraw.Draw(im)

    def dash(q, wd, on_len=22, period=40):
        res = np.asarray(q, np.float64); seg = np.hypot(*np.diff(res, axis=0).T); L = np.concatenate([[0], np.cumsum(seg)])
        s = np.arange(0, L[-1], 2.0); px, py = np.interp(s, L, res[:, 0]), np.interp(s, L, res[:, 1]); on = (s % period) < on_len
        for i in range(1, len(s)):
            if on[i]: d.line([(px[i - 1], py[i - 1]), (px[i], py[i])], fill=255, width=wd)
    for lon in range(0, 181, 10): dash([M(lon, LAT0), M(lon, LAT1)], 2)
    for lat in range(10, 71, 10): dash([(0, M(0, lat)[1]), (w, M(0, lat)[1])], 2)
    for r in rings + hl + lakes:
        if len(r) < 4: continue
        q = np.vstack([r, r[:1]]); wd = 6 if np.ptp(r[:, 0]) > 60 else 4
        seam = np.abs(q[:, 0] - SEAM) < 1.0
        cut = seam[:-1] & seam[1:]
        run = [tuple(q[0])]
        for i in range(len(q) - 1):
            if cut[i]:
                if len(run) > 1: d.line(run, fill=255, width=wd, joint="curve")
                run = [tuple(q[i + 1])]
            else: run.append(tuple(q[i + 1]))
        if len(run) > 1: d.line(run, fill=255, width=wd, joint="curve")
    for c in CITIES.values():
        x, y = M(*c); d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=255)
    # compass rose in the Indian Ocean
    cx, cy = M(60, 9); R = 150
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=255, width=4); d.ellipse([cx - R * .8, cy - R * .8, cx + R * .8, cy + R * .8], outline=255, width=2)
    for k in range(8):
        a = k * math.pi / 4 - math.pi / 2; rr = R * (1.3 if k % 2 == 0 else 0.8)
        tip = (cx + math.cos(a) * rr, cy + math.sin(a) * rr)
        l = (cx + math.cos(a + 0.35) * R * .2, cy + math.sin(a + 0.35) * R * .2); r_ = (cx + math.cos(a - 0.35) * R * .2, cy + math.sin(a - 0.35) * R * .2)
        d.polygon([tip, l, (cx, cy)], fill=255); d.line([tip, r_, (cx, cy)], fill=255, width=3)

    def label(text, lon, lat, fname, size, sp):
        f = font(fname, size); x, y = M(lon, lat)
        tw = sum(f.getlength(c) for c in text) + sp * (len(text) - 1); x -= tw / 2
        for c in text:
            d.text((x, y), c, font=f, fill=235); x += f.getlength(c) + sp
    # period names, c. 1200
    label("PACIFIC  OCEAN", 158, 30, "italic", 110, 22)
    label("INDIAN  OCEAN", 84, 4, "italic", 100, 20)
    label("CASPIAN  SEA", 51, 37.6, "italic", 40, 8)
    label("BLACK  SEA", 34.5, 42.4, "italic", 40, 8)
    label("MONGOL  STEPPE", 103, 44.3, "serif", 60, 14)
    label("TATARS", 117.8, 49.6, "serif", 40, 10)
    label("KERAITS", 102.5, 47.4, "serif", 40, 10)
    label("MERKITS", 104.5, 52.6, "serif", 40, 10)
    label("NAIMANS", 90.5, 49.2, "serif", 40, 10)
    label("QARA  KHITAI", 79, 45.6, "serif", 40, 10)
    label("JIN", 122, 44.5, "serif", 64, 16)
    label("SONG", 114, 28, "serif", 64, 16)
    label("WESTERN  XIA", 100, 41.6, "serif", 44, 10)
    label("KHWAREZMIAN  EMPIRE", 61, 34.0, "serif", 52, 12)
    label("RUS'  PRINCIPALITIES", 37, 56.5, "serif", 52, 12)
    label("SIBERIA", 95, 63, "serif", 110, 30)
    a = np.asarray(im, np.float32) / 255
    gray = (255 - a * 230).astype(np.uint8)
    cv2.imwrite(f0, gray)
    cm = cv2.resize(col.astype(np.uint8) * 255, (w // 2, h // 2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    r = np.random.default_rng(5)
    st = cv2.blur(r.normal(0, 1, cm.shape).astype(np.float32), (61, 3)); st /= st.std()
    rough = cv2.GaussianBlur(r.normal(0, 1, cm.shape).astype(np.float32), (0, 0), 4)
    am = np.clip(cv2.GaussianBlur(cm, (0, 0), 1.5) * 1.2 + rough * 0.25 - 0.1, 0, 1)
    am *= 1 - 0.35 * (cv2.GaussianBlur(r.normal(0, 1, cm.shape).astype(np.float32), (0, 0), 1.0) > 0.7)
    shade = np.clip(1 + 0.05 * st, 0.85, 1.1)
    np.save(f"{cache}/yel_a.npy", am.astype(np.float16)); np.save(f"{cache}/yel_s.npy", shade.astype(np.float16))
    return load(cache)


def load(cache=None):
    cache = cache or os.path.join(HERE, "atlas_cache")
    g0 = cv2.imread(f"{cache}/map0.png", cv2.IMREAD_GRAYSCALE)
    mips = [g0]
    for _ in range(3): mips.append(cv2.resize(mips[-1], (mips[-1].shape[1] // 2, mips[-1].shape[0] // 2), interpolation=cv2.INTER_AREA))
    ya = np.load(f"{cache}/yel_a.npy").astype(np.float32); ys = np.load(f"{cache}/yel_s.npy").astype(np.float32)
    return mips, ya, ys


if __name__ == "__main__":
    import time; t = time.time()
    mips, _, _ = build(); print(MW, MH, time.time() - t)
    cv2.imwrite(os.path.join(HERE, "out_atlas_preview.png"), mips[3])
