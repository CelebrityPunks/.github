"""Word timings: each narrated sentence is one exact span (from gen_vo.py), words spread by syllable weight."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import json, re

FPS = 30
V = json.load(open(os.path.join(HERE, "vo_spans.json")))
SPANS = [tuple(s) for s in V["spans"]]
BEATS = V["beats"]
SYL = {"twelve": 1, "oh": 1, "six": 1, "onon": 2, "mongol": 2, "temujin": 3, "genghis": 2, "khan": 1, "seventeen": 3,
       "kilometres": 4, "fifteen": 2, "beijing": 2, "otrar": 2, "caravan": 3, "merchants": 2, "bukhara": 3,
       "samarkand": 3, "caspian": 3, "kalka": 2, "twentythree": 3, "twentyseven": 4, "seventynine": 4, "twenty": 2,
       "million": 2, "connected": 3, "empire": 3, "grandsons": 2, "answered": 2, "generals": 3}


def syl(w):
    w = re.sub(r"[^a-z0-9]", "", w.lower())
    if w in SYL: return SYL[w]
    return max(1, len(re.findall(r"[aeiouy]+", w)) - (1 if w.endswith("e") and len(w) > 3 else 0))


words = []
for i, (a, b, text) in enumerate(SPANS):
    ws = text.split(); wt = [syl(w) for w in ws]; tot = sum(wt); t = a
    for w, k in zip(ws, wt):
        words.append({"w": re.sub(r"[^a-z0-9]", "", w.lower()), "raw": w, "t": round(t, 3), "f": round(t * FPS), "span": i})
        t += (b - a) * k / tot

json.dump({"words": words, "beats": BEATS, "spans": SPANS, "duration": V["duration"]},
          open(os.path.join(HERE, "timing.json"), "w"), indent=1)
if __name__ == "__main__":
    for w in words: print(f'{w["f"]:4d} {w["raw"]}')
