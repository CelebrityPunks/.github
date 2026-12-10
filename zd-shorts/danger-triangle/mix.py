"""Synthesised SFX + quiet music bed, ducked under the narration, normalised to -14 LUFS, muxed with the video."""
import json, os, subprocess
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__)); SR = 48000
T = json.load(open(os.path.join(HERE, "timing.json"))); D = T["duration"]
n = int(D * SR); t = np.arange(n) / SR; rng = np.random.default_rng(3)
fx = np.zeros(n, np.float32)

def add(sig, at, g=1.0):
    a = int(at * SR); b = min(n, a + len(sig))
    if 0 <= a < n: fx[a:b] += g * sig[: b - a]

def env(L, att, dec):
    tt = np.arange(int(L * SR)) / SR; return np.minimum(1, tt / att) * np.exp(-tt / dec), tt

def whoosh(L=0.6):
    e, tt = env(L, 0.15, 0.25); nz = rng.normal(0, 1, len(tt))
    k = np.exp(-np.linspace(0, 6, 200)); k /= k.sum(); nz = np.convolve(nz, k, "same")
    return (nz * e * np.sin(np.pi * tt / L) * 2.2).astype(np.float32)

def pop():
    e, tt = env(0.18, 0.001, 0.03); f = 900 * np.exp(-tt * 25) + 180
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * e * 0.9).astype(np.float32)

def thump():
    e, tt = env(0.3, 0.002, 0.07); return (np.sin(2 * np.pi * 55 * tt) * e).astype(np.float32)

def chime():
    e, tt = env(1.4, 0.003, 0.4)
    return (sum(np.sin(2 * np.pi * f * tt) / (i + 1) for i, f in enumerate((1318.5, 1975.5, 2637))) * e * 0.35).astype(np.float32)

for at in (0.0, 3.3, 6.5, 9.1, 11.3, 15.0, 19.1, 25.0, 28.3, 30.4):
    add(whoosh(), at - 0.15, 0.35)
add(pop(), 17.0, 0.8)
for b in np.arange(22.9, 25.4, 0.75): add(thump(), b, 0.9); add(thump(), b + 0.22, 0.6)
add(chime(), 28.5, 0.7)
# music bed: soft minor pulse, quieter in the "before antibiotics" stretch, brighter after
bpm = 96; beat = 60 / bpm
chords = [(110.0, 130.8, 164.8), (98.0, 123.5, 146.8), (87.3, 110.0, 130.8), (98.0, 123.5, 146.8)]
bed = np.zeros(n, np.float32)
for i, ch in enumerate(chords):
    pass
for k in range(int(D / (beat * 4)) + 1):
    ch = chords[k % 4]; a = int(k * beat * 4 * SR); L = int(beat * 4 * SR); tt = np.arange(L) / SR
    tone = sum(np.sin(2 * np.pi * f * tt) * 0.25 + np.sin(2 * np.pi * f * 2 * tt) * 0.06 for f in ch)
    pulse = 0.55 + 0.45 * (1 - (tt % beat) / beat) ** 2
    seg = (tone * pulse * 0.12).astype(np.float32); b = min(n, a + L); bed[a:b] += seg[: b - a]
bed *= np.clip(t / 1.0, 0, 1) * np.clip((D - t) / 1.5, 0, 1)
sf.write(os.path.join(HERE, "out", "fx.wav"), np.stack([fx + 0 * t, fx], 1), SR)
sf.write(os.path.join(HERE, "out", "bed.wav"), np.stack([bed, bed], 1), SR)
vo = os.path.join(HERE, "vo.wav"); raw = os.path.join(HERE, "out", "mix_raw.wav")
fc = ("[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,asplit=2[vo][sc];"
      "[2:a]volume=0.55[bedq];[bedq][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[duck];"
      "[vo][1:a][duck]amix=inputs=3:normalize=0:weights=1 0.55 1[out]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vo, "-i", os.path.join(HERE, "out", "fx.wav"), "-i", os.path.join(HERE, "out", "bed.wav"),
                "-filter_complex", fc, "-map", "[out]", "-t", str(D), raw], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
I = float(r.stderr[r.stderr.rfind("Summary:"):].split("I:")[1].split("LUFS")[0])
mix = os.path.join(HERE, "out", "mix.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={-14 - I:.2f}dB,alimiter=limit=0.89:level=false", mix], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(HERE, "out", "video_noaudio.mp4"), "-i", mix, "-c:v", "copy", "-c:a", "aac",
                "-b:a", "192k", "-shortest", "-movflags", "+faststart", os.path.join(HERE, "out", "danger_triangle_short.mp4")], check=True)
print("raw LUFS", I)
