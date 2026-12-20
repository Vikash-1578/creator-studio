"""
scene-plan.json + word timestamps + audio  ->  Veriova "खुली फ़ाइल" video.

हर beat की अपनी B-roll clip, जो उस पल बोले गए शब्द से मेल खाती है; पूरी screen पर;
बीच में cross-dissolve. नक़्शा Three.js का असली 3D globe.

    python scripts/build_dossier_video.py plans/jfk-dossier.json -o projects/veriova-dossier

Style docs/veriova-style-guide.md से आता है, और उसका असली रूप styles/veriova.css है —
वही inline होकर composition में जाता है, इसलिए guide और video कभी अलग नहीं होते.
"""
import argparse, hashlib, html, json, os, re, shutil, subprocess, sys, time
import urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPO = ROOT / "data" / "countries-110m.json"
STYLE = ROOT / "styles" / "veriova.css"
TMPL = ROOT / "templates" / "dossier" / "index.html.tmpl"
FPS = 25             # render की frame दर; still clips इसी पर बनती हैं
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


def _plain(w):
    return "".join(ch for ch in w.lower() if ch.isalnum())


def find_at(words, phrase, what="beat"):
    """script में से वाक्यांश ढूँढकर उसका शब्द-नंबर लौटाओ.

    16 beats को शब्द-नंबर से लिखना ग़लती को न्यौता है. plan में सीधे वही शब्द
    लिखे जाते हैं जो उस पल बोले जाते हैं, और यह उन्हें ढूँढ लेती है.
    """
    want = [_plain(x) for x in phrase.split() if _plain(x)]
    if not want:
        raise SystemExit(f"{what}: खाली वाक्यांश")
    flat = [_plain(w["w"]) for w in words]
    for i in range(len(flat) - len(want) + 1):
        if flat[i:i + len(want)] == want:
            return i
    raise SystemExit(f"{what}: script में यह नहीं मिला -> {phrase!r}")


def word_index(words, spec, what="beat"):
    """plan में या तो \"word\": 12 हो, या \"at\": \"Shortly after midnight\"."""
    if isinstance(spec, int):
        return spec
    return find_at(words, str(spec), what)


def caption_lines(words, max_words=8, max_gap=0.75, max_len=4.2, cap=14):
    """शब्दों को पढ़ने लायक़ पंक्तियों में बाँटो — एक बार screen पर एक ही पंक्ति.

    HyperFrames का नियम: पंक्ति कम से कम 0.5 + 0.3 x शब्द सेकंड रहे. आवाज़ कभी-कभी
    इससे तेज़ बोल जाती है, इसलिए जो पंक्ति अपनी गिनती पूरी नहीं करती उसे अगली के
    साथ जोड़ दिया जाता है — जोड़ने से समय बढ़ता है गिनती से ज़्यादा, इसलिए यह
    ठहरता है, घटता नहीं.
    """
    def floor(n):
        return 0.5 + 0.3 * n

    lines, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words
                    or w["s"] - cur[-1]["e"] > max_gap
                    or w["e"] - cur[0]["s"] > max_len
                    or cur[-1]["w"].endswith((".", "?", "!", ":"))):
            lines.append(cur); cur = []
        cur.append(w)
    if cur:
        lines.append(cur)

    merged, i = [], 0
    while i < len(lines):
        ln = lines[i]
        while (i + 1 < len(lines) and len(ln) + len(lines[i + 1]) <= cap
               and (lines[i + 1][0]["s"] - ln[0]["s"]) < floor(len(ln))):
            i += 1
            ln = ln + lines[i]
        merged.append(ln)
        i += 1
    return merged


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


