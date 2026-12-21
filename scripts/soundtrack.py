"""फ़िल्म का पूरा sound — bed बनाओ, मौक़े की आवाज़ें रखो, आवाज़ के नीचे मिलाओ.

एक ही हुक्म में: plans/<name>/sound.json पढ़ो, veriova.sound से हर टुकड़ा बनाओ,
और mix_audio.py से narrator की आवाज़ के साथ मिला दो.

sound.json का रूप:
{
  "key": "a_minor",
  "bed": [ {"at": 0, "until": 92, "swell": 0.0},
           {"at": 92, "until": 171, "swell": 0.6} ],
  "cues": [ {"at": 3.2,  "what": "paper"},
            {"at": 41.0, "what": "oko-alarm", "secs": 2.4},
            {"at": 95.5, "what": "sub-hit"} ]
}

bed के टुकड़े एक के बाद एक जुड़ते हैं, इसलिए swell बदलने पर सुर बदल जाता है
पर कटाव सुनाई नहीं देता — हर टुकड़ा अपने सिरों पर फीका होकर मिलता है.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from veriova import sound as S                                    # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def build_bed(spec, total, key, tmp):
    """bed के टुकड़े जोड़कर पूरी लंबाई का एक संगीत.

    कोई टुकड़ा न दिया हो तो पूरी फ़िल्म पर एक ही सुर — वही सबसे सुरक्षित है.
    """
    chunks = spec or [{"at": 0, "until": total, "swell": 0.0}]
    files = []
    for i, c in enumerate(chunks):
        a, b = float(c.get("at", 0)), float(c.get("until", total))
        if b <= a:
            continue
        files.append(S.bed(tmp / f"bed{i}.wav", b - a,
                           key=c.get("key", key), swell=float(c.get("swell", 0))))
    if not files:
        return None
    if len(files) == 1:
        return files[0]
    out = tmp / "bed.wav"
    lst = tmp / "bed.txt"
    # concat का list हर पता अपनी ही folder से नापता है, इसलिए सिर्फ़ नाम लिखो
    lst.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", str(out)], check=True)
    return out


def main():
    ap = argparse.ArgumentParser(description="फ़िल्म का sound: bed + मौक़े की आवाज़ें")
    ap.add_argument("plan", help="plans/<name> की folder, या सीधे sound.json")
    ap.add_argument("--voice", required=True, help="narrator की wav")
    ap.add_argument("-o", "--out", required=True, help="मिली हुई आवाज़ कहाँ लिखें")
    ap.add_argument("--bed-db", type=float, default=-26.0)
    ap.add_argument("--duck", type=float, default=7.0)
    a = ap.parse_args()

    p = Path(a.plan)
    jf = p if p.suffix == ".json" else p / "sound.json"
    spec = json.loads(jf.read_text(encoding="utf-8")) if jf.is_file() else {}
    if not jf.is_file():
        print(f"  {jf} नहीं है — पूरी फ़िल्म पर एक सादा सुर रख रहा हूँ")

    vo = Path(a.voice)
    total = seconds(vo)
    tmp = Path(a.out).parent / "_snd"
    tmp.mkdir(parents=True, exist_ok=True)

    key = spec.get("key", "a_minor")
    bed = build_bed(spec.get("bed"), total, key, tmp)
    print(f"  bed   : {key}, {seconds(bed):.1f}s" if bed else "  bed   : कोई नहीं")

    sfx = []
    for i, c in enumerate(spec.get("cues", [])):
        what = c.get("what")
        make = S.MAKERS.get(what)
        if not make:
            print(f"  ✗ '{what}' नाम की कोई आवाज़ नहीं — {sorted(S.MAKERS)}")
            continue
        dest = tmp / f"cue{i}-{what}.wav"
        # जिन आवाज़ों की लंबाई दी जा सकती है उन्हें ही secs भेजो
        make(dest, c["secs"]) if ("secs" in c and what in
                                  ("oko-alarm", "mains-hum", "riser", "pulse", "bed")) else make(dest)
        sfx.append(f'{float(c["at"]):.3f}:{dest}')
        print(f"  cue   : {float(c['at']):7.2f}s  {what}")

    cmd = [sys.executable, str(ROOT / "scripts" / "mix_audio.py"), str(vo),
           "-o", str(a.out), "--bed", str(a.bed_db), "--duck", str(a.duck)]
    if bed:
        cmd += ["--music", str(bed)]
    if sfx:
        cmd += ["--sfx", *sfx]
    sys.exit(subprocess.run(cmd).returncode)


if __name__ == "__main__":
    main()
