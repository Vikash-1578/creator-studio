"""
scene-plan.json + word timestamps + audio  ->  Veriova "खुली फ़ाइल" video.

हर beat की अपनी B-roll clip, जो उस पल बोले गए शब्द से मेल खाती है; पूरी screen पर;
बीच में cross-dissolve. नक़्शा Three.js का असली 3D globe.

    python scripts/build_dossier_video.py plans/jfk-dossier.json -o projects/veriova-dossier

Style docs/veriova-style-guide.md से आता है, और उसका असली रूप styles/veriova.css है —
वही inline होकर composition में जाता है, इसलिए guide और video कभी अलग नहीं होते.
"""
import argparse, html, json, os, shutil, subprocess, sys
import urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPO = ROOT / "data" / "countries-110m.json"
STYLE = ROOT / "styles" / "veriova.css"
TMPL = ROOT / "templates" / "dossier" / "index.html.tmpl"
LEAD = 0.30          # clip अपने beat से इतना पहले आना शुरू होती है (cross-dissolve)
FOCUS = (-98.0, 39.0)
ROUTES = [("London", -0.13, 51.51), ("Mexico City", -99.13, 19.43),
          ("Brasilia", -47.93, -15.78), ("Reykjavik", -21.94, 64.15)]

# Pixabay बिना User-Agent की request को 403 देता है. जानबूझकर generic:
# इसमें user या project का नाम बाहर नहीं जाता.
UA = {"User-Agent": "Mozilla/5.0 (compatible; media-fetch/1.0)"}


STOP = {"the", "and", "with", "from", "into", "over", "slow", "motion", "footage",
        "video", "shot", "view", "background", "closeup", "close"}


def stem(w):
    """बहुत हल्की stemming — walking/walks -> walk. इससे ज़्यादा चालाकी की ज़रूरत नहीं."""
    if len(w) > 5 and w.endswith("ing"): return w[:-3]
    if len(w) > 4 and w.endswith("ed"):  return w[:-2]
    if len(w) > 4 and w.endswith("es"):  return w[:-2]
    if len(w) > 3 and w.endswith("s"):   return w[:-1]
    return w


def tokens(text):
    return {stem(w) for w in "".join(ch if ch.isalnum() else " " for ch in (text or "").lower()).split()
            if len(w) >= 4 and w not in STOP}


