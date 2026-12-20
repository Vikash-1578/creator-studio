"""
Audio -> word-level timestamps (WhisperX, GPU).

आवाज़ से हर शब्द का सही time निकालता है. यही studio के hard rule की बुनियाद है:
voice जो बोले, screen पर वही दिखे, ठीक उसी पल.

    python scripts/transcribe.py cache/jfk.flac
    python scripts/transcribe.py audio.wav --model large-v3 --language hi -o words.json
"""
import argparse, json, sys
from pathlib import Path

# repo का bootstrap: Windows पर torchcodec को ffmpeg की shared libraries दिखाता है.
# `PATH` से यह काम नहीं होता — Python 3.8 से DLL की खोज उसे नहीं देखती.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from veriova import ensure_ffmpeg  # noqa: E402

ensure_ffmpeg()


def main() -> int:
    try:  # Windows console is cp1252; our messages are Hindi+English
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="WhisperX word-level timestamps")
    ap.add_argument("audio", help="audio file (wav/mp3/flac/m4a...)")
    ap.add_argument("-o", "--out", help="output JSON (default: <audio>-words.json)")
    ap.add_argument("--model", default="tiny",
                    help="whisper model: tiny / base / small / medium / large-v3 (default: tiny)")
    ap.add_argument("--language", default="en", help="language code, e.g. en / hi (default: en)")
    ap.add_argument("--device", default=None, help="cuda or cpu (default: cuda if available)")
    ap.add_argument("--batch-size", type=int, default=8)
    a = ap.parse_args()

    src = Path(a.audio)
    if not src.is_file():
        print(f"ERROR: audio not found: {src}", file=sys.stderr)
        return 1

    import torch, whisperx
    dev = a.device or ("cuda" if torch.cuda.is_available() else "cpu")
    ctype = "float16" if dev == "cuda" else "int8"
    print(f"device={dev}  model={a.model}  language={a.language}", flush=True)

    audio = whisperx.load_audio(str(src))
    dur = len(audio) / 16000
    print(f"audio: {dur:.2f}s", flush=True)

    model = whisperx.load_model(a.model, dev, compute_type=ctype, language=a.language)
    res = model.transcribe(audio, batch_size=a.batch_size)

    align_model, meta = whisperx.load_align_model(language_code=a.language, device=dev)
    aligned = whisperx.align(res["segments"], align_model, meta, audio, dev,
                             return_char_alignments=False)

    words, dropped = [], 0
    for seg in aligned["segments"]:
        for w in seg.get("words", []):
            # alignment can fail on a word (numerals, odd tokens) -> no start/end
            if "start" in w and "end" in w:
                words.append({"w": w["word"].strip(),
                              "s": round(float(w["start"]), 3),
                              "e": round(float(w["end"]), 3)})
            else:
                dropped += 1

    if not words:
        print("ERROR: no word timestamps produced", file=sys.stderr)
        return 1

    out = Path(a.out) if a.out else src.with_name(src.stem + "-words.json")
    out.write_text(json.dumps({"audio": src.name, "duration": round(dur, 3),
                               "language": a.language, "model": a.model,
                               "words": words}, ensure_ascii=False, indent=1), encoding="utf-8")

    text = " ".join(w["w"] for w in words)
    print(f"\n{len(words)} words -> {out}")
    if dropped:
        print(f"WARNING: {dropped} word(s) had no timestamp and were skipped")
    print(f"text: {text[:160]}{'...' if len(text) > 160 else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
