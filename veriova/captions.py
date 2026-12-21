"""शब्दों को caption में बाँटने का एक ही तरीक़ा, पूरे studio के लिए.

पहले यह दो जगह अलग-अलग लिखा था — `voiceover.py` में .srt फ़ाइल के लिए (7 शब्द
प्रति caption) और `build_dossier_video.py` में screen पर जलने वाली पंक्तियों के
लिए (8 शब्द). दोनों शब्द गिनते थे, और **यही ग़लती थी**: शब्द छोटे हों या लंबे,
गिनती वही रहती है. नतीजा — कहीं 48 अक्षर 1.5 सेकंड में, कहीं caption 0.8 सेकंड
से भी कम.

अब एक ही जगह, और तीन मानकों पर:

* **Netflix Timed Text Style Guide** — एक पंक्ति 42 अक्षर, दो पंक्ति तक,
  20 अक्षर प्रति सेकंड तक (हम 17 पर निशाना रखते हैं).
* **BBC Subtitle Guidelines** — हर शब्द के लिए कम-से-कम 0.3 सेकंड.
* **HyperFrames का अपना नियम** — पंक्ति कम-से-कम `0.5 + 0.3 x शब्द` सेकंड टिके,
  वरना `line_unread` चेतावनी आती है.

**असली तरकीब caption को आगे तक टिकाना है.** caption का बोले गए शब्दों के साथ ही
ख़त्म होना ज़रूरी नहीं — वह अगली caption शुरू होने तक रुक सकती है, और बीच की
चुप्पी पढ़ने के काम आ जाती है. सिर्फ़ तोड़ने से कुछ नहीं बनता: 35 अक्षर 1.5s को
दो में बाँटो तो 17 अक्षर 0.75s — रफ़्तार वही, और अब बहुत छोटी भी.
"""
from __future__ import annotations

CPS_GOOD = 17.0      # निशाना
CPS_MAX = 20.0       # Netflix की हद
MIN_EVENT = 0.833    # BBC: 0.3s x शब्द, यानी चार शब्द पर ~1.2s; एक caption की तलहटी
LINE_CHARS = 42      # Netflix: एक पंक्ति
MAX_CHARS = 84       # दो पंक्ति
GAP = 0.0            # दो captions एक साथ दिखती ही नहीं, इसलिए झिरी बेकार है

# हर ज़बान की अपनी रफ़्तार. Netflix का Hindi Timed Text Style Guide भी एक पंक्ति
# में 42 अक्षर ही रखता है, पर पढ़ने की हद 17 अक्षर/सेकंड है — अंग्रेज़ी के 20 से
# कम. देवनागरी में मात्राएँ ऊपर-नीचे लगती हैं, आँख को हर अक्षर पर ज़्यादा रुकना
# पड़ता है. इसलिए निशाना भी नीचे खिसकता है.
LANGS = {
    "en": {"CPS_GOOD": 17.0, "CPS_MAX": 20.0, "LINE_CHARS": 42, "MAX_CHARS": 84},
    "hi": {"CPS_GOOD": 14.5, "CPS_MAX": 17.0, "LINE_CHARS": 42, "MAX_CHARS": 84},
}


def use(lang):
    """पूरे module को एक ज़बान के मानकों पर कर दो.

    builders शुरू में एक बार यह बुलाते हैं. constants बदलते हैं, तरीक़ा नहीं —
    तोड़ने और नापने का कोड एक ही रहता है, चाहे ज़बान कोई भी हो.
    """
    g = globals()
    for k, v in LANGS.get(lang, LANGS["en"]).items():
        g[k] = v
    return lang if lang in LANGS else "en"


def hf_floor(n_words: int) -> float:
    """HyperFrames का line_unread नियम."""
    return 0.5 + 0.3 * n_words


def fits_two_lines(text, width=LINE_CHARS):
    """क्या यह text 42+42 में बैठ जाएगा?

    सिर्फ़ 84 अक्षर गिनना काफ़ी नहीं: तोड़ शब्द की सीमा पर ही लग सकती है, तो
    81 अक्षर का वाक्य भी कभी नहीं बैठता (सबसे लंबा prefix 35 का हो तो बाक़ी 45
    बचते हैं). इसलिए सचमुच तोड़कर देखा जाता है.
    """
    if len(text) <= width:
        return True
    ws = text.split()
    return any(len(" ".join(ws[:k])) <= width and len(" ".join(ws[k:])) <= width
               for k in range(1, len(ws)))


