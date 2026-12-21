"""script लिखने से **पहले** देखो कि किस चीज़ की तस्वीर सचमुच मौजूद है.

**यह क्रम क्यों बदला.** अब तक हम script पहले लिखते थे, footage बाद में ढूँढते
थे, और जो नहीं मिलता उसकी जगह कुछ भी लग जाता था — "Petrov does not report it"
एक दुकान की तस्वीर पर, "the satellite system was new" hoodie पहने coder पर.
`check_frames.py` बाद में यह पकड़ता ज़रूर है, पर तब तक script लिखी जा चुकी होती
है और बदलने की गुंजाइश नहीं बचती.

Vox इसे उल्टा करता है: पहले सबूत ढूँढो, फिर उसी पर वाक्य लिखो. उनकी producer
Estelle Caswell का नियम यही है — narrator जो कहे, वह दिखना चाहिए. और यही वजह है
कि उनका explainer हर दस सेकंड में "जादू" नहीं ढूँढता.

यह script वही पहला क़दम है. विषय और ज़रूरतों की सूची लेकर:

1. Pixabay (footage) और Wikimedia Commons (असली लोग, असली जगहें) पर खोजता है
2. हर उम्मीदवार उतारकर उसका एक frame vision model को दिखाता है
3. पूछता है कि यह **सचमुच दिखाता क्या है** — न कि किसी वाक्य से मेल खाता है या
   नहीं, क्योंकि अभी वाक्य लिखा ही नहीं गया
4. `evidence.json` में एक "ताक़" बनाता है, जिसे देखकर script लिखी जाती है

फिर scene-plan के beat `query` नहीं, `evidence` id रखते हैं — यानी चुनाव पहले
हो चुका होता है, build के वक़्त खोज नहीं होती.

    python scripts/evidence.py plans/petrov/needs.json
    python scripts/evidence.py plans/petrov/needs.json --shelf    # सिर्फ़ दिखाओ
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from veriova import stock, vision                      # noqa: E402

CACHE = ROOT / "cache" / "evidence"

ASK = """You are a documentary researcher looking at one frame of stock footage
or one photograph. Nobody has written the script yet. Your job is to say plainly
what is actually in the picture, so a writer can decide what sentence it could
carry.

Do not guess at intent. Describe only what is visible.

Answer ONLY with a JSON object, no other text:
{{"shows": "<one plain sentence: what is in the picture>",
  "setting": "<two or three words: where this is>",
  "era": "<period|timeless|modern> - does it look like a specific decade, no
          particular time, or clearly today?>",
  "modern_marker": "<none, or name the thing: a phone, a laptop, a logo, a car,
          a sign in English, a screen interface>",
  "face_at_camera": "<yes|no> - does anyone look straight into the lens?",
  "mood": "<two or three words: dark, tense, calm, bright, bleak>",
  "could_carry": "<one short phrase: the kind of line this picture could sit under>"}}

