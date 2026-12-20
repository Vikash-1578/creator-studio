"""Veriova research: तथ्य जुटाना और उन्हें दो जगह से जाँचना.

README का कदम 2. हर दावा Wikipedia और Wikidata — दो अलग स्रोतों — से मिलाया जाता है,
और जो न मिले उसे साफ़ "unverified" लिखा जाता है. यह script दावे को समझती नहीं; वह
काम लिखने वाले का है. यह सिर्फ़ यह जाँचती है कि दावे की तारीख़ें, संख्याएँ और नाम
स्रोतों में सचमुच मौजूद हैं या नहीं — और जो नहीं है, उसे छुपाती नहीं.

    python scripts/research.py "Stanislav Petrov" --claims plans/petrov-claims.txt \
           -o projects/veriova-petrov/sources.json
"""
import argparse, json, re, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import date

sys.stdout.reconfigure(encoding="utf-8")

# Wikipedia हर client से पहचान माँगता है. इसमें user या project का कोई निजी ब्यौरा नहीं.
UA = {"User-Agent": "veriova-research/1.0 (documentary fact-check; contact via repo)"}
WIKI = "https://en.wikipedia.org/w/api.php"
WD = "https://www.wikidata.org/w/api.php"


def api(base, **params):
    params.setdefault("format", "json")
    params.setdefault("formatversion", "2")
    url = base + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception as e:
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))


def fetch_wikipedia(title):
    """लेख का पूरा पाठ, उसका revision id और तारीख़ — ताकि बाद में वही पाठ दोबारा देखा जा सके."""
    d = api(WIKI, action="query", prop="extracts|info|pageprops|revisions",
            explaintext="1", inprop="url", rvprop="ids|timestamp", redirects="1",
            titles=title)
    pages = d.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        return None
    p = pages[0]
    rev = (p.get("revisions") or [{}])[0]
    return {
        "id": "wikipedia",
        "kind": "encyclopedia",
        "title": p["title"],
        "url": p.get("fullurl", ""),
        "revision": rev.get("revid"),
        "revision_date": rev.get("timestamp", "")[:10],
        "qid": (p.get("pageprops") or {}).get("wikibase_item"),
        "text": p.get("extract", ""),
    }


def fetch_wikidata(qid):
    """Wikidata के बयान — Wikipedia के गद्य से अलग, ढाँचे में बँधा दूसरा स्रोत."""
    if not qid:
        return None
    d = api(WD, action="wbgetentities", ids=qid, props="labels|descriptions|claims",
            languages="en")
    ent = (d.get("entities") or {}).get(qid)
    if not ent:
        return None
    out, ids = [], set()
    for pid, group in (ent.get("claims") or {}).items():
        for st in group:
            dv = ((st.get("mainsnak") or {}).get("datavalue") or {}).get("value")
            if isinstance(dv, dict) and "id" in dv:
                ids.add(dv["id"]); out.append((pid, dv["id"], None))
            elif isinstance(dv, dict) and "time" in dv:
                out.append((pid, None, dv["time"].lstrip("+")[:10]))
            elif isinstance(dv, (str, int, float)):
                out.append((pid, None, str(dv)))
    # property और item के नाम एक ही बार में
    names = {}
    todo = sorted(ids | {p for p, _, _ in out})
    for i in range(0, len(todo), 50):
        d2 = api(WD, action="wbgetentities", ids="|".join(todo[i:i + 50]),
                 props="labels", languages="en")
        for k, v in (d2.get("entities") or {}).items():
            names[k] = ((v.get("labels") or {}).get("en") or {}).get("value", k)
    statements = []
    for pid, item, literal in out:
        statements.append({
            "property": names.get(pid, pid),
            "value": names.get(item, item) if item else literal,
        })
    return {
        "id": "wikidata",
        "kind": "structured database",
        "title": ((ent.get("labels") or {}).get("en") or {}).get("value", qid),
        "url": f"https://www.wikidata.org/wiki/{qid}",
        "qid": qid,
        "description": ((ent.get("descriptions") or {}).get("en") or {}).get("value", ""),
        "statements": statements,
        "text": " · ".join(f"{s['property']}: {s['value']}" for s in statements),
    }


STOP = {"the", "and", "was", "were", "that", "this", "with", "from", "into", "when",
        "then", "they", "them", "his", "her", "him", "she", "but", "for", "had",
        "has", "have", "who", "what", "which", "would", "could", "said", "one",
        "not", "all", "its", "it's", "after", "before", "over", "under", "about"}


def key_tokens(claim):
    """दावे के वे टुकड़े जो जाँचे जा सकते हैं: संख्याएँ, साल, और बड़े अक्षर वाले नाम."""
    nums = set(re.findall(r"\b\d[\d,.]*\b", claim))
    names = set()
    for m in re.finditer(r"\b[A-Z][\w'’-]+(?:\s+[A-Z][\w'’-]+)*", claim):
        t = m.group(0)
        if t.lower() not in STOP and len(t) > 2:
            names.add(t)
    return {"numbers": sorted(nums), "names": sorted(names)}


def norm(s):
    s = unicodedata.normalize("NFKD", s).lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def present(token, source):
    t = norm(token).strip()
    if not t:
        return None
    hay = norm(source["text"])
    if t.replace(" ", "") in hay.replace(" ", ""):
        for s in sentences(source["text"]):
            if t.replace(" ", "") in norm(s).replace(" ", ""):
                return s[:300]
        return source["text"][:200]
    return None


