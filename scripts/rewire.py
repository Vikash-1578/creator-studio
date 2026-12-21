"""हर beat को ताक़ पर रखे सबूत से जोड़ दो.

पहले हर beat अपनी query लेकर build के वक़्त ख़ुद खोजता था. उसमें दो ख़राबियाँ थीं:
खोज हर बार बदल सकती है, और जो मिला उसे किसी ने देखा नहीं था — इसीलिए "Five
minutes. One screen." पर आज के video-editing desk की clip चढ़ गई थी.

अब `evidence.py` पहले चलता है: हर ज़रूरत पर दो उम्मीदवार उतारता है, हर एक का
frame vision model को दिखाता है, और जो साफ़ निकले उन्हें `evidence.json` की ताक़
पर रख देता है. यह script उसी ताक़ से हर beat का सामान उठाकर scene-plan में
`"evidence"` लिख देती है.

जोड़ने का हिसाब: beat की query और ताक़ पर रखी चीज़ के ब्योरे (shows, setting,
want) के साझा शब्द. सबसे ज़्यादा मेल जीतता है. कोई चीज़ दो beats पर नहीं जाती —
एक ही clip दो बार दिखे तो फ़िल्म दोहराव जैसी लगती है.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

STOP = {"the", "a", "an", "of", "and", "in", "on", "at", "to", "with", "for",
        "is", "was", "it", "its", "his", "her", "their", "that", "this",
        "from", "by", "over", "under", "into", "dark", "old"}


def words(s):
    return {w for w in re.findall(r"[a-z]+", (s or "").lower())
            if len(w) > 2 and w not in STOP}


def main():
    ap = argparse.ArgumentParser(description="beats को परखे हुए सबूत से जोड़ो")
    ap.add_argument("plan", help="plans/<name>")
    ap.add_argument("--min", type=int, default=2,
                    help="कम से कम इतने शब्द मिलें, वरना beat पुरानी खोज पर ही रहे")
    ap.add_argument("--reuse", action="store_true",
                    help="एक ही सबूत कई beats पर चलने दो (आम तौर पर नहीं)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    p = Path(a.plan)
    ev = json.loads((p / "evidence.json").read_text(encoding="utf-8"))
    shelf = [x for x in ev["shelf"] if x.get("usable")]
    if not shelf:
        sys.exit("ताक़ ख़ाली है — पहले evidence.py चलाओ")

    pf = p / "scene-plan.json"
    plan = json.loads(pf.read_text(encoding="utf-8"))
    beats = plan["beats"] if isinstance(plan, dict) else plan

    # हर चीज़ के ब्योरे का एक शब्द-थैला, एक बार बना लो
    bag = {x["id"]: words(" ".join(str(x.get(k, "")) for k in
                                   ("want", "shows", "setting", "need", "mood")))
           for x in shelf}
    by_id = {x["id"]: x for x in shelf}

    taken, joined, left = set(), 0, []
    for b in beats:
        if b.get("evidence"):                    # हाथ से तय किया हुआ — छेड़ो मत
            taken.add(b["evidence"])
            continue
        q = words(b.get("query", "")) | words(" ".join(b.get("query_alt") or []))
        if not q:
            left.append(b.get("at", "?"))
            continue
        best, score = None, 0
        for sid, sw in bag.items():
            if sid in taken and not a.reuse:
                continue
            n = len(q & sw)
            if n > score:
                best, score = sid, n
        if best and score >= a.min:
            b["evidence"] = best
            taken.add(best)
            joined += 1
            print(f"  ✓ {str(b.get('at',''))[:28]:30} → {best:34} ({score} शब्द)")
        else:
            left.append(b.get("at", "?"))

    print(f"\n  जुड़े {joined} beats, ताक़ पर {len(shelf)} चीज़ें, "
          f"{len(left)} beats अब भी अपनी खोज पर")
    if left:
        print("  बचे हुए: " + ", ".join(str(x)[:22] for x in left[:12])
              + (" …" if len(left) > 12 else ""))
    if not a.dry_run:
        pf.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  लिखा: {pf}")


if __name__ == "__main__":
    main()
