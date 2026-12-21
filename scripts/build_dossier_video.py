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

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from veriova import captions as CAP  # noqa: E402
# खोज, "आज के निशान" की छानबीन और उतारना — सब एक ही जगह (veriova/stock.py),
# ताकि script लिखने से पहले भी वही चले (scripts/evidence.py) और build में भी.
from veriova.stock import (                       # noqa: E402
    UA, BANNED, modern, relevant, tokens, pixabay, search_cached,
    pathlib_suffix, _download, commons,
)

ROOT = Path(__file__).resolve().parent.parent
TOPO = ROOT / "data" / "countries-110m.json"
STYLE = ROOT / "styles" / "veriova.css"
TMPL = ROOT / "templates" / "dossier" / "index.html.tmpl"
FPS = 25             # render की frame दर; still clips इसी पर बनती हैं
LEAD = 0.30          # clip अपने beat से इतना पहले आना शुरू होती है (cross-dissolve)
FOCUS = (-98.0, 39.0)
ROUTES = [("London", -0.13, 51.51), ("Mexico City", -99.13, 19.43),
          ("Brasilia", -47.93, -15.78), ("Reykjavik", -21.94, 64.15)]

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


def read_env(path):
    out = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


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
    ap.add_argument("--lang", default="en", choices=["en", "hi"],
                    help="captions किस ज़बान के मानकों पर बँटें")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--min-luma", type=float, default=30.0)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--reuse-clips", action="store_true",
                    help="पहले से उतरी clips दोबारा इस्तेमाल करो (API न पुकारो)")
    a = ap.parse_args()
    CAP.use(a.lang)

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
    # देवनागरी वाला font साथ जाए, वरना --lang hi में डिब्बे दिखते हैं
    fsrc = ROOT / "assets" / "fonts"
    if fsrc.is_dir():
        (out / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
        for ttf in fsrc.glob("*.ttf"):
            shutil.copy2(ttf, out / "assets" / "fonts" / ttf.name)

    # libraries project के अंदर रख दो, ताकि यह folder अपने आप में पूरा रहे:
    # न CDN पर भरोसा, न render के वक़्त network की ज़रूरत.
    vend = out / "vendor"
    vend.mkdir(exist_ok=True)
    for f in sorted((ROOT / "vendor").glob("*.js")):
        shutil.copy2(f, vend / f.name)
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

    # ताक़ — अगर बनी हो. इसी को देखकर script लिखी गई थी.
    shelf = {}
    ev_file = Path(a.plan).parent / "evidence.json"
    if ev_file.is_file():
        try:
            shelf = {s["id"]: s
                     for s in json.loads(ev_file.read_text(encoding="utf-8"))["shelf"]}
            print(f"ताक़: {ev_file.name} — {len(shelf)} चीज़ें")
        except Exception as e:
            print(f"ताक़ पढ़ी नहीं गई: {type(e).__name__}")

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

        # ---- पहले ताक़ देखो ----
        # beat में "evidence" हो तो चुनाव पहले ही हो चुका है: script इसी तस्वीर
        # को देखकर लिखी गई थी (scripts/evidence.py). यहाँ खोजना नहीं है, उठाना है.
        # यही वह उलटा क्रम है जो "Petrov does not report it" को एक दुकान की
        # तस्वीर पर बैठने से रोकता है.
        ev_id = b.get("evidence")
        if ev_id:
            item = shelf.get(ev_id)
            if not item:
                notes.append(f"beat {i}: ताक़ में '{ev_id}' नहीं है — "
                             f"scripts/evidence.py दोबारा चलाओ")
                continue
            src = ROOT / item["file"]
            ok = (still(src.as_uri(), dest, want) if item["kind"] == "photo"
                  else fit(src, dest, want))
            if ok:
                b["has"] = True
                credits.append({"beat": i, "source": item["source"],
                                "author": item["author"],
                                "licence": item.get("license", "?"),
                                "page": item.get("page", ""), "file": dest.name,
                                "query": f"(ताक़: {ev_id})"})
                notes.append(f"beat {i}: ताक़ से — {ev_id} · {item['shows'][:46]}")
            else:
                notes.append(f"beat {i}: ताक़ वाली फ़ाइल नहीं बनी ({ev_id})")
            continue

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

    # captions का हिसाब veriova/captions.py में है, .srt वाली फ़ाइल के साथ साझा:
    # Netflix 42 अक्षर/20 cps, BBC 0.3s प्रति शब्द, HyperFrames की अपनी तलहटी.
    caps = CAP.split(words)
    LEAD_CAP = 0.26      # पंक्ति बोले जाने से ज़रा पहले आ जाए, जैसे असली subtitles
    starts = [round(c["s"] - LEAD_CAP, 3) for c in caps]
    lines_html, lines_json = [], []
    for i, cp in enumerate(caps):
        ws = cp["words"]
        brk = CAP.wrap_at(cp["text"])      # 42 अक्षर से चौड़ी पंक्ति screen से बाहर
        bits = []
        for j, w in enumerate(ws):
            if brk is not None and j == brk:
                bits.append("<br>")
            bits.append(f'<i>{html.escape(w["w"])}</i>'
                        if norm(w["w"]) in keys else html.escape(w["w"]))
        txt = " ".join(bits).replace(" <br> ", "<br>")
        lines_html.append(f'        <div class="line" id="L{i}">{txt}</div>')
        # ठीक अगली पंक्ति के आने तक, ताकि दोनों कभी एक साथ screen पर न हों
        end = starts[i + 1] if i + 1 < len(caps) else cp["e"] + 0.9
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
