"""
Documentary demo: word-synced captions + D3/Natural Earth globe + Pexels B-roll slot.

README के visual sources: (1) Pexels/Pixabay B-roll, (3) D3 + Natural Earth globe,
(4) HTML archive card, (5) inline icons. Hard rule: screen पर वही, जो उस पल बोला जा रहा है.

    python scripts/build_map_video.py cache/jfk-words.json cache/jfk.flac -o projects/veriova-map

PEXELS_API_KEY अगर .env में है तो असली B-roll clip उतर जाएगा; नहीं है तो उसकी जगह
साफ़ placeholder लगेगा और script बता देगी कि key डालनी है.
"""
import argparse, html, json, os, shutil, subprocess, sys
import urllib.parse, urllib.request
from pathlib import Path as pathlib_Path

# Pixabay बिना User-Agent वाली request को 403 (code 1010) देता है.
# जानबूझकर generic: इसमें user या project का नाम नहीं जाता.
UA = {"User-Agent": "Mozilla/5.0 (compatible; media-fetch/1.0)"}
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPO = ROOT / "data" / "countries-110m.json"
TAIL = 3.0   # closing card को पढ़ने लायक देर तक टिकना है

# globe एक बार में यहीं आकर रुकता है: USA
FOCUS = (-98.0, 39.0)
ROUTES = [("London", -0.13, 51.51), ("Mexico City", -99.13, 19.43),
          ("Brasilia", -47.93, -15.78), ("Reykjavik", -21.94, 64.15)]


def read_env(path: Path) -> dict:
    out = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def _download(url: str, dest: pathlib_Path) -> bool:
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as out:
            shutil.copyfileobj(r, out)
        return dest.is_file() and dest.stat().st_size > 0
    except Exception:
        return False


def fetch_pexels_broll(key: str, query: str, dest, skip: int = 0):
    """Pexels से एक landscape clip. लौटाता है (file, credit) या (None, reason)."""
    url = ("https://api.pexels.com/videos/search?per_page=5&orientation=landscape"
           "&size=medium&query=" + urllib.parse.quote(query))
    req = urllib.request.Request(url, headers={"Authorization": key, **UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return None, f"Pexels API call failed: {type(e).__name__}"
    vids = data.get("videos") or []
    if not vids:
        return None, f"Pexels has no clip for {query!r}"
    if skip >= len(vids):
        return None, f"Pexels: {skip + 1}वाँ clip नहीं है"
    v = vids[skip]
    files = [f for f in v.get("video_files", []) if (f.get("width") or 0) >= 1280]
    if not files:
        return None, "Pexels: no clip at 1280px or wider"
    f = sorted(files, key=lambda x: x.get("width", 0))[0]
    if not _download(f["link"], dest):
        return None, "Pexels: clip download failed"
    return dest, f"B-roll: {v.get('user', {}).get('name', 'unknown')} / Pexels"


def fetch_pixabay_broll(key: str, query: str, dest, skip: int = 0):
    """Pixabay से एक landscape clip. लौटाता है (file, credit) या (None, reason)."""
    url = ("https://pixabay.com/api/videos/?per_page=10&video_type=film"
           f"&key={urllib.parse.quote(key)}&q={urllib.parse.quote(query)}")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        code = getattr(e, "code", "")
        return None, f"Pixabay API call failed: {type(e).__name__} {code}".strip()
    hits = data.get("hits") or []
    if not hits:
        return None, f"Pixabay has no clip for {query!r}"
    hits = hits[skip:]
    if not hits:
        return None, f"Pixabay: {skip + 1}वाँ clip नहीं है"
    best = None
    for h in hits:  # चौड़ाई >= 1280 वाला सबसे छोटा variant
        for name in ("medium", "large", "small"):
            v = (h.get("videos") or {}).get(name) or {}
            if v.get("url") and (v.get("width") or 0) >= 1280:
                best = (h, v); break
        if best: break
    if not best:
        return None, "Pixabay: no clip at 1280px or wider"
    h, v = best
    if not _download(v["url"], dest):
        return None, "Pixabay: clip download failed"
    return dest, f"B-roll: {h.get('user', 'unknown')} / Pixabay"


def mean_luma(path) -> float:
    """clip की औसत चमक (0-255). काली या लगभग-काली footage पकड़ने के लिए."""
    # metadata=print log पर INFO स्तर पर लिखता है, जिसे -v error दबा देता है;
    # file=- उसे सीधे stdout पर भेजता है, इसलिए यह भरोसेमंद है.
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vf",
         "scale=64:36,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
         "-f", "null", "-"], capture_output=True, text=True)
    vals = [float(l.split("=")[-1]) for l in r.stdout.splitlines()
            if "YAVG" in l and "=" in l]
    return sum(vals) / len(vals) if vals else -1.0