def split(words, max_gap=0.75, max_len=4.2, hold=1.4):
    """शब्दों की सूची से captions बनाओ.

    हर caption एक dict: text, s, e (दिखने का अंत, बोलने का नहीं), words.
    """
    groups, cur = [], []
    for w in words:
        nxt = " ".join(x["w"] for x in cur + [w])
        if cur and (len(nxt) > MAX_CHARS
                    or not fits_two_lines(nxt)
                    or w["s"] - cur[-1]["e"] > max_gap
                    or w["e"] - cur[0]["s"] > max_len
                    or cur[-1]["w"].endswith((".", "?", "!", ":"))):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)

    # अकेला शब्द पिछली caption के साथ जोड़ो, अगर जगह हो
    i = 1
    while i < len(groups):
        joined = " ".join(x["w"] for x in groups[i - 1] + groups[i])
        if len(groups[i]) == 1 and fits_two_lines(joined):
            groups[i - 1] += groups.pop(i)
        else:
            i += 1

    # जो caption अपनी तलहटी तक नहीं टिक सकती उसे अगली के साथ जोड़ दो.
    # जोड़ने से समय तलहटी से ज़्यादा बढ़ता है, इसलिए यह ठहरता है, घटता नहीं.
    i = 0
    while i < len(groups) - 1:
        g, nx = groups[i], groups[i + 1]
        room = nx[0]["s"] - GAP - g[0]["s"]
        need = max(hf_floor(len(g)),
                   len(" ".join(x["w"] for x in g)) / CPS_GOOD)
        if room < need and fits_two_lines(" ".join(x["w"] for x in g + nx)):
            groups[i] = g + groups.pop(i + 1)
        else:
            i += 1

    out = []
    for i, g in enumerate(groups):
        text = " ".join(w["w"] for w in g)
        s, spoken_e = g[0]["s"], g[-1]["e"]
        nxt_s = groups[i + 1][0]["s"] if i + 1 < len(groups) else spoken_e + hold
        want = max(len(text) / CPS_GOOD, MIN_EVENT, hf_floor(len(g)))
        e = max(spoken_e, min(nxt_s - GAP, s + hold + (spoken_e - s), s + want))
        out.append({"text": text, "s": round(s, 3), "e": round(e, 3), "words": g})
    return out


def wrap_at(text, width=LINE_CHARS):
    """किस शब्द से पहले पंक्ति तोड़नी है — शब्द की गिनती, या None अगर न तोड़नी हो.

    `two_lines()` वही काम text पर करता है. यह HTML के लिए है, जहाँ हर शब्द अपने
    tag में लिपटा होता है और बीच में `<br>` डालना होता है.
    """
    if len(text) <= width:
        return None
    ws = text.split()
    ok = [(k, len(" ".join(ws[:k])), len(" ".join(ws[k:])))
          for k in range(1, len(ws))]
    ok = [x for x in ok if x[1] <= width and x[2] <= width]
    if not ok:
        return max(1, len(ws) // 2)
    heavy = [x for x in ok if x[2] >= x[1]]
    return min(heavy or ok, key=lambda x: abs(x[2] - x[1]))[0]


def two_lines(text, width=LINE_CHARS):
    """लंबी caption दो पंक्ति में, नीचे वाली भारी.

    ऊपर वाली छोटी रखी जाती है — आँख नीचे की चौड़ी पंक्ति पर टिकती है.
    """
    k = wrap_at(text, width)
    if k is None:
        return text
    ws = text.split()
    return " ".join(ws[:k]) + "\n" + " ".join(ws[k:])


def measure(caps):
    """हर caption कितनी तेज़ पढ़नी पड़ती है, और कौन-सी मानक तोड़ती है."""
    rows = []
    for c in caps:
        dur = max(1e-3, c["e"] - c["s"])
        wrapped = two_lines(c["text"])
        rows.append({
            "text": c["text"], "s": c["s"], "e": c["e"],
            "dur": round(dur, 2),
            "cps": round(len(c["text"]) / dur, 1),
            "chars": len(c["text"]),
            "widest": max(len(l) for l in wrapped.split("\n")),
            "rows": wrapped.count("\n") + 1,
        })
    return rows


def report(caps, say=print):
    """साफ़-साफ़ बताओ कि captions पढ़ने लायक़ हैं या नहीं. टूटी गिनती लौटाता है."""
    r = measure(caps)
    if not r:
        say("captions: कोई नहीं")
        return 0
    bad = {
        "20 cps से तेज़": [x for x in r if x["cps"] > CPS_MAX],
        f"{MIN_EVENT}s से छोटी": [x for x in r if x["dur"] < MIN_EVENT],
        f"{LINE_CHARS} अक्षर से चौड़ी": [x for x in r if x["widest"] > LINE_CHARS],
        "दो से ज़्यादा पंक्ति": [x for x in r if x["rows"] > 2],
    }
    worst = max(r, key=lambda x: x["cps"])
    say(f"captions: {len(r)} | सबसे तेज़ {worst['cps']} cps "
        f"(निशाना {CPS_GOOD:.0f}, हद {CPS_MAX:.0f})")
    total = 0
    for name, xs in bad.items():
        if xs:
            total += len(xs)
            say(f"  {len(xs)} {name}:")
            for x in xs[:3]:
                say(f"    {x['cps']} cps  {x['dur']}s  \"{x['text'][:48]}\"")
    if not total:
        say("  सब पढ़ने लायक़ हैं")
    return total


def to_srt(caps):
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}"
    return "\n".join(
        f"{i}\n{ts(c['s'])} --> {ts(c['e'])}\n{two_lines(c['text'])}\n"
        for i, c in enumerate(caps, 1))
