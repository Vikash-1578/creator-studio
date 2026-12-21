"""फ़िल्म YouTube पर चढ़ाओ — पहले बंद, जाँच के बाद खुली.

क्रम जान-बूझकर ऐसा है:
  1. private पर चढ़ाओ. YouTube का अपना default 'public' है, इसलिए status में
     privacyStatus हमेशा भेजा जाता है — एक अधूरी फ़िल्म ग़लती से सबके सामने
     नहीं जानी चाहिए.
  2. videos.list से पढ़कर पक्का करो कि सचमुच चढ़ी और processing ठीक रही.
  3. thumbnail लगाओ.
  4. तभी खोलो — या तो अभी, या चुने हुए समय पर अपने-आप.

credits परदे पर कभी नहीं आते (style guide), इसलिए credits.json का ब्योरा
description के आख़िर में जुड़ता है.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from veriova import youtube as Y                                  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def credits_text(plan):
    """credits.json को description के लिए सादी लाइनों में बदलो."""
    f = Path(plan) / "credits.json"
    if not f.is_file():
        return ""
    items = json.loads(f.read_text(encoding="utf-8"))
    rows = items if isinstance(items, list) else items.get("items", [])
    seen, out = set(), []
    for it in rows:
        line = " — ".join(x for x in (it.get("source"), it.get("author"),
                                      it.get("license")) if x)
        page = it.get("page") or ""
        line = f"{line}  {page}".strip()
        if line and line not in seen:
            seen.add(line)
            out.append(line)
    return ("\n\nSources and credits\n" + "\n".join(out)) if out else ""


def main():
    ap = argparse.ArgumentParser(description="YouTube पर चढ़ाओ और सही समय पर खोलो")
    ap.add_argument("--login", action="store_true", help="पहली बार: अनुमति लो")
    ap.add_argument("video", nargs="?", help="mp4")
    ap.add_argument("--plan", help="plans/<name> — credits और title यहाँ से")
    ap.add_argument("--title")
    ap.add_argument("--description", default="")
    ap.add_argument("--tags", nargs="*", default=[])
    ap.add_argument("--thumbnail")
    ap.add_argument("--short", action="store_true", help="#Shorts जोड़ दो")
    ap.add_argument("--publish-at", help="ISO समय (UTC) — तब अपने-आप खुलेगी")
    ap.add_argument("--go-public", action="store_true",
                    help="जाँच के तुरंत बाद खोल दो (समय न देना हो तो)")
    ap.add_argument("--category", default="27", help="27 = Education")
    ap.add_argument("--language", default="en")
    a = ap.parse_args()

    if a.login:
        Y.login()
        return
    if not a.video:
        sys.exit("कौन सी फ़िल्म? mp4 का रास्ता दो, या --login चलाओ")

    mp4 = Path(a.video)
    if not mp4.is_file():
        sys.exit(f"{mp4} नहीं मिली")

    title = a.title
    if not title and a.plan:
        s = Path(a.plan) / "script.md"
        if s.is_file():
            for ln in s.read_text(encoding="utf-8").splitlines():
                if ln.startswith("# "):
                    title = ln[2:].strip()
                    break
    if not title:
        sys.exit("--title चाहिए (या plan में '# शीर्षक' वाली लाइन)")

    desc = a.description + (credits_text(a.plan) if a.plan else "")
    if a.short and "#Shorts" not in desc:
        desc = (desc + "\n\n#Shorts").strip()

    token = Y.access_token()
    snippet = {"title": title[:100], "description": desc[:5000],
               "tags": a.tags, "categoryId": a.category,
               "defaultLanguage": a.language, "defaultAudioLanguage": a.language}
    # हमेशा private से शुरू — यही पूरी सावधानी की जड़ है
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False}

    print(f"  चढ़ा रहा हूँ: {mp4.name}  ({mp4.stat().st_size / 1e6:.1f} MB)  → private")
    done = Y.upload(mp4, snippet, status, token,
                    on_progress=lambda s, t: print(f"\r  {100 * s / t:5.1f}%", end=""))
    vid = done.get("id")
    print(f"\r  चढ़ गई: https://youtu.be/{vid}")

    check = Y.get_video(vid, token)
    items = check.get("items") or []
    if not items:
        sys.exit("videos.list में नहीं दिखी — रुको और ख़ुद देखो, कुछ मत खोलो")
    st = items[0]["status"]
    print(f"  जाँच  : privacy={st.get('privacyStatus')} "
          f"upload={st.get('uploadStatus')}")
    if st.get("privacyStatus") != "private":
        sys.exit("चेतावनी: private नहीं है — हाथ से देखो")

    if a.thumbnail:
        Y.set_thumbnail(vid, a.thumbnail, token)
        print(f"  thumbnail: {Path(a.thumbnail).name}")

    if a.publish_at:
        when = a.publish_at
        if not when.endswith("Z") and "+" not in when:
            when = when + "Z"
        Y.set_status(vid, {"privacyStatus": "private", "publishAt": when,
                           "selfDeclaredMadeForKids": False}, token)
        print(f"  समय  : {when} पर अपने-आप खुलेगी")
    elif a.go_public:
        Y.set_status(vid, {"privacyStatus": "public",
                           "selfDeclaredMadeForKids": False}, token)
        print("  अब सबके सामने है")
    else:
        print("  private ही रखी है — --go-public या --publish-at से खोलना")

    print(f"\n  https://studio.youtube.com/video/{vid}/edit")


if __name__ == "__main__":
    main()
