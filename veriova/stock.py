"""stock media खोजने और उतारने का एक ही तरीक़ा, पूरे studio के लिए.

पहले यह सब `build_dossier_video.py` के अंदर था, यानी सिर्फ़ build के वक़्त
काम आता था — और यही पूरी गड़बड़ी की जड़ थी. script पहले लिखी जाती थी, footage
बाद में ढूँढा जाता था, और जो नहीं मिलता उसकी जगह कुछ भी लग जाता था.

अब यह अलग है, ताकि **script लिखने से पहले** भी चलाया जा सके
(`scripts/evidence.py`) — पहले देखो कि किस चीज़ की तस्वीर सचमुच मौजूद है,
फिर उसी पर वाक्य लिखो.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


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


def _download(url, dest, tries=5):
    """फ़ाइल उतारो, और 429 पर रुककर दोबारा माँगो.

    Pixabay का CDN एक के बाद एक माँग पर 429 देता है — खोज की सीमा से अलग सीमा
    है. पहले यह चुपचाप False लौटाता था, तो illustration और vector "download
    failed" दिखते थे जबकि फ़ाइल मौजूद थी. अब हर बार दूना इंतज़ार.
    """
    wait = 1.5
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as out:
                shutil.copyfileobj(r, out)
            if dest.is_file() and dest.stat().st_size > 0:
                return dest
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                return False
            time.sleep(wait)
            wait *= 2
        except Exception:
            return False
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


# Pixabay पर एक ही key से चार तरह की चीज़ें मिलती हैं. अब तक हम सिर्फ़ clip
# उठा रहे थे और बाक़ी तीन छोड़ रखी थीं — हालाँकि illustration और vector वही
# चीज़ें देते हैं जो किसी असली footage में कभी नहीं मिलतीं: साफ़ चिह्न, नक़्शे,
# रेखाचित्र. (संगीत और sound effects उनकी website पर हैं, पर /api/audio/ हमारी
# key को 403 कहता है — उन्हें API से नहीं लिया जा सकता.)
KINDS = {
    "clip":         ("https://pixabay.com/api/videos/", {"video_type": "film"}),
    "photo":        ("https://pixabay.com/api/", {"image_type": "photo"}),
    "illustration": ("https://pixabay.com/api/", {"image_type": "illustration"}),
    "vector":       ("https://pixabay.com/api/", {"image_type": "vector"}),
}


def search_cached(key, query, kind="clip", fresh=False):
    """Pixabay का जवाब 24 घंटे रख लो.

    एक video कई बार बनती है — query बदलती नहीं, पर हर बार वही खोज दोबारा जाती है.
    Pixabay की रोज़ की सीमा है (100 requests / मिनट), और बिना वजह इंतज़ार भी होता है.
    जवाब में clip के पते होते हैं, key नहीं — इसलिए cache में कुछ गोपनीय नहीं जाता.
    """
    CACHE.mkdir(parents=True, exist_ok=True)
    tag = f"{kind}:{query}"
    f = CACHE / (hashlib.sha1(tag.encode("utf-8")).hexdigest()[:16] + ".json")
    if not fresh and f.is_file() and (time.time() - f.stat().st_mtime) < CACHE_HOURS * 3600:
        try:
            return json.loads(f.read_text(encoding="utf-8")), True
        except json.JSONDecodeError:
            pass              # बिगड़ी हुई फ़ाइल — दोबारा माँग लो
    base, extra = KINDS[kind]
    q = urllib.parse.urlencode({**extra, "per_page": 20, "key": key, "q": query})
    url = f"{base}?{q}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    f.write_text(json.dumps(data), encoding="utf-8")
    return data, False


def pixabay(key, query, dest, skip=0, used=(), kind="clip"):
    """बाहरी परत: बासी पते मिलने पर खोज ताज़ा करके दोबारा.

    Pixabay तस्वीर का पता pixabay.com/get/<token> के रूप में देता है और वह
    टोकन कुछ घंटों में मर जाता है. हमारा cache 24 घंटे रखता है, तो दूसरे दिन
    वही पता 429 लौटाता है और लगता है कि download टूट गया. इसलिए: पहली बार
    cache से, और नाकाम होने पर एक बार बिना cache के.
    """
    got, info = _pixabay_once(key, query, dest, skip, used, kind, fresh=False)
    if got is None and isinstance(info, str) and "download failed" in info:
        got, info = _pixabay_once(key, query, dest, skip, used, kind, fresh=True)
    return got, info


def _pixabay_once(key, query, dest, skip=0, used=(), kind="clip", fresh=False):
    """Pixabay से एक चीज़: clip, photo, illustration या vector.

    छानबीन चारों पर एक जैसी है — पहले "आज का निशान", फिर विषय से मेल. फ़र्क़
    सिर्फ़ यह है कि clip के लिए videos का पता देखा जाता है और बाक़ी के लिए
    तस्वीर का.
    """
    try:
        data, _hit = search_cached(key, query, kind, fresh=fresh)
    except Exception as e:
        return None, f"Pixabay failed: {type(e).__name__} {getattr(e, 'code', '')}".strip()
    hits = (data.get("hits") or [])[skip:]
    if not hits:
        return None, f"Pixabay: no {kind} #{skip + 1} for {query!r}"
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
        meta = {"source": "Pixabay", "author": h.get("user", "unknown"),
                "page": page, "tags": tags, "kind": kind,
                "license": "Pixabay Content License"}
        if kind == "clip":
            for name in ("medium", "large", "small"):
                v = (h.get("videos") or {}).get(name) or {}
                if v.get("url") and (v.get("width") or 0) >= 1280:
                    if not _download(v["url"], dest):
                        return None, "Pixabay: download failed"
                    return dest, meta
            continue
        # vector के साथ SVG भी आता है — वही चाहिए, क्योंकि उसे किसी भी नाप पर
        # खींचा जा सकता है और रंग बदले जा सकते हैं.
        url = (h.get("vectorURL") if kind == "vector" else None) \
            or h.get("largeImageURL") or h.get("webformatURL")
        if not url:
            continue
        if (h.get("imageWidth") or 0) < 900 and kind != "vector":
            continue
        if not _download(url, dest.with_suffix(pathlib_suffix(url))):
            return None, "Pixabay: download failed"
        return dest.with_suffix(pathlib_suffix(url)), meta
    return None, f"Pixabay: nothing on-topic for {query!r}"


def pathlib_suffix(url):
    """तस्वीर के पते से उसका extension, वरना .jpg."""
    tail = url.split("?")[0].rsplit("/", 1)[-1]
    ext = ("." + tail.rsplit(".", 1)[-1].lower()) if "." in tail else ""
    return ext if ext in (".jpg", ".jpeg", ".png", ".webp", ".svg") else ".jpg"


# Wikimedia अपने नियमों में कहता है कि हर client अपनी पहचान दे. इसमें user या
# project का नाम बाहर नहीं जाता — सिर्फ़ यह कि कौन-सा काम हो रहा है.
WIKI_UA = {"User-Agent": "veriova-research/1.0 (documentary footage search; contact via repo)"}

# जो licence काम के हैं. ND (कोई बदलाव नहीं) छोड़ देते हैं, क्योंकि video में
# तस्वीर काटी, रंगी और हिलाई जाती है — वह "बदलाव" है.
GOOD_LICENCE = ("cc0", "public domain", "pd-", "cc by", "cc-by", "attribution")
BAD_LICENCE = ("nd", "noderiv", "non-free", "fair use", "nc", "noncommercial")


_last_call = [0.0]
WIKI_GAP = 1.2      # Wikimedia तेज़-तेज़ requests पर ख़ाली जवाब देने लगता है


def _api(params):
    """Commons से एक जवाब, ठहरकर और ग़लती बताकर.

    बिना ठहराव के यह एक ही query पर कभी 4 नतीजे देता था, कभी शून्य — और error
    भी नहीं. इसलिए हर request के बीच कम-से-कम 1.2 सेकंड, और जवाब में `error`
    आए तो उसे छुपाया नहीं जाता.
    """
    wait = WIKI_GAP - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {"format": "json", "formatversion": "2", **params})
    req = urllib.request.Request(url, headers=WIKI_UA)
    last = ""
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (429, 500, 502, 503) and attempt < 5:
                time.sleep(2.5 * (attempt + 1)); continue
            raise RuntimeError(last)
        _last_call[0] = time.time()
        err = (data or {}).get("error") if isinstance(data, dict) else None
        if not err:
            return data
        # Commons व्यस्त होने पर HTTP 200 के साथ ही error भेजता है — यही वह जाल
        # था जिसमें एक ही query कभी 4 नतीजे देती थी, कभी शून्य, बिना कुछ बताए.
        code = str(err.get("code", ""))
        last = f"{code}: {str(err.get('info', ''))[:90]}"
        if any(k in code for k in ("too-busy", "ratelimit", "maxlag", "readonly")) \
                and attempt < 5:
            time.sleep(3.0 * (attempt + 1)); continue
        raise RuntimeError(last)
    raise RuntimeError(last or "Commons ने जवाब नहीं दिया")


def commons(query, limit=8):
    """Wikimedia Commons पर असली तस्वीरें ढूँढो — असली लोग, असली जगहें.

    stock footage नक़ली होता है: "soviet officer" खोजने पर कोई model मिलेगा.
    जब किसी का नाम लिया जाता है तो उसकी असली तस्वीर चाहिए, और वह यहीं मिलती है.
    सिर्फ़ वही licence लौटाता है जिनमें बदलाव की इजाज़त हो — ND वाले छोड़ देते हैं,
    क्योंकि video में तस्वीर काटी, रंगी और हिलाई जाती है, और वह "बदलाव" है.

    **यह दो request में क्यों है.** पहले एक ही request थी — `generator=search`
    के साथ `prop=imageinfo`. वह अस्थिर निकली: limit=5 पर 2 नतीजे, limit=8 पर 4,
    limit=12 पर शून्य. वजह यह कि generator जितने पन्ने लौटाता है, imageinfo उन
    सबके लिए एक ही batch में नहीं भरता, और जो छूट जाते हैं उनका कोई निशान भी
    नहीं मिलता. अब पहले सिर्फ़ नाम माँगे जाते हैं, फिर उन्हीं नामों का ब्योरा —
    जवाब हर बार वही.
    """
    try:
        hits = _api({"action": "query", "list": "search", "srnamespace": "6",
                     "srlimit": str(limit), "srsearch": query})
        titles = [h["title"] for h in hits.get("query", {}).get("search", [])]
        if not titles:
            return [], None
        data = _api({"action": "query", "titles": "|".join(titles[:50]),
                     "prop": "imageinfo",
                     "iiprop": "url|extmetadata|size|mime", "iiurlwidth": "1600"})
    except Exception as e:
        return [], f"Commons failed: {type(e).__name__}: {str(e)[:140]}"

    order = {t: i for i, t in enumerate(titles)}
    out = []
    for pg in sorted(data.get("query", {}).get("pages", []),
                     key=lambda p: order.get(p.get("title", ""), 99)):
        ii = (pg.get("imageinfo") or [{}])[0]
        if not ii.get("url") or not str(ii.get("mime", "")).startswith("image/"):
            continue
        md = ii.get("extmetadata", {}) or {}

        def meta(k):
            return strip_html(str((md.get(k) or {}).get("value", "")))

        lic = (meta("LicenseShortName") or meta("License")).lower()
        if any(b in lic for b in BAD_LICENCE) or not any(
                g in lic for g in GOOD_LICENCE):
            continue
        w, h = ii.get("width") or 0, ii.get("height") or 0
        if max(w, h) < 450:
            continue        # इतनी छोटी तस्वीर frame में भी फट जाएगी
        out.append({
            "title": pg.get("title", ""),
            "url": ii.get("thumburl") or ii["url"],
            "full": ii["url"],
            "page": ii.get("descriptionurl", ""),
            "author": meta("Artist") or "unknown",
            "license": meta("LicenseShortName") or "see page",
            "describes": meta("ImageDescription")[:220],
            "width": w, "height": h,
            # 840px ऊँचे framed photo के लिए इतनी चाहिए; कम हो तो नरम दिखेगी
            "small": max(w, h) < 1000,
        })
    return out, None


def strip_html(s):
    """Commons के खेतों में HTML भरा रहता है; यहाँ सिर्फ़ शब्द चाहिए."""
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = s.replace("&amp;", "&").replace("&nbsp;", " ").replace("&quot;", '"')
    return " ".join(s.split())
