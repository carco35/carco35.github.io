#!/usr/bin/env python3
"""Synthesize simple sound effects for each cartoon shot and mux them onto the
silent renders in build/cartoon/, writing clips/<id>.mp4 for build_short.py.
All sounds are generated here from noise and sine waves; no samples are used.
"""
import os, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SR = 48000
rng = np.random.default_rng(7)

def dur(sid): return 6.0 if sid in ("12-december", "13-twist") else 4.0
def lp(x, n): return np.convolve(x, np.ones(n) / n, mode="same") if n > 1 else x
def hp(x, n): return x - lp(x, n)
def env(n, a=0.01, r=0.05):
    e = np.ones(n); ai = max(1, int(a * SR)); ri = max(1, int(r * SR))
    e[:ai] = np.linspace(0, 1, ai); e[-ri:] *= np.linspace(1, 0, ri); return e

class Track:
    def __init__(self, d):
        self.x = np.zeros(int(d * SR))
        n = len(self.x)  # soft room tone
        self.x += lp(rng.standard_normal(n), 400) * 0.02
    def add(self, t, sig, gain=1.0):
        i = int(t * SR); j = min(len(self.x), i + len(sig))
        if i < len(self.x): self.x[i:j] += sig[: j - i] * gain

def noise(d): return rng.standard_normal(int(d * SR))
def tone(f, d, decay=6.0):
    t = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-decay * t)
def chime():
    s = sum(tone(f, 1.2, 4 + k) * a for k, (f, a) in enumerate([(1568, 1), (2349, 0.5), (3136, 0.25)]))
    return s * env(len(s), 0.003, 0.1) * 0.25
def pour(d, thick=1.0):
    n = noise(d); s = lp(n, int(18 * thick)) * 3.0
    t = np.arange(len(s)) / SR; s *= 1 + 0.4 * np.sin(2 * np.pi * 7 * t + np.sin(2 * np.pi * 1.3 * t) * 3)
    return s * env(len(s), 0.15, 0.25) * 0.5
def gloop(d):
    t = np.arange(int(d * SR)) / SR
    f = 110 + 60 * np.sin(2 * np.pi * 2.5 * t)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 5 * t) ** 2)
    return s * env(len(s), 0.1, 0.3) * 0.35
def crunch(n=4, gap=0.06):
    out = np.zeros(int((n * gap + 0.15) * SR))
    for k in range(n):
        b = hp(noise(0.07), 6) * np.exp(-np.arange(int(0.07 * SR)) / SR * 45)
        i = int((k * gap + rng.uniform(0, 0.02)) * SR); out[i:i + len(b)] += b * rng.uniform(0.6, 1.0)
    return out * 0.6
def snap(): return crunch(2, 0.03) * 1.4
def boing():
    t = np.arange(int(0.5 * SR)) / SR
    f = 180 + 120 * np.exp(-t * 6) * np.sin(2 * np.pi * 9 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5) * 0.5
def stretch(d):
    t = np.arange(int(d * SR)) / SR
    f = 420 + 380 * (t / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.2, 0.3) * 0.06
def whoosh(d=0.8):
    n = noise(d); t = np.arange(len(n)) / SR
    s = lp(n, 20) - lp(n, 60); return s * np.sin(np.pi * t / d) ** 2 * 1.6
def sizzle(d):
    n = hp(noise(d), 3); crack = (rng.random(len(n)) > 0.9985) * rng.uniform(1, 4, len(n))
    s = n * 0.08 + lp(crack * rng.choice([-1, 1], len(n)), 3) * 0.7
    return s * env(len(s), 0.05, 0.4)
def frost(d):
    return hp(noise(d), 2) * 0.05 * env(int(d * SR), 0.3, 0.6)
def bubbles(d, rate=6):
    out = np.zeros(int(d * SR))
    for _ in range(int(d * rate)):
        t0 = rng.uniform(0, d - 0.1); f = rng.uniform(300, 700)
        tt = np.arange(int(0.06 * SR)) / SR
        b = np.sin(2 * np.pi * (f + 2500 * tt) * tt) * np.exp(-tt * 60) * 0.25
        i = int(t0 * SR); out[i:i + len(b)] += b
    return out
def clap():
    b = lp(hp(noise(0.05), 4), 3) * np.exp(-np.arange(int(0.05 * SR)) / SR * 70); return b * 0.8
