#!/usr/bin/env python3
"""Cut the 12 bedroom clips into the finished 1080x1920 Short with captions.

Every clip plays in full, in month order (Jan-Oct 4 s, November and December
6 s, about 52 s), each fading up from dark. The month name sits at the top in
big white letters; January also carries the title, and December ends by asking
viewers which room is best (there is no set winner).

Music is optional: pass --music track.mp3 (for example a track downloaded from
YouTube's Audio Library) and the script finds the track's loudest swell and
shifts the music so that swell lands on December (the snow-globe shake), then mixes it under the
clips' own ambient sound. Without --music the Short keeps only the ambient sound.
Output: short.mp4
"""
import argparse, json, os, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = ["/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
FONT = next((f for f in FONTS if os.path.exists(f)), None)

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    return r.stdout

def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019")

def text(t, size, y, color="white", start=None, end=None):
    font = f":fontfile={FONT}" if FONT else ""
    when = f":enable='between(t,{start},{end})'" if start is not None else ""
    return (f",drawtext=text='{esc(t)}'{font}:fontsize={size}:fontcolor={color}:borderw=8:bordercolor=black"
            f":x=(w-text_w)/2:y={y}{when}")

def segment(src, dur, extra, out):
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,"
          "fade=t=in:st=0:d=0.35") + extra
    has_audio = "audio" in run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", src])
    cmd = ["ffmpeg", "-v", "error", "-y", "-t", str(dur), "-i", src]
    if not has_audio:
        cmd += ["-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo"]
    cmd += ["-vf", vf, "-map", "0:v", "-map", "0:a" if has_audio else "1:a",
            "-af", "afade=t=in:st=0:d=0.15", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", out]
    run(cmd)

def music_offset(path, swell_at, tmp):
    """Seconds into the track to start from, so its loudest 4-second stretch begins at swell_at in the Short."""
    wav = os.path.join(tmp, "music_mono.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "1", "-ar", "8000", wav])
    with wave.open(wav) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    sr, hop = 8000, 800
    rms = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, mode="valid")[::hop])
    win = 40  # 4 s of 0.1 s frames
    loud = np.convolve(rms, np.ones(win) / win, mode="valid")
    peak = float(np.argmax(loud)) * hop / sr
    return max(0.0, peak - swell_at), peak

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--music", help="optional music file to mix in, swell aligned to December")
    a = ap.parse_args()
    shots = json.load(open(os.path.join(HERE, "shots.json")))["shots"]
    tmp = os.path.join(HERE, "build"); os.makedirs(tmp, exist_ok=True)
    parts, t0, swell_start = [], 0.0, None
    for i, s in enumerate(shots):
        src = os.path.join(HERE, "clips", s["id"] + ".mp4")
        if not os.path.exists(src):
            sys.exit(f"Missing {src}. Run make_clips_openrouter.py --dir {HERE} first.")
        d = s["duration"]
        extra = text(s["caption"], 120, 230)
        if s["id"] == "01-january":
            extra += text("YOUR BIRTH MONTH =", 84, 410, start=0, end=3.6) + text("YOUR DREAM BEDROOM", 84, 515, start=0, end=3.6)
        if s["id"] == "12-december":
            swell_start = t0  # the globe shake is the climax
            extra += text("WHICH ROOM IS BEST?", 76, 400, start=d - 2.8, end=d) + text("COMMENT YOUR MONTH", 64, 500, start=d - 2.8, end=d)
        out = os.path.join(tmp, f"{i:02d}.mp4"); segment(src, d, extra, out); parts.append(out)
        print("cut", s["id"], f"at {t0:.0f}s"); t0 += d
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    joined = os.path.join(tmp, "joined.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    final = os.path.join(HERE, "short.mp4")
    if a.music:
        off, peak = music_offset(a.music, (swell_start or 0) + 0.3, tmp)
        print(f"music: loudest swell at {peak:.1f}s in the track; starting the track at {off:.1f}s so it lands on December")
        fc = (f"[1:a]atrim=start={off},asetpts=PTS-STARTPTS,afade=t=in:d=1.5,afade=t=out:st={t0 - 2.5}:d=2.5,volume=0.55[m];"
              f"[0:a]volume=1.0[amb];[amb][m]amix=inputs=2:duration=first:normalize=0,volume=6dB,alimiter=limit=0.8:level=false[a]")
        run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-i", a.music, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
    else:
        run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-c:v", "copy", "-af", "volume=14dB,alimiter=limit=0.8:level=false",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
    print("done:", final, run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", final]).strip(),
          f"(December starts at {swell_start:.0f}s)")

if __name__ == "__main__":
    main()
