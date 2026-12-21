"""scene-plan.json (9:16) -> एक चलता-फिरता Short.

Shorts लंबी फ़िल्म का कटा हुआ टुकड़ा नहीं हैं. यहाँ पहला फ़्रेम ही सब कुछ है,
शब्द बड़े और बीच में रहते हैं, और एक मिनट से ऊपर जाना ख़तरा है: 60 सेकंड से
लंबे Short पर copyright का दावा आ जाए तो वह पूरी दुनिया में रुक जाता है.
इसलिए यहाँ हद 59 सेकंड है और उससे ऊपर यह script चलने से मना कर देती है.
"""
import argparse, html, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from veriova import captions as CAP          # noqa: E402

TMPL = ROOT / "templates" / "short" / "index.html.tmpl"
VENDOR = ROOT / "vendor"
MAX_SECONDS = 59.0
LEAD = 0.26          # clip शब्दों से ज़रा पहले आए, वरना कटाव देर से लगता है
SHORT_LINE = 26      # 9:16 में एक पंक्ति में इतने ही अक्षर आते हैं


def wrap(text, width=SHORT_LINE):
    """Shorts के बड़े अक्षरों के लिए अपनी तोड़-फोड़.

    लंबी फ़िल्म वाली हद (42 अक्षर) यहाँ नहीं चलती: परदा चौड़ाई में एक तिहाई है
    और अक्षर दोगुने बड़े, इसलिए पंक्ति आधी से भी छोटी रखनी पड़ती है. खड़ी जगह
    बहुत है, तो तीन पंक्तियाँ भी चल जाती हैं.
    """
    lines, now = [], ""
    for w in text.split():
        trial = f"{now} {w}".strip()
        if len(trial) <= width or not now:
            now = trial
        else:
            lines.append(now); now = w
    if now:
        lines.append(now)
    return lines


