#!/usr/bin/env python3
"""60-second match-cut video: public-domain shapes that spell a message.

Every image is rotated/scaled/translated so its letter-shaped part sits in the same
"letter box" at the centre of the frame, so each cut reads as one continuous letter
turning into the next object. Cuts land on the beat. The message builds at the bottom.

Usage: python3 render.py [out.mp4]   (images from fetch_hires.py, shots in shots.py)
"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from shots import AS_PHOTO, MESSAGE, SHOTS

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
BPM = 78
BEAT = 60.0 / BPM
TOTAL = 60.0
BOX_CX, BOX_CY, BOX_H, BOX_W = 960, 535, 640, 760
BG = (10, 10, 10)
SR = 48000
FONTS = os.path.join(os.path.dirname(HERE), "anti-ai-channel", "brand", "fonts")
INTER = "/usr/share/fonts/opentype/inter/Inter-Light.otf"
_fc = {}


def font(path, size):
    if (path, size) not in _fc:
        _fc[(path, size)] = ImageFont.truetype(path, size)
    return _fc[(path, size)]


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ prepare shots
def auto_box(img):
    """Object bounding box on a plain museum backdrop: pixels that differ from the corner colour."""
    small = img.convert("RGB").resize((400, int(400 * img.height / img.width)))
    a = np.asarray(small, np.float32)
    corners = np.concatenate([a[:8, :8].reshape(-1, 3), a[:8, -8:].reshape(-1, 3),
                              a[-8:, :8].reshape(-1, 3), a[-8:, -8:].reshape(-1, 3)])
    bg = np.median(corners, 0)
    diff = np.abs(a - bg).sum(2)
    m = Image.fromarray(((diff > 38) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(
        ImageFilter.MaxFilter(5))
    ys, xs = np.nonzero(np.asarray(m))
    if len(xs) < 50:
        return (0, 0, 1, 1)
    # trim 0.5% outliers (dust, shadows, labels)
    x0, x1 = np.percentile(xs, [0.5, 99.5])
    y0, y1 = np.percentile(ys, [0.5, 99.5])
    return (x0 / small.width, y0 / small.height, x1 / small.width, y1 / small.height)


def object_mask(img):
    """Soft mask of the object against its plain backdrop (corner colour)."""
    a = np.asarray(img, np.float32)
    corners = np.concatenate([a[:12, :12].reshape(-1, 3), a[:12, -12:].reshape(-1, 3),
                              a[-12:, :12].reshape(-1, 3), a[-12:, -12:].reshape(-1, 3)])
    bg = np.median(corners, 0)
    diff = np.abs(a - bg).sum(2)
    m = Image.fromarray(np.clip((diff - 22) * 6, 0, 255).astype(np.uint8))
    k = max(3, (min(img.size) // 300) | 1)
    m = m.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MinFilter(k))
    return m.filter(ImageFilter.GaussianBlur(k * 0.6))


def prepare():
    shots = []
    for letter, key, rot, box in SHOTS:
        if key is None:
            shots.append({"letter": letter, "gap": True})
            continue
        img = Image.open(os.path.join(HERE, "hires", key + ".jpg")).convert("RGB")
        if rot:
            img = img.rotate(rot, expand=True, resample=Image.BICUBIC, fillcolor=img.getpixel((2, 2)))
        if max(img.size) > 3000:
            img.thumbnail((3000, 3000), Image.LANCZOS)
        photo = key in AS_PHOTO
        if box and not photo:
            # tighten: find the object inside the given region
            region = img.crop((int(box[0] * img.width), int(box[1] * img.height),
                               int(box[2] * img.width), int(box[3] * img.height)))
            r = auto_box(region)
            b = (box[0] + r[0] * (box[2] - box[0]), box[1] + r[1] * (box[3] - box[1]),
                 box[0] + r[2] * (box[2] - box[0]), box[1] + r[3] * (box[3] - box[1]))
        else:
            b = box or auto_box(img)
        bx0, by0, bx1, by1 = b[0] * img.width, b[1] * img.height, b[2] * img.width, b[3] * img.height
        bw, bh = bx1 - bx0, by1 - by0
        s = min(BOX_H / bh, BOX_W / bw)
        meta = json.load(open(os.path.join(HERE, "hires", key + ".json")))
        border = np.concatenate([np.asarray(img)[:, :max(2, img.width // 40)].reshape(-1, 3),
                                 np.asarray(img)[:, -max(2, img.width // 40):].reshape(-1, 3)])
        bgcol = tuple(int(v) for v in np.median(border, 0))
        mask = Image.new("L", img.size, 255) if (box and not photo) else None
        if mask is not None:
            # keep only the chosen region (e.g. one boot of a pair, one cross of two)
            keep = Image.new("L", img.size, 0)
            ImageDraw.Draw(keep).rectangle([b[0] * img.width - 20, b[1] * img.height - 20,
                                            b[2] * img.width + 20, b[3] * img.height + 20], fill=255)
            mask = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(keep.filter(ImageFilter.GaussianBlur(12)))))
        shots.append({"letter": letter, "key": key, "img": img, "mask": mask, "scale": s, "bg": bgcol,
                      "center": ((bx0 + bx1) / 2, (by0 + by1) / 2), "meta": meta})
    return shots


def timeline(shots):
    """Two beats per shot; a letter with only one image holds for four beats; gaps get one beat."""
    counts = {}
    seq, li = [], -1
    for sh in shots:
        if sh.get("gap"):
            continue
    letters = []
    for sh in shots:
        if not sh.get("gap") and (not letters or letters[-1][0] != sh["letter"] or letters[-1][2]):
            pass
    out, t = [], 2 * BEAT                      # 2-beat intro
    i = 0
    while i < len(shots):
        sh = shots[i]
        if sh.get("gap"):
            out.append((t, t + BEAT, sh))
            t += BEAT
            i += 1
            continue
        j = i
        while j + 1 < len(shots) and not shots[j + 1].get("gap") and shots[j + 1]["letter"] == sh["letter"] \
                and (j + 1 - i) < 2:
            j += 1
        group = shots[i:j + 1]
        beats = 2 if len(group) > 1 else 4
        for g in group:
            g["letter_index"] = len([x for x in out if not x[2].get("gap") and x[2].get("first")])
        group[0]["first"] = True
        for g in group:
            out.append((t, t + beats * BEAT, g))
            t += beats * BEAT
        i = j + 1
    return out, t


SHOTS_P = None
TL = None
END_SHOTS = None
OUTRO_START = None


def letters_shown(t):
    """How many message characters are revealed at time t (spaces/commas ride along with letters)."""
    k = sum(1 for (a, b, sh) in TL if a <= t and sh.get("first") and not sh.get("gap"))
    n = 0
    for ch in MESSAGE:
        if ch in " ,":
            if k == 0 and n > 0:
                break
            n += 1
            continue
        if k == 0:
            break
        k -= 1
        n += 1
    while n > 0 and MESSAGE[n - 1] in " ,":
        n -= 1
    return n


def draw_shot(canvas, sh, lt, dur):
    img, s = sh["img"], sh["scale"] * (1.0 + 0.035 * lt / dur)      # slow push-in, centre locked
    cx, cy = sh["center"]
    nw, nh = int(img.width * s), int(img.height * s)
    ox, oy = int(BOX_CX - cx * s), int(BOX_CY - cy * s)
    # only resample the visible part
    x0, y0 = max(0, -ox), max(0, -oy)
    x1, y1 = min(nw, W - ox), min(nh, H - oy)
    if x1 <= x0 or y1 <= y0:
        return
    src = img.crop((x0 / s, y0 / s, x1 / s, y1 / s)).resize((x1 - x0, y1 - y0), Image.BICUBIC)
    # feather the photo's own edges into the black frame
    mask = Image.new("L", src.size, 0)
    md = ImageDraw.Draw(mask)
    f = 36
    md.rectangle([f if x0 == 0 else 0, f if y0 == 0 else 0,
                  src.width - (f if x1 == nw else 0), src.height - (f if y1 == nh else 0)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(f / 2))
    if sh.get("mask") is not None:
        om = sh["mask"].crop((x0 / s, y0 / s, x1 / s, y1 / s)).resize(src.size, Image.BILINEAR)
        mask = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(om)))
    canvas.paste(src, (ox + x0, oy + y0), mask)


def draw_message(d, t, alpha=1.0):
    n = letters_shown(t)
    f = font(os.path.join(FONTS, "Montserrat-500.ttf"), 46)
    track = 18
    widths = [f.getlength(ch) + track for ch in MESSAGE]
    x = W / 2 - sum(widths) / 2
    for i, ch in enumerate(MESSAGE):
        if i < n:
            current = i == n - 1
            v = 255 if current else 150
            d.text((x, 1018), ch, font=f, fill=(v, v, v, int(255 * alpha)), anchor="ls")
        else:
            d.text((x, 1018), "_" if ch not in " ," else ch, font=f, fill=(55, 55, 55, int(255 * alpha)), anchor="ls")
        x += widths[i]


def draw_caption(d, sh, lt):
    a = ease((lt - 0.15) / 0.3)
    m = sh["meta"]
    title = m["title"] if len(m["title"]) < 60 else m["title"][:57] + "..."
    v = int(170 * a)
    d.text((60, 44), title, font=font(INTER, 26), fill=(v, v, v, 255))
    d.text((60, 80), f"{m['source']}  ·  {m['license']}", font=font(INTER, 20), fill=(v * 2 // 3,) * 3 + (255,))


def outro(canvas, d, t):
    """Mosaic: one tile per letter, assembling into the message; then credits."""
    lt = t - OUTRO_START
    tiles = END_SHOTS
    rows = [MESSAGE.split(" ", 2)[0] + " " + MESSAGE.split(" ", 2)[1], MESSAGE.split(" ", 2)[2]]
    size, gap = 112, 12
    ti = 0
    for r, row in enumerate(rows):
        chars = [c for c in row if c not in " ,"]
        total = len(chars) * size + (len(row) - len(chars)) * size * 0.4 + (len(row) - 1) * gap
        x = W / 2 - total / 2
        y = 300 + r * (size + 40)
        for ch in row:
            if ch in " ,":
                x += size * 0.4 + gap
                continue
            sh = tiles[ti]
            k = ease((lt - 0.12 * ti) / 0.5)
            if k > 0:
                img, s = sh["img"], sh["scale"]
                cx, cy = sh["center"]
                half = (BOX_H / 2 + 30) / s
                tile = img.crop((cx - half, cy - half, cx + half, cy + half)).resize((size, size), Image.LANCZOS)
                m = Image.new("L", (size, size), int(255 * k))
                canvas.paste(tile, (int(x), int(y + 20 * (1 - k))), m)
            ti += 1
            x += size + gap
    if lt > 3.2:
        a = ease((lt - 3.2) / 1.0)
        v = int(240 * a)
        d.text((W / 2, 640), MESSAGE.title().replace("Old Soul", "old soul").replace("Wild,", "wild,"),
               font=font(os.path.join(FONTS, "Montserrat-500.ttf"), 64), fill=(v, v, v, 255), anchor="mm")
    if lt > 6.0:
        a = ease((lt - 6.0) / 1.0)
        v = int(140 * a)
        srcs = sorted({sh["meta"]["source"] for sh in tiles})
        d.text((W / 2, 900), "Every image: public domain", font=font(INTER, 28), fill=(v, v, v, 255), anchor="mm")
        d.text((W / 2, 940), "  ·  ".join(srcs), font=font(INTER, 24), fill=(v * 3 // 4,) * 3 + (255,),
               anchor="mm")


def render_frame(fi):
    t = fi / FPS
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas, "RGBA")
    if t >= OUTRO_START:
        outro(canvas, d, t)
        fade = 1 - ease((t - (TOTAL - 1.2)) / 1.2)
        if fade < 1:
            canvas = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), canvas, fade)
        return canvas.tobytes()
    cur = None
    for (a, b, sh) in TL:
        if a <= t < b:
            cur = (a, b, sh)
    if cur is None:                                   # intro
        a = ease((t - 0.3) / 0.6) * (1 - ease((t - (2 * BEAT - 0.5)) / 0.4))
        v = int(200 * a)
        d.text((W / 2, H / 2), "look closer", font=font(INTER, 40), fill=(v, v, v, 255), anchor="mm")
    else:
        a, b, sh = cur
        if not sh.get("gap"):
            canvas.paste(sh["bg"], (0, 0, W, H))
            draw_shot(canvas, sh, t - a, b - a)
            d = ImageDraw.Draw(canvas, "RGBA")
            d.rectangle([0, 0, W, 130], fill=(8, 8, 8, 255))           # letterbox bars
            d.rectangle([0, H - 140, W, H], fill=(8, 8, 8, 255))
            draw_caption(d, sh, t - a)
    draw_message(d, t)
    return canvas.tobytes()


# ------------------------------------------------------------------ audio
def make_audio(path):
    n = int(TOTAL * SR)
    tt = np.arange(n) / SR
    mix = np.zeros(n, np.float32)
    # warm pad: D major add9, slow swell
    for f0, amp in ((73.42, 0.10), (110.0, 0.07), (146.83, 0.06), (185.0, 0.04), (164.81, 0.03)):
        mix += amp * np.sin(2 * np.pi * f0 * tt) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.05 * tt + f0))
    env = np.clip(tt / 3, 0, 1) * np.clip((TOTAL - tt) / 3, 0, 1)
    mix *= env

    def add(sig, at):
        a = int(at * SR)
        b = min(n, a + len(sig))
        if 0 <= a < n:
            mix[a:b] += sig[: b - a]

    def kick():
        t = np.arange(int(0.4 * SR)) / SR
        return (0.55 * np.sin(2 * np.pi * (48 + 60 * np.exp(-25 * t)) * t) * np.exp(-9 * t)).astype(np.float32)

    def pluck(freq):
        t = np.arange(int(1.6 * SR)) / SR
        s = sum(np.sin(2 * np.pi * freq * k * t) / k ** 1.6 for k in (1, 2, 3, 4))
        return (0.16 * s * np.exp(-3.2 * t) * np.clip(t / 0.004, 0, 1)).astype(np.float32)

    scale = [293.66, 329.63, 369.99, 440.0, 493.88, 587.33, 659.25, 739.99, 880.0]   # D major pentatonic
    li = 0
    for (a, b, sh) in TL:
        add(kick(), a)
        if sh.get("first"):
            add(pluck(scale[li % len(scale)] * (1 if li < 9 else 0.5)), a)
            li += 1
    # outro chord
    for k, f0 in enumerate((293.66, 369.99, 440.0, 587.33)):
        add(pluck(f0) * 1.4, OUTRO_START + 3.2 + 0.08 * k)
    mix /= max(1.0, float(np.max(np.abs(mix))) / 0.8)
    raw = path + ".raw.wav"
    sf.write(raw, np.stack([mix, mix], 1), SR)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    integrated = float(r.stderr[r.stderr.rfind("Summary:"):].split("I:")[1].split("LUFS")[0])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                    f"volume={-14.0 - integrated:.2f}dB,alimiter=limit=0.84:level=false", path], check=True)


def setup():
    global SHOTS_P, TL, END_SHOTS, OUTRO_START
    SHOTS_P = prepare()
    TL, OUTRO_START = timeline(SHOTS_P)
    END_SHOTS = [sh for (a, b, sh) in TL if sh.get("first") and not sh.get("gap")]


def main():
    setup()
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "stay_wild_old_soul.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print(f"shots end at {OUTRO_START:.1f}s, outro {TOTAL - OUTRO_START:.1f}s")
    wav = os.path.join(os.path.dirname(out), "audio.wav")
    make_audio(wav)
    n = int(TOTAL * FPS)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool() as pool:
        for start in range(0, n, FPS * 2):
            for fr in pool.map(render_frame, range(start, min(n, start + FPS * 2)), chunksize=4):
                p.stdin.write(fr)
    p.stdin.close()
    p.wait()
    print("done:", out)


if __name__ == "__main__":
    main()