def relevant(query, text):
    """clip वाक़ई उसी विषय की है या नहीं.

    Pixabay कुछ न मिलने पर असंबंधित नतीजे लौटा देता है, इसलिए यह जाँच ज़रूरी है.
    शुरू में prefix से मिलाया था, पर वह बहुत ढीला निकला: "community" ने
    "communication" से और "working" ने "work" से मेल खा लिया, और typing तथा
    social-media की clips "volunteers working together" के लिए पास हो गईं.
    इसलिए अब पूरा शब्द (stem के बाद) मिलना चाहिए — और query जितनी लंबी,
    उतने ज़्यादा शब्द.
    """
    want = tokens(query)
    if not want:
        return True
    hits = want & tokens(text)
    return len(hits) >= max(1, (len(want) + 1) // 2)


def read_env(path):
    out = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def _download(url, dest):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as out:
            shutil.copyfileobj(r, out)
        return dest.is_file() and dest.stat().st_size > 0
    except Exception:
        return False


def pexels(key, query, dest, skip=0):
    url = ("https://api.pexels.com/videos/search?per_page=8&orientation=landscape"
           "&size=medium&query=" + urllib.parse.quote(query))
    try:
        req = urllib.request.Request(url, headers={"Authorization": key, **UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return None, f"Pexels failed: {type(e).__name__} {getattr(e, 'code', '')}".strip()
    vids = data.get("videos") or []
    if skip >= len(vids):
        return None, f"Pexels: no clip #{skip + 1} for {query!r}"
    v = vids[skip]
    if not relevant(query, (v.get("url", "") + " " + str(v.get("tags", ""))).replace("-", " ")):
        return None, f"Pexels: clip #{skip + 1} off-topic for {query!r}"
    files = [f for f in v.get("video_files", []) if (f.get("width") or 0) >= 1280]
    if not files:
        return None, "Pexels: nothing at 1280px+"
    f = sorted(files, key=lambda x: x.get("width", 0))[0]
    if not _download(f["link"], dest):
        return None, "Pexels: download failed"
    return dest, {"source": "Pexels", "author": (v.get("user") or {}).get("name", "unknown"),
                  "page": v.get("url", ""), "license": "Pexels License"}


def pixabay(key, query, dest, skip=0):
    url = ("https://pixabay.com/api/videos/?per_page=20&video_type=film"
           f"&key={urllib.parse.quote(key)}&q={urllib.parse.quote(query)}")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return None, f"Pixabay failed: {type(e).__name__} {getattr(e, 'code', '')}".strip()
    hits = (data.get("hits") or [])[skip:]
    if not hits:
        return None, f"Pixabay: no clip #{skip + 1} for {query!r}"
    for h in hits:
        tags = h.get("tags", "")
        if not relevant(query, tags + " " + h.get("pageURL", "").replace("-", " ")):
            continue
        for name in ("medium", "large", "small"):
            v = (h.get("videos") or {}).get(name) or {}
            if v.get("url") and (v.get("width") or 0) >= 1280:
                if not _download(v["url"], dest):
                    return None, "Pixabay: download failed"
                return dest, {"source": "Pixabay", "author": h.get("user", "unknown"),
                              "page": h.get("pageURL", ""), "tags": tags,
                              "license": "Pixabay Content License"}
    return None, f"Pixabay: nothing on-topic for {query!r}"


def mean_luma(path):
    """औसत चमक 0-255. metadata=print INFO पर लिखता है, इसलिए file=- से stdout पर लेते हैं."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vf",
         "scale=64:36,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
         "-f", "null", "-"], capture_output=True, text=True)
    vals = [float(l.split("=")[-1]) for l in r.stdout.splitlines() if "YAVG" in l and "=" in l]
    return sum(vals) / len(vals) if vals else -1.0


def fit(src, dest, seconds):
    """clip को ठीक उतने सेकंड, पूरे frame और बिना आवाज़. छोटी हो तो loop, बड़ी हो तो कटे."""
    r = subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(src),
        "-t", f"{seconds:.3f}", "-an",
        "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-g", "30", "-keyint_min", "30", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(dest)])
    return r.returncode == 0 and dest.is_file()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--min-luma", type=float, default=38.0)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--reuse-clips", action="store_true",
                    help="पहले से उतरी clips दोबारा इस्तेमाल करो (API न पुकारो)")
    a = ap.parse_args()

    for p in (Path(a.plan), TOPO, STYLE, TMPL):
        if not p.is_file():
            print(f"ERROR: missing {p}", file=sys.stderr); return 1
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    words = json.loads((ROOT / plan["words"]).read_text(encoding="utf-8"))["words"]

    out = Path(a.out)
    if out.exists() and not a.force:
        print(f"ERROR: {out} exists (use --force)", file=sys.stderr); return 1
    keep, old_credits = {}, {}
    if out.exists():
        # पुराने credits बचा लो: --reuse-clips में clip रह जाती थी पर उसका credit
        # गिर जाता था, और credits.json खाली निकलता था.
        cj = out / "credits.json"
        if cj.is_file():
            try:
                for e in json.loads(cj.read_text(encoding="utf-8")).get("clips", []):
                    old_credits[e.get("file", "")] = e
            except Exception:
                pass
        if a.reuse_clips:
            for f in (out / "assets").glob("shot*.mp4"):
                keep[f.name] = f.read_bytes()
        for child in out.iterdir():
            try:
                shutil.rmtree(child) if child.is_dir() else child.unlink()
            except PermissionError:
                print(f"WARNING: in use, left alone: {child}")
    (out / "assets").mkdir(parents=True, exist_ok=True)
    for n, data in keep.items():
        (out / "assets" / n).write_bytes(data)

    # ---- audio ----
    wav = out / "assets" / "vo.wav"
    if subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ROOT / plan["audio"]),
                       "-ar", "48000", "-ac", "2", str(wav)]).returncode != 0:
        print("ERROR: ffmpeg failed on audio", file=sys.stderr); return 1

    tail = float(plan.get("tail", 3.0))
    total = round(words[-1]["e"] + tail, 2)
    audio_dur = round(max(w["e"] for w in words) + 0.5, 2)

    # ---- beats: हर एक अपने शब्द से शुरू, अगले beat तक ----
    beats = plan["beats"]
    for i, b in enumerate(beats):
        b["s"] = 0.0 if i == 0 else round(words[b["word"]]["s"], 3)
        b["e"] = round(words[beats[i + 1]["word"]]["s"], 3) if i + 1 < len(beats) else total

    # ---- हर beat की clip ----
    env = read_env(ROOT / ".env")
    def keyof(n): return env.get(n, "") or os.environ.get(n, "")
    sources = [("PEXELS_API_KEY", pexels), ("PIXABAY_API_KEY", pixabay)]
    raw = out / "assets" / "_src"
    credits, notes = [], []
    for i, b in enumerate(beats):
        s0 = max(0.0, b["s"] - LEAD)
        # clip कभी composition से लंबी न हो, वरना render में कट जाती है
        b["vs"], b["vd"] = round(s0, 3), round(min(b["e"] + LEAD, total) - s0, 3)
        want = b["vd"]
        dest = out / "assets" / f"shot{i}.mp4"
        if dest.is_file() and a.reuse_clips:
            b["has"] = True
            prev = old_credits.get(dest.name)
            if prev:
                credits.append(prev)
                notes.append(f"beat {i}: पहले वाली clip रखी ({prev.get('source')} / "
                             f"{prev.get('author')})")
            else:
                notes.append(f"beat {i}: पहले वाली clip रखी, पर उसका credit दर्ज नहीं है "
                             f"-- credit पाने के लिए इसे --force से बिना --reuse-clips बनाओ")
            continue
        b["has"] = False
        tries = [b["query"]] + list(b.get("query_alt", []))
        for name, fn in sources:
            k = keyof(name)
            if not k:
                continue
            for qi, q in enumerate(tries):
              for attempt in range(8):
                got, meta = fn(k, q, raw, skip=attempt)
                if not got:
                    notes.append(f"beat {i} [{q}]: {meta}"); break
                if not fit(raw, dest, want):
                    notes.append(f"beat {i}: ffmpeg could not fit"); break
                lum = mean_luma(dest)
                if 0 <= lum < a.min_luma:
                    notes.append(f"beat {i}: clip #{attempt+1} too dark (luma {lum:.0f})")
                    continue
                b["has"] = True
                meta.update({"beat": i, "query": q, "file": dest.name, "luma": round(lum, 1)})
                credits.append(meta)
                notes.append(f"beat {i}: {meta['source']} / {meta['author']}, "
                             f"{want}s, luma {lum:.0f}, tags: {meta.get('tags','-')[:46]}")
                break
              if b["has"]:
                break
            if b["has"]:
                break
        if not b["has"]:
            notes.append(f"beat {i}: NO CLIP -- इस beat पर सिर्फ़ background रहेगा")
    try:
        raw.unlink(missing_ok=True)
    except OSError:
        pass

    # ---- HTML के टुकड़े ----
    shots, labels, stamps = [], [], []
    for i, b in enumerate(beats):
        if b.get("has"):
            shots.append(f'      <video id="shot{i}" class="v-shot" src="assets/shot{i}.mp4" '
                         f'muted data-start="{b["vs"]}" data-duration="{b["vd"]}" '
                         f'data-layout-allow-overflow></video>')
        if b.get("label"):
            labels.append(f'      <div id="lab{i}" class="v-label"><div class="body">'
                          f'<div class="l1">{html.escape(b["label"])}</div>'
                          f'<div class="l2">{html.escape(b.get("sub", ""))}</div>'
                          f'</div></div>')
        if b.get("stamp"):
            pos = b.get("stamp_at", "left:240px;top:470px")
            stamps.append(f'      <div id="stamp{i}" class="v-stamp" style="{pos}">'
                          f'{html.escape(b["stamp"])}</div>')

    keys = {k.strip(".,!?;:").lower() for k in plan.get("highlight", [])}
    def norm(s): return s.strip(".,!?;:").lower()
    spans = "\n          ".join(
        f'<span class="{"w key" if norm(w["w"]) in keys else "w"}" id="w{i}">'
        f'{html.escape(w["w"])}</span>' for i, w in enumerate(words))

    co = plan.get("callout", {})
    t_country = round(words[co.get("word", 0)]["s"], 3)
    t_ask2 = round(words[plan.get("routes_word", len(words) - 8)]["s"], 3)
    t_end = round(words[-1]["s"], 3)

    subs = {
        "__STYLE__": STYLE.read_text(encoding="utf-8"),
        "__TOTAL__": total, "__AUDIO_DUR__": audio_dur,
        "__TITLE__": html.escape(plan.get("title", "")),
        "__SUBTITLE__": html.escape(plan.get("subtitle", "")),
        "__SHOTS_HTML__": "\n".join(shots), "__LABELS_HTML__": "\n".join(labels),
        "__STAMPS_HTML__": "\n".join(stamps),
        "__WORDS_HTML__": spans,
        "__WORDS_JSON__": json.dumps([{"i": i, "s": w["s"], "e": w["e"]}
                                      for i, w in enumerate(words)]),
        "__BEATS_JSON__": json.dumps([{"i": i, "s": b["s"], "e": b["e"]} for i, b in enumerate(beats)]),
        "__TOPO__": json.dumps(json.loads(TOPO.read_text(encoding="utf-8")), separators=(",", ":")),
        "__T_COUNTRY__": t_country, "__T_ASK2__": t_ask2, "__T_END__": t_end,
        "__FOCUS_L__": FOCUS[0], "__FOCUS_P__": FOCUS[1],
        "__ROUTES__": json.dumps([[r[1], r[2]] for r in ROUTES]),
        "__EXHIBIT_CAP__": html.escape(co.get("cap", "Exhibit")),
        "__CHIP__": html.escape(co.get("chip", "")),
        "__CLOSE_SRC__": html.escape(plan.get("close", {}).get("src", "")),
        "__CLOSE_HL__": plan.get("close", {}).get("line", ""),
    }
    doc = TMPL.read_text(encoding="utf-8")
    for k, v in subs.items():
        doc = doc.replace(k, str(v))
    left = [k for k in subs if k in doc]
    if left:
        print(f"ERROR: unfilled placeholders {left}", file=sys.stderr); return 1

    (out / "index.html").write_text(doc, encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({"id": out.name, "name": out.name}, indent=1), encoding="utf-8")
    (out / "hyperframes.json").write_text(json.dumps({
        "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
        "media": {"autoProxy": True}}, indent=2), encoding="utf-8")
    (out / "scene-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    # credits screen पर कभी नहीं जाते -- सिर्फ़ यहाँ और YouTube description में
    (out / "credits.json").write_text(json.dumps(
        {"note": "On-screen credits are never shown; use these in the video description.",
         "clips": credits}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"project: {out.resolve()}")
    print(f"{len(words)} words | {total}s | {len(beats)} beats | "
          f"map @ {t_country}s | routes @ {t_ask2}s")
    for n in notes:
        print("  - " + n)
    print(f"\nnext:\n  cd {out}\n  npx hyperframes check\n  npx hyperframes render")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
