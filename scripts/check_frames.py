"""हर beat का frame देखकर जाँचो कि वह उसी पल बोले गए शब्दों से मेल खाता है.

README का कदम 6. Pixabay के tags झूठ बोलते हैं — "kitchen, table" वाली clip में
भालू का mug निकला था, और "control room" वाली में camera में घूरता आदमी. वे ग़लतियाँ
सिर्फ़ frame देखकर पकड़ी जाती हैं, tags से नहीं.

यह script हर beat के बीच का frame लेती है, उसे एक देखने वाले model को उन्हीं शब्दों
के साथ भेजती है जो उस पल बोले जाते हैं, और तीन सीधे सवाल पूछती है. जवाब
frame-check.json में, और जो beat फ़ेल हो उसकी query बदलनी है.

    python scripts/check_frames.py projects/veriova-petrov --plan plans/petrov/scene-plan.json

model न चले तो --model से कोई और दो; सूची नीचे MODELS में है.
"""
import argparse, base64, glob, json, os, re, shutil, subprocess, sys, time
import urllib.error, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://openrouter.ai/api/v1/chat/completions"

# पहले मुफ़्त, फिर सस्ते. पहला जो चल जाए वही इस्तेमाल होता है.
MODELS = [
    "nvidia/nemotron-3.5-super-vl:free",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "deepseek/deepseek-v4.1-flash-1214",      # ~$0.034 / 1M input
    "qwen/qwen3.7-flash",                     # ~$0.030 / 1M input
    "google/gemma-4-26b-a4b-it",              # ~$0.033 / 1M input
]

ASK = """You are checking one frame of a documentary against the words spoken at that exact moment.

IGNORE the channel's own overlays, which are on every frame on purpose and are NOT
part of the footage: the word VERIOVA at the top left, the subtitle line at the bottom,
cream paper labels, red rubber-stamp text, the dark map/exhibit panel, and the thin
progress bar. Judge ONLY the photographed footage behind them.

SPOKEN AT THIS MOMENT: "{words}"
THE FOOTAGE WAS MEANT TO SHOW: {query}

Answer ONLY with a JSON object, no other text:
{{"visible": "<one short sentence: what the footage itself shows>",
  "matches": "<yes|weak|no> - does the footage suit what is being said?",
  "face_at_camera": "<yes|no> - does a person in the footage look straight into the camera?",
  "modern_marker": "<yes|no> - inside the footage only, any readable modern brand, logo, newspaper name, smartphone, laptop or screen interface? The overlays listed above do not count.",
  "why": "<one short sentence, only if matches is weak or no>"}}"""


def read_env(path=os.path.join(ROOT, ".env")):
    env = {}
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def plain(w):
    return "".join(c for c in w.lower() if c.isalnum())


def beat_times(plan, words):
    flat = [plain(w["w"]) for w in words]

    def idx(spec):
        if isinstance(spec, int):
            return spec
        want = [plain(t) for t in str(spec).split() if plain(t)]
        for i in range(len(flat) - len(want) + 1):
            if flat[i:i + len(want)] == want:
                return i
        raise SystemExit(f"script में यह नहीं मिला: {spec!r}")

    total = round(words[-1]["e"] + float(plan.get("tail", 3.0)), 2)
    ids = [idx(b.get("word", b.get("at"))) for b in plan["beats"]]
    out = []
    for i, b in enumerate(plan["beats"]):
        s = 0.0 if i == 0 else words[ids[i]]["s"]
        e = words[ids[i + 1]]["s"] if i + 1 < len(plan["beats"]) else total
        said = " ".join(w["w"] for w in words if s <= w["s"] < e)
        out.append({"i": i, "at": round(s + (e - s) * 0.45, 2), "query": b.get("query", ""),
                    # तस्वीर वाला beat जान-बूझकर किसी का चेहरा दिखाता है —
                    # वहाँ "camera में घूर रहा है" शिकायत बेमानी है
                    "portrait": bool(b.get("image")),
                    "words": said.strip() or "(कुछ नहीं बोला जा रहा)"})
    return out


def snapshot(project, times):
    """HyperFrames से frames लो और उन्हें छोटा कर लो — पूरा PNG भेजना फ़िज़ूल है."""
    out = os.path.join(ROOT, "cache", "vcheck", os.path.basename(project.rstrip("/\\")))
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    cmd = ["npx", "--prefix", ROOT, "hyperframes", "snapshot", "--at",
           ",".join(str(t) for t in times)]
    r = subprocess.run(cmd, cwd=project, capture_output=True, text=True, shell=True)
    dirs = sorted(glob.glob(os.path.join(
        project, ".hyperframes", "artifacts", "snapshots", "*")), key=os.path.getmtime)
    pngs = []
    if dirs:
        # सिर्फ़ अभी-अभी बनी directory से, और क्रम नाम के नंबर से — mtime से नहीं,
        # वरना पिछली बार के frames घुल-मिल जाते हैं और beat एक खिसक जाता है
        pngs = sorted(glob.glob(os.path.join(dirs[-1], "frame-*.png")),
                      key=lambda f: int(re.search(r"frame-(\d+)", f).group(1)))
    if len(pngs) < len(times):
        sys.exit(f"frames नहीं बने ({len(pngs)}/{len(times)}):\n{r.stdout[-400:]}{r.stderr[-400:]}")
    small = []
    for i, p in enumerate(sorted(pngs)):
        d = os.path.join(out, f"beat{i:02d}.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p,
                        "-vf", "scale=1024:-2", "-q:v", "5", d], check=True)
        small.append(d)
    return small