def dur(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--lang", default="en", choices=["en", "hi"],
                    help="captions किस ज़बान के मानकों पर बँटें")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    CAP.use(a.lang)
    sys.stdout.reconfigure(encoding="utf-8")

    pdir = Path(a.plan).parent
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    out = Path(a.out)
    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "vendor").mkdir(exist_ok=True)
    (out / "built").mkdir(exist_ok=True)

    words = json.loads((pdir / plan["words"]).read_text(encoding="utf-8"))["words"]
    total = round(words[-1]["e"] + 0.45, 3)
    if total > MAX_SECONDS:
        sys.exit(f"Short {total:.1f}s का है — हद {MAX_SECONDS}s. script छोटी करो.")

    # ---- आवाज़ ----
    shutil.copy2(pdir / plan["audio"], out / "assets" / plan["audio"])
    adur = round(dur(out / "assets" / plan["audio"]), 3)

    # ---- जो चीज़ इसी video के लिए बनी है ----
    # इस video की अपनी बनाई चीज़ें. Short उसी case की है, इसलिए लंबी फ़िल्म
    # के साथ बनी चीज़ें भी यहीं से उठती हैं — दोनों एक ही फ़ाइल साझा करते हैं.
    # देवनागरी वाला font हर project में जाना चाहिए, वरना hi में डिब्बे दिखेंगे
    fsrc = ROOT / "assets" / "fonts"
    if fsrc.is_dir():
        (out / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
        for f in fsrc.glob("*.ttf"):
            shutil.copy2(f, out / "assets" / "fonts" / f.name)
    for d in (pdir / "built", pdir.parent / "petrov" / "built"):
        for f in (d.glob("*.js") if d.is_dir() else []):
            shutil.copy2(f, out / "built" / f.name)
    for f in VENDOR.glob("*.js"):
        shutil.copy2(f, out / "vendor" / f.name)

    shelf = {}
    ev = pdir.parent / "petrov" / "evidence.json"      # ताक़ साझा है
    if ev.is_file():
        shelf = {s["id"]: s for s in json.loads(ev.read_text(encoding="utf-8"))["shelf"]}

    # ---- shots ----
    rows, tweens, windows, credits = [], [], [], []
    for i, s in enumerate(plan["shots"]):
        f, t = float(s["from"]), float(s["to"])
        start = round(max(0.0, f - (LEAD if i else 0)), 3)
        length = round(min(t, total) - start, 3)
        if s["use"] == "console":
            windows.append({"from": f, "to": t, "t0": s["t"][0], "t1": s["t"][1]})
            continue
        item = shelf.get(s["id"])
        if not item:
            print(f"  ! ताक़ में '{s['id']}' नहीं"); continue
        src = ROOT / item["file"]
        name = f"shot{i}{src.suffix}"
        shutil.copy2(src, out / "assets" / name)
        timing = (f'class="shot clip" id="shot{i}" data-start="{start}" '
                  f'data-duration="{length}" data-track-index="0" '
                  f'style="z-index:{i + 2}"')
        rows.append(f'    <video {timing} src="assets/{name}" muted playsinline></video>'
                    if item["kind"] == "clip" else
                    f'    <img {timing} src="assets/{name}" alt="">')
        tweens.append(f'tl.fromTo("#shot{i}", {{opacity:0}}, '
                      f'{{opacity:1, duration:0.34, ease:"power2.out"}}, {start});')
        # जड़ तस्वीर तीन सेकंड में मरी हुई लगती है. धीमा खिंचाव उसे साँस देता है
        # और नज़र को फ़्रेम में बाँधे रखता है.
        if item["kind"] == "photo":
            tweens.append(f'tl.fromTo("#shot{i}", {{scale:1.0}}, '
                          f'{{scale:1.11, duration:{length:.3f}, ease:"none"}}, {start});')
        credits.append({"shot": i, "id": s["id"], "source": item["source"],
                        "author": item["author"], "licence": item.get("license", "?"),
                        "page": item.get("page", "")})

    # console का canvas पूरी फ़िल्म भर रहता है, बस बीच-बीच में छिप जाता है —
    # एक ही WebGL परदा तीनों खिड़कियों में काम आता है.
    rows.insert(0, f'    <canvas class="shot clip" id="con" data-start="0" '
                   f'data-duration="{total}" data-track-index="0" style="z-index:1" '
                   f'width="1080" height="1920"></canvas>')
    for w in windows:
        tweens.append(f'tl.to("#con", {{opacity:1, duration:0.3}}, '
                      f'{max(0, w["from"] - 0.3):.3f});')
    # खिड़कियों के बीच canvas को ओझल करो
    edges = sorted(w["to"] for w in windows)
    for e in edges:
        if e < total - 0.1:
            tweens.append(f'tl.to("#con", {{opacity:0, duration:0.3}}, {e:.3f});')
    tweens.insert(0, 'gsap.set("#con", {opacity:1});')

    # ---- शब्द ----
    caps = CAP.split(words)
    cap_html = []
    for i, c in enumerate(caps):
        txt = html.escape(c["text"]).replace("\n", " ")
        body = "<br>".join(wrap(txt))
        cap_html.append(f'    <div class="cap clip" id="cap{i}" data-start="{c["s"]:.3f}" '
                        f'data-duration="{max(0.2, c["e"] - c["s"]):.3f}" '
                        f'data-track-index="2">{body}</div>')
        tweens.append(f'tl.fromTo("#cap{i}", {{opacity:0, y:16}}, '
                      f'{{opacity:1, y:0, duration:0.22, ease:"power2.out"}}, {c["s"]:.3f});')
    tweens.append(f'tl.fromTo("#rulefill", {{scaleX:0}}, '
                  f'{{scaleX:1, duration:{total}, ease:"none"}}, 0);')

    page = TMPL.read_text(encoding="utf-8")
    for k, v in {
        "__TOTAL__": f"{total}", "__TITLE__": plan.get("title", "VERIOVA"),
        "__CASE__": html.escape(plan.get("case", "")), "__AUDIO__": plan["audio"],
        "__AUDIO_DUR__": f"{adur}", "__SHOTS_HTML__": "\n".join(rows),
        "__CAPS_HTML__": "\n".join(cap_html),
        "__CONSOLE_JSON__": json.dumps(windows),
        "__TWEENS__": "\n".join(tweens),
    }.items():
        page = page.replace(k, v)

    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({"id": out.name, "name": out.name}),
                                   encoding="utf-8")
    shutil.copy2(ROOT / "projects" / "veriova-petrov" / "hyperframes.json",
                 out / "hyperframes.json")
    (out / "credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=1),
                                      encoding="utf-8")

    print(f"{out}/index.html  —  {total}s, {len(caps)} captions, "
          f"{len(rows) - 1} तस्वीरें, {len(windows)} console खिड़कियाँ")
    print(f"  cd {out}\n  npx hyperframes check\n  npx hyperframes render")


if __name__ == "__main__":
    main()