# आज की दुनिया के निशान. style guide §5a कहता है कि ये 1983 की फ़ाइल का भ्रम
# तोड़ देते हैं, पर अब तक यह नियम सिर्फ़ लिखा था — clip चुनते समय लागू नहीं होता था.
# frame-जाँच ने पकड़ा: "Petrov does not report it" पर नेलपॉलिश लगे हाथ में
# smartphone, "the satellite system was new" पर hoodie पहने coder.
BANNED = {
    "smartphone", "iphone", "android", "mobilephone", "cellphone", "laptop",
    "notebook", "keyboard", "tablet", "touchscreen", "headphones", "earphones",
    "office", "business", "businessman", "businesswoman", "meeting", "startup",
    "coding", "code", "programming", "programmer", "developer", "software",
    "website", "internet", "socialmedia", "app", "selfie", "influencer",
    "graffiti", "streetart", "tattoo", "sneakers", "jeans", "hoodie",
    "shopping", "supermarket", "traffic", "highway", "drone", "fitness",
    "yoga", "coffeeshop", "cafe", "restaurant", "wedding", "party",
}


def modern(tags, page=""):
    """क्या इस clip में आज की दुनिया झाँक रही है?"""
    words = {"".join(ch for ch in w.lower() if ch.isalnum())
             for w in (tags + " " + page.replace("-", " ").replace("/", " ")).split()}
    return sorted(words & BANNED)


CACHE = ROOT / "cache" / "pixabay"
CACHE_HOURS = 24


def search_cached(key, query):
    """Pixabay का जवाब 24 घंटे रख लो.

    एक video कई बार बनती है — query बदलती नहीं, पर हर बार वही खोज दोबारा जाती है.
    Pixabay की रोज़ की सीमा है (100 requests / मिनट), और बिना वजह इंतज़ार भी होता है.
    जवाब में clip के पते होते हैं, key नहीं — इसलिए cache में कुछ गोपनीय नहीं जाता.
    """
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (hashlib.sha1(query.encode("utf-8")).hexdigest()[:16] + ".json")
    if f.is_file() and (time.time() - f.stat().st_mtime) < CACHE_HOURS * 3600:
        try:
            return json.loads(f.read_text(encoding="utf-8")), True
        except json.JSONDecodeError:
            pass              # बिगड़ी हुई फ़ाइल — दोबारा माँग लो
    url = ("https://pixabay.com/api/videos/?per_page=20&video_type=film"
           f"&key={urllib.parse.quote(key)}&q={urllib.parse.quote(query)}")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    f.write_text(json.dumps(data), encoding="utf-8")
    return data, False


def pixabay(key, query, dest, skip=0, used=()):
    try:
        data, _hit = search_cached(key, query)
    except Exception as e:
        return None, f"Pixabay failed: {type(e).__name__} {getattr(e, 'code', '')}".strip()
    hits = (data.get("hits") or [])[skip:]
    if not hits:
        return None, f"Pixabay: no clip #{skip + 1} for {query!r}"
    for h in hits:
        if h.get("pageURL", "") in used:
            continue          # यह clip किसी और beat पर पहले ही चल चुकी है
        tags = h.get("tags", "")
        page = h.get("pageURL", "")
        hit = modern(tags, page)
        if hit:
            continue          # आज की चीज़ें — 1983 की फ़ाइल में नहीं चलेंगी
        if not relevant(query, tags + " " + page.replace("-", " ")):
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


def pathlib_suffix(url):
    """तस्वीर के पते से उसका extension, वरना .jpg."""
    tail = url.split("?")[0].rsplit("/", 1)[-1]
    ext = ("." + tail.rsplit(".", 1)[-1].lower()) if "." in tail else ""
    return ext if ext in (".jpg", ".jpeg", ".png", ".webp") else ".jpg"


