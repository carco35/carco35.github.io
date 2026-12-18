#!/usr/bin/env python3
"""Make each shot in shots.json with Google's Veo through the Gemini API.

The API key comes from the GEMINI_API_KEY environment variable if it is set;
otherwise the cloud environment's network secret adds it to requests to
generativelanguage.googleapis.com. The key is never printed. Already-made clips are
skipped, so it is safe to run again. Usage:
  python3 make_clips.py [--model NAME] [--only 03-march] [--redo 03-march]
"""
import argparse, json, os, ssl, sys, time, urllib.request, urllib.error

API = "https://generativelanguage.googleapis.com/v1beta"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "clips")

def ctx():
    for f in (os.environ.get("SSL_CERT_FILE"), "/root/.ccr/ca-bundle.crt"):
        if f and os.path.exists(f):
            return ssl.create_default_context(cafile=f)
    return ssl.create_default_context()
CTX = ctx()
HEADERS = {"Content-Type": "application/json"}
if os.environ.get("GEMINI_API_KEY"):
    HEADERS["x-goog-api-key"] = os.environ["GEMINI_API_KEY"].strip()

def call(url, body=None, raw=False):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers=HEADERS)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=300) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} from {url.split('?')[0]}:\n{e.read().decode(errors='replace')[:1500]}")
    return data if raw else json.loads(data)

def pick_model():
    models = call(f"{API}/models?pageSize=1000").get("models", [])
    veo = [m["name"].split("/", 1)[1] for m in models
           if "veo" in m["name"] and "predictLongRunning" in m.get("supportedGenerationMethods", [])]
    if not veo:
        sys.exit("No Veo model is available to this API key. Check billing in Google AI Studio.")
    print("Veo models on this key:", ", ".join(veo))
    # Prefer the newest full-quality model over "fast"/"lite" variants.
    veo.sort(key=lambda n: (("fast" not in n and "lite" not in n), n))
    return veo[-1]

def make(model, style, shot):
    path = os.path.join(OUT, shot["id"] + ".mp4")
    body = {"instances": [{"prompt": f"{shot['prompt']}. {style}"}],
            "parameters": {"aspectRatio": "9:16"}}
    op = call(f"{API}/models/{model}:predictLongRunning", body)
    print(f"  {shot['id']}: started")
    while not op.get("done"):
        time.sleep(10)
        op = call(f"{API}/{op['name']}")
    if "error" in op:
        print(f"  {shot['id']}: FAILED {op['error'].get('message')}")
        return False
    samples = (op.get("response", {}).get("generateVideoResponse", {}).get("generatedSamples") or [])
    if not samples:
        print(f"  {shot['id']}: no video returned (often a safety filter). Reword the prompt and --redo it.")
        print("   ", json.dumps(op.get("response", {}))[:500])
        return False
    uri = samples[0]["video"]["uri"]
    with open(path, "wb") as f:
        f.write(call(uri, raw=True))
    print(f"  {shot['id']}: saved {path}")
    return True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model"); ap.add_argument("--only", nargs="*"); ap.add_argument("--redo", nargs="*", default=[])
    a = ap.parse_args()
    plan = json.load(open(os.path.join(HERE, "shots.json")))
    os.makedirs(OUT, exist_ok=True)
    model = a.model or pick_model()
    print("Using", model)
    ok = True
    for s in plan["shots"]:
        if a.only and s["id"] not in a.only:
            continue
        if os.path.exists(os.path.join(OUT, s["id"] + ".mp4")) and s["id"] not in a.redo:
            print(f"  {s['id']}: already made, skipping"); continue
        ok &= make(model, plan["style"], s)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
