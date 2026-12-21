"""हर video से पहले: अपने ही channel से पूछो कि क्या चला.

यह अंदाज़ा नहीं लगाता. channel की अपनी पिछली फ़िल्मों से तीन चीज़ें निकालता है:
  • कौन से विषय/शीर्षक सबसे ज़्यादा देखे गए
  • कितनी लंबी फ़िल्में चलीं
  • किस दिन और किस घंटे चढ़ाई गई फ़िल्मों ने औसत से ज़्यादा पाया

तीसरी बात ही "सही समय" है. YouTube Analytics की अलग अनुमति लगती है, पर
publishedAt और viewCount सार्वजनिक हैं — उन्हीं से हिसाब बनता है. नया channel
हो (10 से कम फ़िल्में) तो यह साफ़ कह देता है कि अभी कहने लायक़ कुछ नहीं है.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from veriova import youtube as Y                                  # noqa: E402

DAYS = ["सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि", "रवि"]


def iso_secs(s):
    """PT4M13S जैसी लंबाई को सेकंड में."""
    m = re.fullmatch(r"P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + se


def main():
    ap = argparse.ArgumentParser(description="channel के अपने आँकड़े, video लिखने से पहले")
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--json", help="नतीजा यहाँ भी लिख दो")
    a = ap.parse_args()

    token = Y.access_token()
    ch = (Y.my_channel(token).get("items") or [None])[0]
    if not ch:
        sys.exit("channel नहीं मिला — क्या सही खाते से अनुमति दी थी?")
    name = ch["snippet"]["title"]
    stats = ch.get("statistics", {})
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    print(f"\n  {name}  —  {stats.get('subscriberCount','?')} subscribers, "
          f"{stats.get('videoCount','?')} videos\n")

    ids = [i["contentDetails"]["videoId"] for i in Y.playlist_items(uploads, token, a.limit)]
    if not ids:
        print("  अभी एक भी video नहीं — पहली फ़िल्म के लिए कोई आँकड़ा नहीं है.")
        return
    vids = Y.videos_stats(ids, token)

    rows = []
    for v in vids:
        sn, st = v["snippet"], v.get("statistics", {})
        when = datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
        rows.append({"id": v["id"], "title": sn["title"], "at": when,
                     "views": int(st.get("viewCount", 0)),
                     "likes": int(st.get("likeCount", 0)),
                     "secs": iso_secs(v["contentDetails"]["duration"])})

    med = statistics.median(r["views"] for r in rows) or 1
    top = sorted(rows, key=lambda r: -r["views"])[:5]
    print("  सबसे ज़्यादा देखी गईं")
    for r in top:
        print(f"    {r['views']:>8,}  {r['secs'] // 60:>2}:{r['secs'] % 60:02d}  {r['title'][:58]}")

    shorts = [r for r in rows if r["secs"] <= 60]
    longs = [r for r in rows if r["secs"] > 60]
    print("\n  लंबाई")
    for label, group in (("Shorts (≤60s)", shorts), ("लंबी फ़िल्में", longs)):
        if group:
            print(f"    {label:16} {len(group):>3} videos, "
                  f"औसत {statistics.mean(r['views'] for r in group):>9,.0f} views")

    if len(rows) < 10:
        print(f"\n  समय: सिर्फ़ {len(rows)} videos हैं — समय पर कुछ कहना अभी जल्दबाज़ी है.")
        best = None
    else:
        slots = defaultdict(list)
        for r in rows:
            slots[(r["at"].weekday(), r["at"].hour)].append(r["views"] / med)
        ranked = sorted(((statistics.mean(v), len(v), k) for k, v in slots.items()
                         if len(v) >= 2), reverse=True)
        print("\n  कब चढ़ाने पर औसत से ज़्यादा (UTC, कम से कम 2 videos)")
        for score, n, (wd, hr) in ranked[:5]:
            print(f"    {DAYS[wd]} {hr:02d}:00 UTC   {score:4.2f}×   ({n} videos)")
        best = ({"weekday": ranked[0][2][0], "hour": ranked[0][2][1],
                 "lift": round(ranked[0][0], 2)} if ranked else None)
        if not ranked:
            print("    कोई समय दो बार से ज़्यादा नहीं दोहराया — अभी कुछ नहीं कहा जा सकता.")

    out = {"channel": name, "subscribers": stats.get("subscriberCount"),
           "median_views": med, "counted": len(rows), "best_slot": best,
           "top": [{k: (v.isoformat() if hasattr(v, "isoformat") else v)
                    for k, v in r.items()} for r in top]}
    if a.json:
        Path(a.json).write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                encoding="utf-8")
        print(f"\n  लिखा: {a.json}")


if __name__ == "__main__":
    main()