def thud():
    t = np.arange(int(0.25 * SR)) / SR
    return (np.sin(2 * np.pi * 70 * t) * np.exp(-t * 18) + lp(noise(0.25), 30) * np.exp(-t * 30)) * 0.8
def bell():
    s = sum(tone(f, 3.0, 1.2 + k * 0.6) * a for k, (f, a) in enumerate([(392, 1), (784, 0.5), (1176, 0.3), (523, 0.2)]))
    return s * env(len(s), 0.002, 0.5) * 0.4
def slurp(d):
    n = noise(d); t = np.arange(len(n)) / SR
    s = (lp(n, 8) - lp(n, 25)) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)); return s * env(len(s), 0.1, 0.2) * 1.4
def scratch():
    t = np.arange(int(0.45 * SR)) / SR
    f = 300 + 900 * np.abs(np.sin(2 * np.pi * 2.2 * t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 + hp(noise(0.45), 4) * 0.25
    return s * env(len(s), 0.005, 0.08)
def cricket():
    t = np.arange(int(0.18 * SR)) / SR
    return np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 45 * t) > 0) * 0.05 * env(len(t), 0.01, 0.03)

def build(sid):
    tr = Track(dur(sid))
    m = sid not in ("12-december", "13-twist")
    if m: tr.add(1.0, chime()); tr.add(3.0, whoosh(0.8), 0.7)
    if sid == "01-january": tr.add(0.4, pour(2.3, 1.4))
    if sid == "02-february": tr.add(0.95, snap()); tr.add(1.0, gloop(1.8))
    if sid == "03-march": tr.add(0.3, crunch(6)); tr.add(0.7, crunch(4)); tr.add(0.5, stretch(2.0))
    if sid == "04-april": tr.add(0.7, boing()); tr.add(1.9, boing())
    if sid == "05-may": tr.add(0.8, snap()); tr.add(0.85, stretch(1.7))
    if sid == "06-june":
        tr.add(0.3, pour(1.9, 0.6), 0.8)
        for k in range(4): tr.add(2.3 + k * 0.175, clap())
    if sid == "07-july": tr.add(0.5, thud()); tr.add(0.5, sizzle(3.5)); tr.add(2.75, thud(), 0.5)
    if sid == "08-august":
        tr.add(0.0, frost(4.0)); tr.add(0.6, stretch(1.9))
        for k in range(5): tr.add(0.4 + k * 0.6, tone(3500 + 400 * k, 0.4, 12) * 0.05)
    if sid == "09-september": tr.add(0.4, pour(2.1, 2.2))
    if sid == "10-october": tr.add(0.0, bubbles(4.0, 5)); tr.add(0.85, gloop(0.6)); tr.add(2.0, tone(600, 0.2, 25) * 0.3); tr.add(2.6, tone(520, 0.2, 25) * 0.3)
    if sid == "11-november": tr.add(0.0, bubbles(4.0, 4)); tr.add(0.85, gloop(0.5)); tr.add(1.2, gloop(0.6))
    if sid == "12-december":
        tr.add(0.5, whoosh(1.2), 0.9); tr.add(1.7, thud(), 0.4); tr.add(2.1, slurp(1.5)); tr.add(4.0, bell())
    if sid == "13-twist":
        for k in range(7): tr.add(0.1 + k * 0.3, crunch(3, 0.04), 0.8)
        tr.add(2.15, scratch())
        for k in range(4): tr.add(3.2 + k * 0.7, cricket())
    x = np.tanh(tr.x * 1.6) * 0.7
    return (x * 32767).astype(np.int16)

def main():
    import json
    ids = [s["id"] for s in json.load(open(os.path.join(ROOT, "shots.json")))["shots"]]
    if len(sys.argv) > 1: ids = [i for i in ids if i in sys.argv[1:]]
    os.makedirs(os.path.join(ROOT, "clips"), exist_ok=True)
    for sid in ids:
        vid = os.path.join(ROOT, "build", "cartoon", sid + ".mp4")
        if not os.path.exists(vid): sys.exit(f"missing {vid}: run node render.mjs first")
        wav = os.path.join(ROOT, "build", "cartoon", sid + ".wav")
        a = build(sid)
        with wave.open(wav, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.repeat(a, 2).tobytes())
        out = os.path.join(ROOT, "clips", sid + ".mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-shortest", out], check=True)
        print("clip", out)

if __name__ == "__main__":
    main()
