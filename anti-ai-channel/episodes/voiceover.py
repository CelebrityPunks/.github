#!/usr/bin/env python3
"""Generate an AI voiceover (Kokoro TTS, local, Apache-2.0) and mix it with the music bed.

Usage (called by fix_your_life.py --vo):
    synth(lines, voice, speed) -> list of (samples, seconds) per scene
    mix(clips, starts, duration, pad_expr, out_wav)

Model files: $KOKORO_DIR (default /home/user/tts-models)/kokoro-v1.0.onnx + voices-v1.0.bin
"""
import os
import subprocess

import numpy as np
import soundfile as sf

SR = 24000
MODEL_DIR = os.environ.get("KOKORO_DIR", "/home/user/tts-models")


def synth(lines, voice="af_heart", speed=1.0, cache_dir=None):
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(MODEL_DIR, "kokoro-v1.0.onnx"), os.path.join(MODEL_DIR, "voices-v1.0.bin"))
    out = []
    for i, text in enumerate(lines):
        if not text.strip():
            out.append((np.zeros(0, dtype=np.float32), 0.0))
            continue
        path = os.path.join(cache_dir, f"{i:02d}_{voice}_{speed:.2f}.wav") if cache_dir else None
        if path and os.path.exists(path):
            samples, _ = sf.read(path, dtype="float32")
        else:
            samples, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
            assert sr == SR
            if path:
                sf.write(path, samples, SR)
        out.append((samples, len(samples) / SR))
        print(f"  vo {i:02d}: {len(samples) / SR:5.1f}s", flush=True)
    return out


def mix(clips, starts, duration, pad_expr, out_wav, work_dir):
    """Place each clip at its start time, then mix under a ducked music bed and normalise loudness."""
    total = int(duration * SR)
    track = np.zeros(total, dtype=np.float32)
    for (samples, _), t0 in zip(clips, starts):
        if len(samples) == 0:
            continue
        a = int(t0 * SR)
        b = min(total, a + len(samples))
        track[a:b] += samples[: b - a]
    vo_path = os.path.join(work_dir, "vo_track.wav")
    sf.write(vo_path, track, SR)
    # music bed at lower level, sidechain-ducked under the voice, then loudness-normalised for YouTube
    fc = (
        f"aevalsrc='{pad_expr}|{pad_expr}':s=48000:d={duration},"
        f"afade=t=in:st=0:d=4,afade=t=out:st={duration - 6}:d=6,lowpass=f=1000,volume=0.14[bed];"
        "[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,asplit=2[vo][sc];"
        "[bed][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[duck];"
        "[vo][duck]amix=inputs=2:normalize=0:weights=1 1[out]"
    )
    raw = os.path.join(work_dir, "mix_raw.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vo_path, "-filter_complex", fc,
                    "-map", "[out]", "-ar", "48000", raw], check=True)
    # one fixed gain to -14 LUFS (YouTube's target) + a peak limiter. A dynamic loudnorm would
    # ride the music up in the pauses and undo the voice/music balance.
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    summary = r.stderr[r.stderr.rfind("Summary:"):]
    integrated = float(summary.split("I:")[1].split("LUFS")[0])
    gain = -14.0 - integrated
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                    f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false", out_wav], check=True)
    return out_wav
