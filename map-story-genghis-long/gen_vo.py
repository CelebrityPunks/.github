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
VOICE, SPEED = "bm_george", 1.08
GAP_SENT, GAP_BEAT = 0.22, 0.42

# one inner list per beat; one string per spoken sentence (= one span)
SCRIPT = [
    # ---- chapter 1: the outcast
    ["Around eleven sixty-two, a boy named Temujin was born near the Onon River, on the Mongolian steppe."],
    ["His father, Yesugei, was a minor chief."],
    ["When Temujin was about nine, Tatars poisoned his father at a meal."],
    ["His clan left the widow and her children behind.", "They survived on roots and fish."],
    ["As a young man he was captured by a rival clan.", "He escaped."],
    ["Then raiders from the Merkit tribe took his wife, Borte."],
    ["He got her back with two allies:", "a powerful khan named Toghrul, and his blood brother, Jamuka."],
    # ---- chapter 2: the unifier
    ["The steppe was split between rival peoples.", "Each had its own khan."],
    ["Then Jamuka turned on him, and beat him in battle, around eleven eighty-seven."],
    ["For years after that, the sources say very little about him."],
    ["Then he came back.", "In twelve oh two, he crushed the Tatars."],
    ["In twelve oh three, he defeated Toghrul, his old ally."],
    ["In twelve oh four, the Naimans fell in the west.", "Jamuka was captured, and executed."],
    ["In twelve oh six, the clans met by the Onon, and named him Genghis Khan."],
    ["He split his army into units of ten, a hundred, a thousand, and ten thousand."],
    ["The units mixed men from different clans, which cut old tribal loyalties."],
    ["He set down a law code,", "and had scribes adapt the Uyghur script to write Mongolian."],
    # ---- chapter 3: the conqueror
    ["His first target was Western Xia, in twelve oh nine.", "Within a year, its ruler submitted."],
    ["In twelve eleven, he invaded the Jin dynasty of northern China."],
    ["Four years later, the Jin capital fell.", "Today we call it Beijing."],
    ["In twelve eighteen, his general Jebe took the lands of Kara Kitai."],
    ["That made him a neighbour of the Khwarazmian Empire."],
    ["He sent a trade caravan.", "At Otrar, the governor had the merchants killed."],
    ["Genghis sent envoys to demand justice.", "The Shah had one of them executed."],
    ["In twelve nineteen, the Mongols invaded."],
    ["Otrar fell after a long siege.", "Bukhara fell in twelve twenty, then Samarkand."],
    ["The Shah fled west, and died on an island in the Caspian Sea."],
    ["His son, Jalal al-Din, fought on, until he was beaten on the Indus River in twelve twenty-one."],
    ["He escaped by swimming the river."],
    ["Meanwhile, two generals, Jebe and Subutai, rode around the Caspian Sea."],
    ["In twelve twenty-three, they beat an army of the Rus at the Kalka River,", "then turned for home."],
    # ---- chapter 4: the legacy
    ["Genghis went back to punish Western Xia, which had refused to send him troops."],
    ["He died during that war, in August twelve twenty-seven.", "How he died is still unclear."],
    ["He was buried in secret.", "The grave has never been found."],
    ["His sons and grandsons kept going."],
    ["Kiev fell in twelve forty.", "Baghdad, in twelve fifty-eight."],
    ["His grandson Kublai finished off the Song in twelve seventy-nine."],
    ["By then, the empire covered about twenty four million square kilometres."],
    ["A 2003 study linked one male line to about eight percent of men across a wide part of Asia.",
     "Later research questioned whether it really starts with him."],
    ["Either way, no connected land empire has ever been bigger."],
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
