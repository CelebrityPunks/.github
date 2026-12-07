"""AI narration (Kokoro TTS, local, Apache-2.0) for the Genghis Khan map story.

Each sentence is synthesised separately, so its exact start/end is known: those become the
speech SPANS that timing.py spreads words across (no silence detection needed).
Writes vo.mp3 and vo_spans.json.
"""
import json
import os
import subprocess

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE, SPEED = "bm_george", 1.12
GAP_SENT, GAP_BEAT = 0.22, 0.42

# one inner list per beat; one string per spoken sentence (= one span)
SCRIPT = [
    ["In twelve oh six, beside the Onon River,", "the Mongol clans chose one ruler."],
    ["His name was Temujin.", "They called him Genghis Khan."],
    ["Seventeen years later,", "his riders were fighting five thousand kilometres to the west."],
    ["First, northern China.", "In twelve fifteen, the Jin capital fell.", "Today we call it Beijing."],
    ["Then a governor at Otrar killed a caravan of Mongol merchants."],
    ["Genghis answered with war.", "In twelve twenty, Bukhara and Samarkand fell."],
    ["His generals rode around the Caspian Sea,", "and beat the Rus at the Kalka River in twelve twenty-three."],
    ["He died in twelve twenty-seven, at war in western China."],
    ["His grave has never been found."],
    ["His grandsons kept going.", "By twelve seventy-nine, the empire covered about twenty four million square kilometres."],
    ["No connected land empire has ever been bigger."],
]


def main():
    from kokoro_onnx import Kokoro
    md = os.environ.get("KOKORO_DIR", "/home/user/tts-models")
    k = Kokoro(os.path.join(md, "kokoro-v1.0.onnx"), os.path.join(md, "voices-v1.0.bin"))
    sr = 24000
    track, spans, beats, t = [], [], [], 0.05
    track.append(np.zeros(int(t * sr), np.float32))
    for bi, beat in enumerate(SCRIPT):
        beats.append(len(spans))
        for si, text in enumerate(beat):
            s, sr_ = k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
            assert sr_ == sr
            # trim leading/trailing near-silence so spans are tight
            idx = np.nonzero(np.abs(s) > 0.01)[0]
            s = s[max(0, idx[0] - 240): idx[-1] + 480]
            spans.append((round(t, 3), round(t + len(s) / sr, 3), text))
            track.append(s.astype(np.float32))
            t += len(s) / sr
            gap = GAP_SENT if si < len(beat) - 1 else GAP_BEAT
            track.append(np.zeros(int(gap * sr), np.float32))
            t += gap
    audio = np.concatenate(track)
    wav = os.path.join(HERE, "vo.wav")
    sf.write(wav, audio, sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-ar", "44100", "-b:a", "192k", os.path.join(HERE, "vo.mp3")],
                   check=True)
    json.dump({"spans": spans, "beats": beats, "duration": round(len(audio) / sr, 2)},
              open(os.path.join(HERE, "vo_spans.json"), "w"), indent=1)
    print(f"{len(audio) / sr:.1f}s, {len(spans)} spans, {len(beats)} beats")


if __name__ == "__main__":
    main()
