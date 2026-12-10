"""Narration (Kokoro TTS, local) for the danger-triangle Short. One clip per sentence -> exact spans + word times."""
import json, os, re, subprocess
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE, SPEED, SR = "am_michael", 1.1, 24000
LINES = [
    "This is why you should never pop a pimple here.",
    "Doctors call this area the danger triangle.",
    "The veins here don't only drain down into your neck.",
    "Some connect up, past your eye,",
    "to a space behind it called the cavernous sinus,",
    "right next to your brain.",
    "When you squeeze a pimple, you can push bacteria deeper under the skin.",
    "In rare cases, an infection here can travel up those veins,",
    "and cause a blood clot behind your eye.",
    "Before antibiotics, it was almost always fatal.",
    "Today it's treatable, and very rare.",
    "So if a spot here gets red and swollen, leave it alone,",
    "and see a doctor if it spreads.",
]
SYL = {"cavernous": 3, "antibiotics": 5, "bacteria": 4, "triangle": 3, "infection": 3, "treatable": 3, "pimple": 2,
       "doctors": 2, "sinus": 2, "swollen": 2, "spreads": 1, "fatal": 2, "always": 2, "almost": 2, "today": 2}


def syl(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    return SYL.get(w) or max(1, len(re.findall(r"[aeiouy]+", w)) - (1 if w.endswith("e") and len(w) > 3 else 0))


def main():
    from kokoro_onnx import Kokoro
    md = "/home/user/tts-models"
    k = Kokoro(f"{md}/kokoro-v1.0.onnx", f"{md}/voices-v1.0.bin")
    t, track, spans, words = 0.25, [np.zeros(int(0.25 * SR), np.float32)], [], []
    for i, text in enumerate(LINES):
        s, _ = k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
        idx = np.nonzero(np.abs(s) > 0.01)[0]; s = s[max(0, idx[0] - 200): idx[-1] + 400]
        a, b = t, t + len(s) / SR
        spans.append([round(a, 3), round(b, 3), text])
        ws = text.split(); wt = [syl(w) for w in ws]; tot = sum(wt); tt = a
        for w, kk in zip(ws, wt):
            words.append({"w": w, "t": round(tt, 3), "line": i}); tt += (b - a) * kk / tot
        track.append(s.astype(np.float32)); t = b
        gap = 0.12 if text.endswith(",") else 0.3
        track.append(np.zeros(int(gap * SR), np.float32)); t += gap
    track.append(np.zeros(int(0.9 * SR), np.float32)); t += 0.9
    sf.write(os.path.join(HERE, "vo.wav"), np.concatenate(track), SR)
    json.dump({"spans": spans, "words": words, "duration": round(t, 2)}, open(os.path.join(HERE, "timing.json"), "w"), indent=1)
    print(f"{t:.1f}s")
    for a, b, x in spans: print(f"{a:6.2f} {b:6.2f} {x}")


if __name__ == "__main__":
    main()
