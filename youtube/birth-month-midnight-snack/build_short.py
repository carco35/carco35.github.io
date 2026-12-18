#!/usr/bin/env python3
"""Cut the Veo clips into the finished 1080x1920 Short with captions.

Timeline (about 50 s): opening on the raccoon with the title, January to
November at 3 s each, December 5 s, the twist 6 s, then the raccoon again with
the ask, matching the first shot so the video loops. Output: short.mp4
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(HERE, "clips")
FONTS = ["/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
FONT = next((f for f in FONTS if os.path.exists(f)), None)

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    return r.stdout

def has_audio(p):
    return "audio" in run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", p])

def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019")

def segment(src, start, dur, lines, out):
    vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1"
    y = 230
    for text, size in lines:
        font = f":fontfile={FONT}" if FONT else ""
        vf += (f",drawtext=text='{esc(text)}'{font}:fontsize={size}:fontcolor=white:borderw=8:bordercolor=black"
               f":x=(w-text_w)/2:y={y}")
        y += int(size * 1.25)
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(dur), "-i", src]
    if not has_audio(src):
        cmd += ["-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo"]
    cmd += ["-vf", vf, "-map", "0:v", "-map", "0:a" if has_audio(src) else "1:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", out]
    run(cmd)

def main():
    shots = json.load(open(os.path.join(HERE, "shots.json")))["shots"]
    clip = {s["id"]: os.path.join(CLIPS, s["id"] + ".mp4") for s in shots}
    missing = [k for k, p in clip.items() if not os.path.exists(p)]
    if missing:
        sys.exit("Missing clips: " + ", ".join(missing) + ". Run make_clips.py first.")
    tmp = os.path.join(HERE, "build"); os.makedirs(tmp, exist_ok=True)
    plan = [(clip["12-december"], 0, 3, [("YOUR BIRTH MONTH", 92), ("= YOUR MIDNIGHT SNACK", 70)])]
    for s in shots[:11]:
        plan.append((clip[s["id"]], 1, 3, [(s["caption"], 120)]))
    plan.append((clip["12-december"], 1, 5, [("DECEMBER", 120)]))
    plan.append((clip["13-twist"], 0, 6, [("WAIT...", 110), ("WHERE DID THE SNACKS GO?", 64)]))
    plan.append((clip["12-december"], 0, 3, [("COMMENT YOUR MONTH", 80)]))
    parts = []
    for i, (src, start, dur, lines) in enumerate(plan):
        out = os.path.join(tmp, f"{i:02d}.mp4"); segment(src, start, dur, lines, out); parts.append(out)
        print("cut", os.path.basename(src), "->", os.path.basename(out))
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    final = os.path.join(HERE, "short.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", final])
    print("done:", final, run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "csv=p=0", final]).strip())

if __name__ == "__main__":
    main()
