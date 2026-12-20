"""
word timestamps + audio -> एक तैयार HyperFrames project.

transcribe.py का JSON लेकर ऐसा HTML बनाता है जिसमें हर शब्द अपने असली time पर आता है,
और चुने हुए शब्द पर लाल callout ठीक उसी पल लगता है.

    python scripts/build_sync_video.py cache/jfk-words.json cache/jfk.flac -o projects/demo \
        --brand VERIOVA --highlight Americans,country --callout country

फिर:
    cd projects/demo && npx hyperframes check && npx hyperframes render
"""
import argparse, html, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "sync-captions" / "index.html.tmpl"
TAIL = 1.0  # आख़िरी शब्द के बाद साँस लेने का वक़्त


def norm(s: str) -> str:
    return s.strip(".,!?;:\"'").lower()


def main() -> int:
    try:  # Windows console is cp1252; our messages are Hindi+English
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Build a word-synced HyperFrames project")
    ap.add_argument("words", help="JSON from scripts/transcribe.py")
    ap.add_argument("audio", help="the audio file those timestamps came from")
    ap.add_argument("-o", "--out", required=True, help="project folder to create")
    ap.add_argument("--brand", default="VERIOVA")
    ap.add_argument("--label", default="WhisperX &middot; word-level sync")
    ap.add_argument("--highlight", default="", help="comma-separated words shown in yellow")
    ap.add_argument("--callout", default="", help="one word to circle in red when spoken")
    ap.add_argument("--force", action="store_true", help="overwrite the project folder")
    a = ap.parse_args()

    if not TEMPLATE.is_file():
        print(f"ERROR: template missing: {TEMPLATE}", file=sys.stderr)
        return 1
    wpath, apath = Path(a.words), Path(a.audio)
    for p in (wpath, apath):
        if not p.is_file():
            print(f"ERROR: not found: {p}", file=sys.stderr)
            return 1

    data = json.loads(wpath.read_text(encoding="utf-8"))
    words = data.get("words", [])
    if not words:
        print("ERROR: no words in JSON", file=sys.stderr)
        return 1

    out = Path(a.out)
    if out.exists():
        if not a.force:
            print(f"ERROR: {out} already exists (use --force)", file=sys.stderr)
            return 1
        shutil.rmtree(out)
    (out / "assets").mkdir(parents=True)

    # audio -> wav 48k stereo, जो Chrome और render दोनों पक्के तौर पर पढ़ते हैं
    wav = out / "assets" / "vo.wav"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(apath),
                        "-ar", "48000", "-ac", "2", str(wav)])
    if r.returncode != 0 or not wav.is_file():
        print("ERROR: ffmpeg could not convert the audio", file=sys.stderr)
        return 1

    audio_dur = float(data.get("duration") or words[-1]["e"])
    total = round(max(audio_dur, words[-1]["e"]) + TAIL, 2)

    keys = {norm(x) for x in a.highlight.split(",") if x.strip()}
    target, t_start = -1, 0.0
    if a.callout:
        want = norm(a.callout)
        hit = next((i for i, w in enumerate(words) if norm(w["w"]) == want), None)
        if hit is None:
            print(f"WARNING: callout word {a.callout!r} not spoken - skipping the red circle")
        else:
            target, t_start = hit, words[hit]["s"]

    spans = "\n        ".join(
        f'<span class="{"w key" if norm(w["w"]) in keys else "w"}" id="w{i}" '
        f'data-s="{w["s"]}" data-e="{w["e"]}">{html.escape(w["w"])}</span>'
        for i, w in enumerate(words))
    wjson = json.dumps([{"i": i, "s": w["s"], "e": w["e"]} for i, w in enumerate(words)])

    doc = TEMPLATE.read_text(encoding="utf-8")
    for k, v in {"__TOTAL__": total, "__AUDIO__": "vo.wav", "__AUDIO_DUR__": round(audio_dur, 2),
                 "__BRAND__": html.escape(a.brand), "__LABEL__": a.label,
                 "__WORDS_HTML__": spans, "__WORDS_JSON__": wjson,
                 "__TARGET__": target, "__T_START__": t_start}.items():
        doc = doc.replace(k, str(v))
    if "__" in doc.replace("__timelines", ""):
        print("WARNING: an unfilled placeholder may remain in the HTML")

    (out / "index.html").write_text(doc, encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({"id": out.name, "name": out.name}, indent=1),
                                   encoding="utf-8")
    (out / "hyperframes.json").write_text(json.dumps({
        "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
        "paths": {"blocks": "compositions", "components": "compositions/components",
                  "assets": "assets"},
        "media": {"autoProxy": True}}, indent=2), encoding="utf-8")
    shutil.copy2(wpath, out / "words.json")

    print(f"project: {out.resolve()}")
    print(f"{len(words)} words | {total}s | callout: "
          f"{words[target]['w'] + ' @ ' + str(t_start) + 's' if target >= 0 else 'none'}")
    print(f"\nnext:\n  cd {out}\n  npx hyperframes check\n  npx hyperframes render")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
