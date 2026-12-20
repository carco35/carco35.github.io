#!/usr/bin/env python3
"""Make each shot in shots.json through OpenRouter's video API (default: Veo 3.1 Lite).

The key comes from OPENROUTER_API_KEY if it is set; otherwise the cloud
environment's network secret for openrouter.ai adds it. The key is never printed.
Already-made clips are skipped, so it is safe to run again. Usage:
  python3 make_clips_openrouter.py --dry-run          # prices the run, spends nothing
  python3 make_clips_openrouter.py --only 01-january
  python3 make_clips_openrouter.py [--model google/veo-3.1-lite] [--resolution 1080p] [--redo 03-march]
  python3 make_clips_openrouter.py --dir ../other-video   # use another video folder's shots.json and clips/
"""
import argparse, json, os, ssl, sys, time, urllib.request, urllib.error

API = "https://openrouter.ai/api/v1"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "clips")  # reset by --dir

def ctx():
    for f in (os.environ.get("SSL_CERT_FILE"), "/root/.ccr/ca-bundle.crt"):
        if f and os.path.exists(f):
            return ssl.create_default_context(cafile=f)
    return ssl.create_default_context()
CTX = ctx()
HEADERS = {"Content-Type": "application/json"}
if os.environ.get("OPENROUTER_API_KEY"):
    HEADERS["Authorization"] = "Bearer " + os.environ["OPENROUTER_API_KEY"].strip()

def call(url, body=None, raw=False):
    if not url.startswith(API + "/"):
        sys.exit(f"Refusing a URL outside {API}: {url.split('?')[0]}")
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=300) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} from {url.split('?')[0]}:\n{e.read().decode(errors='replace')[:1500]}")
    return data if raw else json.loads(data)

def duration(shot):
    # a shot can set its own length; otherwise the birth-month default
    return shot.get("duration") or (6 if shot["id"] in ("12-december", "13-twist") else 4)

def price_per_second(model, resolution, audio):
    skus = model.get("pricing_skus") or {}
    a = "with_audio" if audio else "without_audio"
    for key in (f"duration_seconds_{a}_{resolution}", f"duration_seconds_{resolution}", f"duration_seconds_{a}", "duration_seconds"):
        if key in skus:
            return float(skus[key]), key
    return None, None

def make(args, style, shot):
    path = os.path.join(OUT, shot["id"] + ".mp4")
    body = {"model": args.model, "prompt": f"{shot['prompt']}. {style}", "duration": duration(shot),
            "resolution": args.resolution, "aspect_ratio": "9:16", "generate_audio": not args.no_audio}
    job = call(f"{API}/videos", body)
    print(f"  {shot['id']}: started")
    for _ in range(80):
        if job.get("status") == "completed":
            break
        if job.get("status") in ("failed", "cancelled", "expired"):
            print(f"  {shot['id']}: {job['status'].upper()} {job.get('error')}  (if it was blocked, reword the prompt and --redo it)")
            return False
        time.sleep(15)
        job = call(job.get("polling_url") or f"{API}/videos/{job['id']}")
    else:
        print(f"  {shot['id']}: still not done after 20 minutes, run again later"); return False
    urls = job.get("unsigned_urls") or []
    if not urls:
        print(f"  {shot['id']}: completed but no video URL returned"); return False
    with open(path, "wb") as f:
        f.write(call(urls[0], raw=True))
    print(f"  {shot['id']}: saved {path}")
    return True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="google/veo-3.1-lite")
    ap.add_argument("--resolution", default="1080p")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--only", nargs="*"); ap.add_argument("--redo", nargs="*", default=[])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dir", default=HERE, help="video folder holding shots.json; clips go in its clips/")
    a = ap.parse_args()
    global OUT
    OUT = os.path.join(os.path.abspath(a.dir), "clips")
    plan = json.load(open(os.path.join(a.dir, "shots.json")))
    models = {m["id"]: m for m in call(f"{API}/videos/models")["data"]}
    if a.model not in models:
        sys.exit(f"{a.model} is not on OpenRouter's video model list.")
    m = models[a.model]
    if a.resolution not in (m.get("supported_resolutions") or []):
        sys.exit(f"{a.model} supports {m.get('supported_resolutions')}, not {a.resolution}.")
    todo = [s for s in plan["shots"] if (not a.only or s["id"] in a.only)
            and (s["id"] in a.redo or not os.path.exists(os.path.join(OUT, s["id"] + ".mp4")))]
    pps, sku = price_per_second(m, a.resolution, not a.no_audio)
    secs = sum(duration(s) for s in todo)
    est = f"${pps * secs:.2f} at ${pps}/s ({sku})" if pps is not None else "unknown (no matching price)"
    print(f"{a.model} {a.resolution}{'' if a.no_audio else ' with audio'}: {len(todo)} clips, {secs} s, about {est}")
    if a.dry_run:
        return
    os.makedirs(OUT, exist_ok=True)
    ok = True
    for s in todo:
        ok &= make(a, plan["style"], s)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