def ask(key, model, image, prompt, tries=3):
    b64 = base64.b64encode(open(image, "rb").read()).decode()
    body = json.dumps({
        "model": model, "max_tokens": 800, "temperature": 0,
        # सोचने वाले models पूरा budget सोचने में लगा देते हैं और जवाब ख़ाली आता है
        "reasoning": {"enabled": False},
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}],
    }).encode()
    last = ""
    for t in range(tries):
        req = urllib.request.Request(API, data=body, headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as f:
                j = json.load(f)
            return j["choices"][0]["message"]["content"], j.get("usage", {}), None
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code} {e.read().decode('utf-8', 'replace')[:180]}"
            if e.code in (429, 502, 503) and t + 1 < tries:
                time.sleep(4 * (t + 1)); continue
            return None, {}, last
        except Exception as e:
            last = f"{type(e).__name__} {str(e)[:140]}"
            if t + 1 < tries:
                time.sleep(3); continue
    return None, {}, last


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def main():
    ap = argparse.ArgumentParser(description="हर beat का frame शब्दों से मिलाकर जाँचो")
    ap.add_argument("project")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--model", help="कोई एक model; न दो तो सूची में से पहला चलने वाला")
    ap.add_argument("--only", type=int, nargs="*", help="सिर्फ़ ये beats")
    a = ap.parse_args()

    key = read_env().get("OPENROUTER_API_KEY")
    if not key:
        sys.exit(".env में OPENROUTER_API_KEY नहीं है")
    plan = json.loads(open(a.plan, encoding="utf-8").read())
    words = json.loads(open(os.path.join(ROOT, plan["words"]), encoding="utf-8").read())["words"]
    beats = beat_times(plan, words)
    if a.only:
        beats = [b for b in beats if b["i"] in a.only]

    print(f"{len(beats)} beats के frames ले रहा हूँ...")
    frames = snapshot(a.project, [b["at"] for b in beats])

    models = [a.model] if a.model else MODELS
    model, why = None, []
    for m in models:
        t, _, err = ask(key, m, frames[0], "Reply with just the word OK.", tries=2)
        if t:
            model = m; break
        why.append(f"  {m}: {err}")
    if not model:
        print("कोई भी देखने वाला model नहीं चला:"); print("\n".join(why))
        print("\nमुफ़्त वाले अभी बंद/भरे हुए हैं. OpenRouter में थोड़े credits डालने पर\n"
              "deepseek-v4.1-flash करीब $0.001 प्रति video में यह काम कर देगा.")
        return 2
    print(f"model: {model}\n")

    rows, spend = [], {"prompt": 0, "completion": 0, "usd": 0.0}
    for b, img in zip(beats, frames):
        txt, usage, err = ask(key, model, img, ASK.format(words=b["words"][:400], query=b["query"]))
        for k in ("prompt", "completion"):
            spend[k] += (usage or {}).get(k + "_tokens", 0)
        spend["usd"] += float((usage or {}).get("cost") or 0)
        got = parse(txt) if txt else None
        if not got:
            got = {"visible": "(जवाब नहीं आया)", "matches": "unknown",
                   "face_at_camera": "?", "modern_marker": "?", "why": err or (txt or "")[:120]}
        got.update({"beat": b["i"], "at": b["at"], "query": b["query"],
                    "portrait": b["portrait"], "words": b["words"]})
        rows.append(got)
        face = got.get("face_at_camera") == "yes" and not b["portrait"]
        bad = got.get("matches") in ("no", "weak", "unknown") \
            or face or got.get("modern_marker") == "yes"
        mark = "BADLO" if bad else "ok   "
        print(f"  {mark} beat {b['i']:>2} @{b['at']:>6}s  {str(got.get('visible',''))[:76]}")
        if bad:
            flags = [k for k in ("face_at_camera", "modern_marker") if got.get(k) == "yes"]
            print(f"           मेल: {got.get('matches')}"
                  + (f" | {', '.join(flags)}" if flags else "")
                  + (f" | {got.get('why','')}" if got.get("why") else ""))
            print(f"           शब्द: {b['words'][:92]}")

    # ख़र्च का हिसाब वहीं जहाँ ElevenLabs का है — बजट एक ही जगह दिखे
    cj = os.path.join(ROOT, "cost.json")
    try:
        data = json.load(open(cj, encoding="utf-8")) if os.path.isfile(cj) else \
            {"note": "हर video का ख़र्च, ताकि बजट से बाहर न जाएँ।", "videos": []}
        name = plan.get("title") or os.path.basename(a.project)
        row = next((v for v in data["videos"] if v.get("video", "").lower() == name.lower()
                    or os.path.basename(a.project) in v.get("video", "")), None)
        if row is None:
            row = {"video": name, "videos": []}
            data["videos"].append(row)
        row["frame_check"] = {"model": model, "frames": len(rows),
                              "tokens": {"prompt": spend["prompt"], "completion": spend["completion"]},
                              "usd": round(spend["usd"], 6)}
        data["total_openrouter_usd"] = round(
            sum(v.get("frame_check", {}).get("usd", 0) for v in data["videos"]), 6)
        json.dump(data, open(cj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"  (cost.json नहीं लिख पाया: {type(e).__name__})")

    out = os.path.join(a.project, "frame-check.json")
    bad = [r for r in rows if r.get("matches") in ("no", "weak", "unknown")
           or (r.get("face_at_camera") == "yes" and not r.get("portrait"))
           or r.get("modern_marker") == "yes"]
    json.dump({"model": model, "tokens": spend, "beats": rows,
               "needs_change": [r["beat"] for r in bad]},
              open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n{len(rows)} beats में से {len(bad)} बदलने लायक़ | "
          f"{spend['prompt']}+{spend['completion']} tokens, ${spend['usd']:.5f} | {out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