def fit_broll(src, dest, seconds: float, w: int = 1680, h: int = 1080) -> bool:
    """clip को ठीक उतने सेकंड, सही frame और बिना आवाज़ का बना देता है.
    छोटा हो तो loop; बड़ा हो तो काट देता है - ताकि render में कभी काला न पड़े."""
    r = subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(src),
        "-t", f"{seconds:.3f}", "-an",
        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,"
               f"crop={w}:{h},fps=30",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-g", "30", "-keyint_min", "30",   # घने keyframes: Studio में seeking तेज़
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dest)])
    return r.returncode == 0 and dest.is_file()


def main() -> int:
    try:  # Windows console is cp1252; our messages are Hindi+English
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("words"); ap.add_argument("audio")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--broll-query", default="crowd people walking street")
    ap.add_argument("--min-luma", type=float, default=38.0,
                    help="इससे ज़्यादा काली clip रद्द (0-255 औसत चमक)")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    for p in (Path(a.words), Path(a.audio), TOPO):
        if not p.is_file():
            print(f"ERROR: not found: {p}", file=sys.stderr); return 1

    words = json.loads(Path(a.words).read_text(encoding="utf-8"))["words"]
    out = Path(a.out)
    if out.exists():
        if not a.force:
            print(f"ERROR: {out} exists (use --force)", file=sys.stderr); return 1
        # Windows: एक खुला Chrome/preview folder का handle पकड़े रह सकता है, इसलिए
        # folder न हटाकर उसके अंदर का सामान हटाते हैं.
        for child in out.iterdir():
            try:
                shutil.rmtree(child) if child.is_dir() else child.unlink()
            except PermissionError:
                print(f"WARNING: could not remove {child} (in use) - leaving it")
    (out / "assets").mkdir(parents=True, exist_ok=True)

    # ---- audio ----
    wav = out / "assets" / "vo.wav"
    if subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.audio,
                       "-ar", "48000", "-ac", "2", str(wav)]).returncode != 0:
        print("ERROR: ffmpeg failed on the audio", file=sys.stderr); return 1

    # ---- timings (B-roll को इन्हीं की ज़रूरत है) ----
    total = round(words[-1]["e"] + TAIL, 2)
    audio_dur = round(max(w["e"] for w in words) + 0.5, 2)
    T_AMER = words[4]["s"]      # "Americans" -> B-roll आता है
    T_COUNTRY = words[9]["s"]   # "country"   -> USA लाल
    T_ASK2 = words[14]["s"]     # दूसरा "ask" -> routes
    T_END = words[21]["s"]      # आख़िरी शब्द -> archive card

    # ---- B-roll: जिसकी key हो, वही source ----
    env = read_env(ROOT / ".env")
    def keyof(n): return env.get(n, "") or os.environ.get(n, "")
    raw = out / "assets" / "_broll_src"
    broll, credit, notes = None, "", []
    for name, fn in (("PEXELS_API_KEY", fetch_pexels_broll),
                     ("PIXABAY_API_KEY", fetch_pixabay_broll)):
        k = keyof(name)
        if not k:
            notes.append(f"{name} खाली है"); continue
        need = round(total + 0.3, 2)
        for attempt in range(3):     # एक काली clip चुपचाप न घुसे
            got, msg = fn(k, a.broll_query, raw, skip=attempt)
            if not got:
                notes.append(msg); break
            if not fit_broll(raw, out / "assets" / "broll.mp4", need):
                notes.append(f"{name}: ffmpeg clip को ढाल नहीं सका"); break
            luma = mean_luma(out / "assets" / "broll.mp4")
            if luma >= 0 and luma < a.min_luma:
                notes.append(f"{name}: clip #{attempt + 1} बहुत काली (luma {luma:.0f} "
                             f"< {a.min_luma:.0f}) — अगली देखता हूँ")
                continue
            broll, credit = "broll.mp4", msg
            notes.append(f"{name}: clip #{attempt + 1}, {need}s, luma {luma:.0f}")
            break
        break
    try:
        raw.unlink(missing_ok=True)
    except OSError:
        pass

    KEYS = {"americans", "country", "country."}
    def norm(s): return s.strip(".,!?;:").lower()
    spans = "\n          ".join(
        f'<span class="{"w key" if norm(w["w"]) in {norm(k) for k in KEYS} else "w"}" '
        f'id="w{i}">{html.escape(w["w"])}</span>' for i, w in enumerate(words))
    wjson = json.dumps([{"i": i, "s": w["s"], "e": w["e"]} for i, w in enumerate(words)])

    topo = json.dumps(json.loads(TOPO.read_text(encoding="utf-8")), separators=(",", ":"))


    # #scene-main अब untimed wrapper है, इसलिए video अपना data-start रख सकता है
    # (दो timed elements का घोंसला lint तोड़ता था). clip पूरी film जितना लंबा है.
    broll_html = ((f'<video id="broll" src="assets/{broll}" muted data-layout-allow-overflow '
                   f'data-start="0" data-duration="{total}"></video>') if broll else
                  '<div id="broll-ph"><div class="ph-ic">'
                  '<svg viewBox="0 0 24 24" width="54" height="54" fill="none" stroke="currentColor" '
                  'stroke-width="1.6"><path d="m22 8-6 4 6 4V8Z"/>'
                  '<rect x="2" y="6" width="14" height="12" rx="2"/></svg></div>'
                  '<div class="ph-t">B-ROLL SLOT</div>'
                  '<div class="ph-s">Pexels &mdash; .env में PEXELS_API_KEY डालते ही यहाँ असली clip आ जाएगा</div></div>')

    tmpl = ROOT / "templates" / "map-doc" / "index.html.tmpl"
    if not tmpl.is_file():
        print(f"ERROR: template missing: {tmpl}", file=sys.stderr); return 1
    doc = tmpl.read_text(encoding="utf-8")
    subs = {"__TOTAL__": total, "__AUDIO_DUR__": audio_dur, "__WORDS_HTML__": spans,
            "__WORDS_JSON__": wjson, "__TOPO__": topo, "__BROLL_HTML__": broll_html,
            "__CREDIT__": html.escape(credit) if credit else "D3 &middot; Natural Earth (public domain)",
            "__T_AMER__": T_AMER, "__T_COUNTRY__": T_COUNTRY, "__T_ASK2__": T_ASK2,
            "__T_END__": T_END, "__FOCUS_L__": -FOCUS[0], "__FOCUS_P__": -FOCUS[1],
            "__ROUTES__": json.dumps([[r[1], r[2]] for r in ROUTES])}
    for k, v in subs.items():
        doc = doc.replace(k, str(v))
    leftover = [k for k in subs if k in doc]
    if leftover:
        print(f"ERROR: unfilled placeholders {leftover}", file=sys.stderr); return 1

    (out / "index.html").write_text(doc, encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({"id": out.name, "name": out.name}, indent=1), encoding="utf-8")
    (out / "hyperframes.json").write_text(json.dumps({
        "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
        "media": {"autoProxy": True}}, indent=2), encoding="utf-8")

    print(f"project: {out.resolve()}")
    print(f"{len(words)} words | {total}s | globe focus USA @ {T_COUNTRY}s | routes @ {T_ASK2}s")
    print("B-roll: " + (f"{broll}  ({credit})" if broll else "PLACEHOLDER"))
    for n in notes:
        print("  - " + n)
    if not broll:
        print("\n>> असली B-roll के लिए .env में PEXELS_API_KEY या PIXABAY_API_KEY डालकर यह command दोबारा चलाएँ (--force के साथ).")
    print(f"\nnext:\n  cd {out}\n  npx hyperframes check\n  npx hyperframes render")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