def verify(claim, sources):
    """दावे के हर जाँचने लायक़ टुकड़े को हर स्रोत में ढूँढो.

    "@quote" से शुरू दावा किसी के कहे शब्द हैं. उसके लिए एक स्रोत काफ़ी है — पर
    तब script में कहने वाले का नाम लेना ज़रूरी है. यह ढील नहीं, पत्रकारिता का
    सामान्य नियम है: उद्धरण का दावा यह है कि "फ़लाँ ने यह कहा", और वह एक जगह
    दर्ज हो तो भी सच है.
    """
    quote = claim.startswith("@quote ")
    if quote:
        claim = claim[len("@quote "):].strip()
    toks = key_tokens(claim)
    flat = toks["numbers"] + toks["names"]
    found_in, evidence, missing = [], {}, []
    for src in sources:
        hits = [t for t in flat if present(t, src)]
        if hits:
            found_in.append(src["id"])
            for t in hits[:3]:
                ev = present(t, src)
                if ev:
                    evidence.setdefault(src["id"], []).append({"token": t, "text": ev})
    for t in flat:
        if not any(present(t, s) for s in sources):
            missing.append(t)
    if len(found_in) >= 2 and not missing:
        status = "verified"           # दो अलग स्रोत, और कुछ भी बिना सबूत नहीं
    elif found_in and not missing and quote:
        status = "attributed_quote"   # उद्धरण: एक स्रोत काफ़ी, नाम लेना ज़रूरी
    elif found_in and not missing:
        status = "single_source"      # मिला, पर सिर्फ़ एक जगह
    elif found_in:
        status = "partly_unverified"  # कुछ टुकड़े कहीं नहीं मिले
    else:
        status = "unverified"
    return {"claim": claim, "status": status, "is_quote": quote, "checkable": flat,
            "found_in": found_in, "not_found": missing, "evidence": evidence}


def main():
    ap = argparse.ArgumentParser(description="Veriova: तथ्य जुटाओ और दो जगह से जाँचो")
    ap.add_argument("topic", help="Wikipedia पर लेख का नाम, जैसे \"Stanislav Petrov\"")
    ap.add_argument("--claims", help="एक दावा प्रति पंक्ति वाली text file")
    ap.add_argument("--also", nargs="*", default=[], help="और लेख, पुष्टि के लिए")
    ap.add_argument("-o", "--out", default="sources.json")
    a = ap.parse_args()

    sources = []
    main_page = fetch_wikipedia(a.topic)
    if not main_page:
        sys.exit(f"Wikipedia पर \"{a.topic}\" नहीं मिला")
    sources.append(main_page)
    wd = fetch_wikidata(main_page.get("qid"))
    if wd:
        sources.append(wd)
    for extra in a.also:
        p = fetch_wikipedia(extra)
        if p:
            p["id"] = "wikipedia:" + re.sub(r"\W+", "-", p["title"].lower())
            sources.append(p)

    print(f"{len(sources)} स्रोत:")
    for s in sources:
        print(f"  - {s['id']:<28} {s['title']} ({len(s['text'])} अक्षर)  {s['url']}")

    claims = []
    if a.claims:
        for line in open(a.claims, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                claims.append(line)

    checked = [verify(c, sources) for c in claims]
    counts = {}
    for c in checked:
        counts[c["status"]] = counts.get(c["status"], 0) + 1

    out = {
        "topic": main_page["title"],
        "retrieved": date.today().isoformat(),
        "rule": "हर दावा कम से कम दो अलग स्रोतों में मिलना चाहिए, वरना वह video में "
                "नहीं जाएगा। अपवाद सिर्फ़ उद्धरण (@quote): उसके लिए एक स्रोत काफ़ी है, "
                "पर script में कहने वाले का नाम लेना ज़रूरी है।",
        "sources": [{k: v for k, v in s.items() if k != "text"} for s in sources],
        "summary": counts,
        "claims": checked,
    }
    import os
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print()
    if claims:
        for c in checked:
            mark = {"verified": "OK  ", "attributed_quote": "QUOT",
                    "single_source": "EK  ", "partly_unverified": "ADHA",
                    "unverified": "NAHI"}[c["status"]]
            print(f"  {mark} {c['claim'][:84]}")
            if c["not_found"]:
                print(f"        कहीं नहीं मिला: {', '.join(c['not_found'])}")
        q = [c for c in checked if c["status"] == "attributed_quote"]
        if q:
            print(f"\n{len(q)} उद्धरण — script में इनका स्रोत नाम से बताना ज़रूरी है:")
            for c in q:
                print(f"    {c['claim'][:76]}")
        bad = [c for c in checked
               if c["status"] in ("partly_unverified", "unverified", "single_source")]
        print(f"\n{len(checked)} दावे: " + ", ".join(f"{v} {k}" for k, v in counts.items()))
        if bad:
            print(f"\nइन {len(bad)} दावों को script से हटाओ, या स्रोत जोड़ो — ये video में नहीं जा सकते।")
    print(f"\nलिखा: {a.out}")
    return 1 if any(c["status"] in ("partly_unverified", "unverified", "single_source")
                    for c in checked) else 0


if __name__ == "__main__":
    sys.exit(main())