The film it is for: {topic}. It is set in {era}."""


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def frame_of(src, dest, at=None):
    """video के बीच से एक frame, या तस्वीर को ही छोटा करके."""
    if src.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
        r = run(["ffmpeg", "-y", "-v", "error", "-i", str(src),
                 "-vf", "scale='min(1024,iw)':-2", "-q:v", "4", str(dest)])
        return dest.is_file() and dest.stat().st_size > 0
    d = duration(src)
    at = at if at is not None else max(0.2, d / 2)
    r = run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(src),
             "-frames:v", "1", "-vf", "scale=1024:-2", "-q:v", "4", str(dest)])
    return dest.is_file() and dest.stat().st_size > 0


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:40] or "x"


def read_env(path=ROOT / ".env"):
    out = {}
    if Path(path).is_file():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def show_shelf(ev):
    """ताक़ को पढ़ने लायक़ शक्ल में छापो — script इसी को देखकर लिखी जाती है."""
    print(f"\n{'=' * 74}\nताक़: {ev['topic']}  ({ev['era']})")
    print(f"{len(ev['shelf'])} चीज़ें मौजूद हैं. script इन्हीं पर लिखनी है —")
    print("जो यहाँ नहीं है, उसका वाक्य मत लिखो.")
    print("  ✓ साफ़   ~ विषय से दूर लग रही है   ✗ इसमें आज की कोई चीज़ दिख रही है")
    print("निशान सिर्फ़ इशारा हैं. असली फ़ैसला नीचे लिखे ब्योरे से करो.")
    print("=" * 74)
    by_need = {}
    for it in ev["shelf"]:
        by_need.setdefault(it["need"], []).append(it)
    for need, items in by_need.items():
        print(f"\n■ {need}")
        for it in items:
            mark = (" " if it["usable"] and it.get("on_topic", True)
                    else ("~" if it["usable"] else "✗"))
            print(f"  {mark} [{it['id']}] {it['shows']}")
            bits = [it["setting"], it["era"], it["mood"]]
            if it.get("modern_marker", "none") not in ("none", "", None):
                bits.append("आज का निशान: " + it["modern_marker"])
            if it.get("face_at_camera") == "yes":
                bits.append("camera में देख रहा है")
            if not it.get("on_topic", True):
                bits.append("विषय से दूर")
            print(f"      {' · '.join(b for b in bits if b)}")
            print(f"      {it['source']} / {it['author']} · {it['license']}")


def gather(need, key, topic, era, per, model, out_dir, log):
    """एक ज़रूरत के लिए उम्मीदवार ढूँढो, उतारो और देखो कि वे दिखाते क्या हैं."""
    found, spend = [], 0.0
    kind = need.get("kind", "clip")
    terms = need.get("search") or [need["want"]]
    n = 0

    def look_at(path, meta, src_name, context=""):
        nonlocal n, spend
        n += 1
        ident = f"{need['id']}-{n}"
        shot = out_dir / f"{ident}.jpg"
        if not frame_of(path, shot):
            print(f"    ✗ {ident}: frame नहीं निकला"); return
        txt, usage, err = vision.ask(
            key["or"], model, shot, ASK.format(topic=topic, era=era))
        if err or not txt:
            print(f"    ✗ {ident}: model चुप — {err}"); return
        j = vision.parse(txt)
        if not j:
            print(f"    ✗ {ident}: जवाब समझ नहीं आया"); return
        spend += (usage.get("prompt_tokens", 0) * 0.034
                  + usage.get("completion_tokens", 0) * 0.6) / 1e6
        marker = str(j.get("modern_marker", "none")).strip().lower()
        clean = marker in ("none", "", "no")
        # असली तस्वीर के लिए "यह आज की लगती है" कोई ऐब नहीं. Petrov की इकलौती
        # तस्वीर 2016 की है — वही उनकी असली तस्वीर है. उसे रंग देकर फ़ाइल जैसा
        # बनाना build का काम है, यहाँ उसे बाहर कर देना ग़लती होगी.
        usable = clean if need.get("kind") == "photo" else (
            clean and j.get("era") != "modern")
        # क्या यह उसी विषय की है? यह अलग सवाल है — एक सुंदर पहाड़ "अँधेरे
        # गलियारे में अकेला आदमी" की जगह नहीं ले सकता, चाहे उसमें आज का कोई
        # निशान न हो. इसे रोकते नहीं, निशान लगा देते हैं: चुनाव लिखने वाले का है.
        # pixels के साथ उस चीज़ का अपना ब्योरा भी मिलाओ. Commons की तस्वीर का
        # विषय अक्सर उसके नाम में होता है, pixels में नहीं — "Moscow 1983" वाली
        # तस्वीर में सिर्फ़ कुछ बच्चे दिखते हैं, पर वह सचमुच Moscow 1983 की है.
        seen = " ".join([j.get("shows", ""), j.get("setting", ""),
                         j.get("could_carry", ""), context])
        # हर खोज-शब्द से अलग-अलग मिलाओ, सबको जोड़कर नहीं: जोड़ने पर कसौटी
        # शब्दों की गिनती के साथ बढ़ती जाती है और सब कुछ "विषय से दूर" हो जाता है.
        on_topic = any(stock.relevant(t, seen) for t in terms)
        found.append({
            "id": ident, "need": need["id"], "want": need["want"],
            "kind": "photo" if path.suffix.lower() in
                    (".jpg", ".jpeg", ".png", ".webp") else "clip",
            "file": str(path.relative_to(ROOT)).replace("\\", "/"),
            "seconds": round(duration(path), 2),
            "source": src_name, "author": meta.get("author", "unknown"),
            "page": meta.get("page", ""), "license": meta.get("license", ""),
            "shows": j.get("shows", ""), "setting": j.get("setting", ""),
            "era": j.get("era", ""), "mood": j.get("mood", ""),
            "modern_marker": marker, "face_at_camera": j.get("face_at_camera", ""),
            "could_carry": j.get("could_carry", ""),
            "usable": usable, "on_topic": on_topic,
        })
        mark = "✓" if usable and on_topic else ("~" if usable else "✗")
        print(f"    {mark} {ident}: {j.get('shows','')[:62]}")

    for term in terms:
        if n >= per:
            break
        if kind in ("clip", "both") and key.get("pix"):
            for skip in range(per):
                if n >= per:
                    break
                dest = out_dir / f"{need['id']}-{n + 1}.mp4"
                got, meta = stock.pixabay(key["pix"], term, dest, skip=skip)
                if not got:
                    break
                look_at(dest, meta, "Pixabay", meta.get("tags", ""))
        if kind in ("photo", "both"):
            hits, err = stock.commons(term, limit=per * 2)
            if err:
                print(f"    ! {err}")
            for h in hits:
                if n >= per:
                    break
                dest = out_dir / f"{need['id']}-{n + 1}{stock.pathlib_suffix(h['url'])}"
                if not stock._download(h["url"], dest):
                    continue
                look_at(dest, {"author": h["author"], "page": h["page"],
                               "license": h["license"]}, "Wikimedia Commons",
                        h["title"][5:] + " " + h.get("describes", ""))
    log["spend"] = log.get("spend", 0.0) + spend
    return found


def main():
    ap = argparse.ArgumentParser(
        description="script लिखने से पहले: किस चीज़ की तस्वीर सचमुच मौजूद है")
    ap.add_argument("needs", help="needs.json")
    ap.add_argument("-o", "--out", help="कहाँ लिखें (default: needs के बग़ल में)")
    ap.add_argument("--per", type=int, default=3, help="हर ज़रूरत पर कितने उम्मीदवार")
    ap.add_argument("--shelf", action="store_true", help="कुछ न खोजो, बनी हुई ताक़ दिखाओ")
    a = ap.parse_args()

    need_file = Path(a.needs)
    spec = json.loads(need_file.read_text(encoding="utf-8"))
    out_file = Path(a.out) if a.out else need_file.parent / "evidence.json"

    if a.shelf:
        if not out_file.is_file():
            sys.exit(f"{out_file} अभी बनी नहीं — पहले बिना --shelf चलाओ")
        show_shelf(json.loads(out_file.read_text(encoding="utf-8")))
        return

    env = read_env()
    key = {"or": env.get("OPENROUTER_API_KEY", ""), "pix": env.get("PIXABAY_API_KEY", "")}
    if not key["or"]:
        sys.exit(".env में OPENROUTER_API_KEY नहीं है")

    topic, era = spec.get("topic", ""), spec.get("era", "no particular period")
    out_dir = CACHE / slug(topic)
    out_dir.mkdir(parents=True, exist_ok=True)

    probe = next(out_dir.glob("*.jpg"), None)
    model = "deepseek/deepseek-v4.1-flash-1214"
    if probe:
        picked, err = vision.pick_model(key["or"], probe)
        model = picked or model
    print(f"विषय : {topic}  ({era})")
    print(f"model: {model}\n")

    log = {}
    shelf = []
    for need in spec["needs"]:
        print(f"■ {need['id']}: {need['want']}")
        shelf += gather(need, key, topic, era, a.per, model, out_dir, log)

    ev = {"topic": topic, "era": era,
          "built": time.strftime("%Y-%m-%d"),
          "model": model,
          "shelf": shelf}
    out_file.write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf-8")

    ok = sum(1 for s in shelf if s["usable"] and s.get("on_topic", True))
    print(f"\n{out_file}: {len(shelf)} उम्मीदवार, {ok} काम के "
          f"(${log.get('spend', 0):.4f})")
    gaps = [n["id"] for n in spec["needs"]
            if not any(s["need"] == n["id"] for s in shelf)]
    if gaps:
        print(f"\n⚠ इनके लिए कुछ भी नहीं मिला — script में इनका ज़िक्र मत करो, "
              f"या दूसरे शब्दों से खोजो:\n   {', '.join(gaps)}")
    show_shelf(ev)


if __name__ == "__main__":
    main()