def still(url, dest, seconds):
    """एक तस्वीर से clip बनाओ — फ़ाइल में लगी फ़ोटो की तरह.

    जब script में किसी असली आदमी का नाम आता है, तो stock footage से काम नहीं
    चलता: दर्शक उसी का चेहरा चाहता है. ऐसी तस्वीरें Wikimedia Commons से आती
    हैं, खुली licence वाली, और credit credits.json में दर्ज होता है.

    छोटी तस्वीर को खींचकर पूरी screen पर डालने से वह धुंधली लगती है. इसलिए पीछे
    उसी तस्वीर की धुँधली, दबी हुई परत और बीच में असली तस्वीर — जैसे किसी ने
    फ़ाइल में फ़ोटो चिपका दी हो. साथ में बहुत धीमा zoom, ताकि frame मरा हुआ न लगे.
    """
    # raw एक फ़ाइल है, folder नहीं — इसलिए तस्वीर clip के बग़ल में उतारी जाती है
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = dest.with_name(dest.stem + "_src" + pathlib_suffix(url))
    if not src.is_file():
        _download(url, src)
    frames = max(2, int(round(seconds * FPS)))
    vf = (
        "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
        "gblur=sigma=30,eq=brightness=-0.16:saturation=0.5[bg];"
        # 2016 की रंगीन फ़ोटो 1983 की फ़ाइल में चुभती है — हरी घास, नीला आसमान,
        # और बाक़ी film गहरे सीपिया में. इसलिए तस्वीर को भी वही रंग दिया जाता है:
        # रंग दबाकर, हल्का गर्म, किनारे गहरे. चेहरा साफ़ रहे, बस ज़माना बदल जाए.
        "[0:v]scale=-2:840:flags=lanczos,"
        "eq=saturation=0.20:contrast=1.10:brightness=-0.03,"
        "colorbalance=rs=0.10:gs=0.02:bs=-0.10:rm=0.06:bm=-0.06,"
        "vignette=PI/4.5,"
        "pad=iw+14:ih+14:7:7:color=0xC9BFA6[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,"
        f"zoompan=z='min(zoom+0.00035,1.06)':d={frames}:"
        "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=" + str(FPS) +
        ",format=yuv420p"
    )
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(src),
                    "-t", f"{seconds:.3f}", "-filter_complex", vf,
                    "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                    "-an", str(dest)], check=True)
    return dest.is_file()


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
    ap.add_argument("--min-luma", type=float, default=30.0)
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
    # slot media से लंबा हुआ तो render उसे काट देता है; इसलिए असली लंबाई ही लो
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(wav)], capture_output=True, text=True)
    audio_dur = round(float(r.stdout.strip()), 2) if r.stdout.strip() else \
        round(max(w["e"] for w in words) + 0.5, 2)

    # ---- beats: हर एक अपने शब्द से शुरू, अगले beat तक ----
    beats = plan["beats"]
    for i, b in enumerate(beats):
        b["wi"] = word_index(words, b.get("word", b.get("at")), f"beat {i}")
    for i, b in enumerate(beats):
        b["s"] = 0.0 if i == 0 else round(words[b["wi"]]["s"], 3)
        b["e"] = round(words[beats[i + 1]["wi"]]["s"], 3) if i + 1 < len(beats) else total

    # ---- हर beat की clip ----
    env = read_env(ROOT / ".env")
    def keyof(n): return env.get(n, "") or os.environ.get(n, "")
    # Pexels अपनी API key नहीं देता, इसलिए B-roll का एकमात्र स्रोत Pixabay है.
    sources = [("PIXABAY_API_KEY", pixabay)]
    raw = out / "assets" / "_src"
    credits, notes = [], []
    # एक ही footage दो beats पर दिखे तो film सस्ती लगती है, और दर्शक को लगता है
    # कहानी वहीं लौट आई. इसलिए हर चुनी हुई clip यहाँ दर्ज होती है.
    used = {e.get("page") for e in old_credits.values() if e.get("page")}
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
                if prev.get("page"):
                    used.add(prev["page"])
                notes.append(f"beat {i}: पहले वाली clip रखी ({prev.get('source')} / "
                             f"{prev.get('author')})")
            else:
                notes.append(f"beat {i}: पहले वाली clip रखी, पर उसका credit दर्ज नहीं है "
                             f"-- credit पाने के लिए इसे --force से बिना --reuse-clips बनाओ")
            continue
        b["has"] = False
        # असली आदमी का नाम लिया जा रहा हो तो stock footage नहीं चलती — वहाँ
        # beat में "image" होता है, खुली licence वाली तस्वीर का सीधा पता.
        img = b.get("image")
        if img:
            if still(img["url"], dest, want):
                b["has"] = True
                meta = {"beat": i, "source": img.get("source", "Wikimedia Commons"),
                        "author": img.get("author", "?"), "licence": img.get("licence", "?"),
                        "page": img.get("page", img["url"]), "file": dest.name,
                        "query": "(तस्वीर)"}
                credits.append(meta)
                notes.append(f"beat {i}: तस्वीर — {meta['author']} / {meta['licence']}")
            else:
                notes.append(f"beat {i}: तस्वीर नहीं बनी")
            continue
        tries = [b["query"]] + list(b.get("query_alt", []))
        for name, fn in sources:
            k = keyof(name)
            if not k:
                continue
            for qi, q in enumerate(tries):
              for attempt in range(8):
                got, meta = fn(k, q, raw, skip=attempt, used=used)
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
                if meta.get("page"):
                    used.add(meta["page"])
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

    keys = {k.strip(".,!?;:\u201c\u201d").lower() for k in plan.get("highlight", [])}
    def norm(s): return s.strip(".,!?;:\u201c\u201d").lower()

    lines = caption_lines(words)
    LEAD_CAP = 0.26      # पंक्ति बोले जाने से ज़रा पहले आ जाए, जैसे असली subtitles
    starts = [round(ln[0]["s"] - LEAD_CAP, 3) for ln in lines]
    lines_html, lines_json = [], []
    for i, ln in enumerate(lines):
        txt = " ".join(
            (f'<i>{html.escape(w["w"])}</i>' if norm(w["w"]) in keys else html.escape(w["w"]))
            for w in ln)
        lines_html.append(f'        <div class="line" id="L{i}">{txt}</div>')
        # ठीक अगली पंक्ति के आने तक, ताकि दोनों कभी एक साथ screen पर न हों
        end = starts[i + 1] if i + 1 < len(lines) else ln[-1]["e"] + 0.9
        end = min(end, ln[-1]["e"] + 1.6)
        lines_json.append({"i": i, "s": starts[i], "e": round(end, 3)})

    turns_html, turns_json = [], []
    for i, tn in enumerate(plan.get("turns", [])):
        ts = round(words[word_index(words, tn.get("word", tn.get("at")), f"turn {i}")]["s"], 3)
        turns_html.append(f'      <div id="turn{i}" class="v-turn"><i></i>'
                          f'<b>{html.escape(tn["text"])}</b></div>')
        turns_json.append({"i": i, "s": round(ts - 2.35, 3)})

    co = plan.get("callout", {})
    t_country = round(words[word_index(words, co.get("word", co.get("at", 0)), "callout")]["s"], 3)
    t_ask2 = round(words[word_index(words, plan.get("routes_word",
                   plan.get("routes_at", len(words) - 8)), "routes")]["s"], 3)
    t_end = round(words[-1]["s"], 3)
    # exhibit panel कब जाए: plan में "until" हो तो वहाँ, वरना video के अंत तक
    t_exh_out = (round(words[word_index(words, co["until"], "callout until")]["s"] + 1.2, 3)
                 if co.get("until") else round(t_end + 0.6, 3))

    subs = {
        "__STYLE__": STYLE.read_text(encoding="utf-8"),
        "__TOTAL__": total, "__AUDIO_DUR__": audio_dur,
        "__TITLE__": html.escape(plan.get("title", "")),
        "__SUBTITLE__": html.escape(plan.get("subtitle", "")),
        "__SHOTS_HTML__": "\n".join(shots), "__LABELS_HTML__": "\n".join(labels),
        "__STAMPS_HTML__": "\n".join(stamps),
        "__LINES_HTML__": "\n".join(lines_html),
        "__LINES_JSON__": json.dumps(lines_json, separators=(",", ":")),
        "__TURNS_HTML__": "\n".join(turns_html),
        "__TURNS_JSON__": json.dumps(turns_json, separators=(",", ":")),
        "__UNUSED_WORDS__": json.dumps([{"i": i, "s": w["s"], "e": w["e"]}
                                      for i, w in enumerate(words)]),
        "__BEATS_JSON__": json.dumps([{"i": i, "s": b["s"], "e": b["e"]} for i, b in enumerate(beats)]),
        "__TOPO__": json.dumps(json.loads(TOPO.read_text(encoding="utf-8")), separators=(",", ":")),
        "__T_COUNTRY__": t_country, "__T_ASK2__": t_ask2, "__T_END__": t_end,
        "__T_EXH_OUT__": t_exh_out,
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
