"""torchcodec को ffmpeg की shared libraries ढूँढने लायक़ बनाओ.

**Windows पर `PATH` काम नहीं करता.** Python 3.8 से DLL की खोज `PATH` से नहीं होती
(CPython का जानबूझकर किया बदलाव, सुरक्षा के लिए) — `os.add_dll_directory()` से
होती है. इसीलिए ffmpeg PATH में होते हुए भी torchcodec को नहीं मिलता, और error
साफ़ नहीं बताता कि कमी किस चीज़ की है.

यह module तीन जगह ffmpeg की libraries ढूँढता है, इसी क्रम में:

1. `VERIOVA_FFMPEG_DIR` — आपने ख़ुद बताया हो तो वही
2. repo का `tools/ffmpeg7/`
3. किसी pip package के साथ आई libraries (जैसे PyAV), अगर मिलें

मिलते ही उसे DLL खोज में जोड़ देता है. Linux/macOS पर कुछ करने की ज़रूरत नहीं —
वहाँ loader `LD_LIBRARY_PATH` / rpath से ख़ुद ढूँढ लेता है — इसलिए वहाँ यह चुपचाप
कुछ नहीं करता.

    from veriova import ensure_ffmpeg
    ensure_ffmpeg()
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDORED = ROOT / "tools" / "ffmpeg7"

# ffmpeg 7 की वे libraries जिनके बिना torchcodec 0.7 नहीं चलता
NEEDED = ("avcodec", "avformat", "avutil", "swresample", "swscale")

_done = False


def _has_libs(d: Path) -> bool:
    if not d.is_dir():
        return False
    names = [f.name.lower() for f in d.iterdir() if f.is_file()]
    return all(any(n.startswith(lib) for n in names) for lib in NEEDED)


def candidates():
    """जहाँ-जहाँ ffmpeg की libraries हो सकती हैं, पसंद के क्रम में."""
    told = os.environ.get("VERIOVA_FFMPEG_DIR")
    if told:
        yield Path(told)
    yield VENDORED
    # कुछ pip packages अपनी ffmpeg libraries साथ लाते हैं
    for mod in ("av",):
        try:
            m = __import__(mod)
        except ImportError:
            continue
        p = Path(getattr(m, "__file__", "") or "").parent
        for sub in (p, p / ".libs", p.parent / f"{mod}.libs"):
            if _has_libs(sub):
                yield sub


def ensure_ffmpeg(quiet: bool = True) -> Path | None:
    """ffmpeg की libraries DLL खोज में जोड़ो. जो folder इस्तेमाल हुआ वही लौटाता है.

    एक बार चल जाने के बाद दोबारा कुछ नहीं करता, इसलिए कई scripts से बुलाना सुरक्षित है.
    """
    global _done
    if _done or sys.platform != "win32":
        _done = True
        return None
    for d in candidates():
        if _has_libs(d):
            os.add_dll_directory(str(d))
            # कुछ पुराने loaders अब भी PATH देखते हैं — दोनों कर देते हैं
            os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")
            _done = True
            if not quiet:
                print(f"ffmpeg libraries: {d}")
            return d
    _done = True
    if not quiet:
        print("ffmpeg की shared libraries नहीं मिलीं — "
              "`python -m veriova.bootstrap --check` चलाकर देखो")
    return None


def check() -> int:
    """सब ठीक है या नहीं, साफ़-साफ़ बताओ. यही CI और नए setup में चलाना है."""
    # Windows का console default में cp1252 है और देवनागरी पर गिर जाता है
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print(f"मंच        : {sys.platform}")
    if sys.platform != "win32":
        print("Windows नहीं — यहाँ कुछ जोड़ने की ज़रूरत नहीं")
    used = ensure_ffmpeg(quiet=True)
    print(f"ffmpeg libs: {used or 'नहीं मिलीं'}")
    for d in (VENDORED,):
        print(f"  {d}  ->  {'है' if _has_libs(d) else 'नहीं'}")
    ok = True
    try:
        import torchcodec
        print(f"torchcodec : {getattr(torchcodec, '__version__', 'लगा हुआ')}")
        from torchcodec.decoders import AudioDecoder  # noqa: F401
        print("             AudioDecoder खुल गया — ffmpeg मिल गई")
    except Exception as e:
        ok = False
        print(f"torchcodec : टूटा — {type(e).__name__}: {str(e)[:160]}")
    try:
        import torch
        print(f"torch      : {torch.__version__} | CUDA {torch.version.cuda} | "
              f"GPU {'हाँ' if torch.cuda.is_available() else 'नहीं'}")
    except Exception as e:
        ok = False
        print(f"torch      : टूटा — {type(e).__name__}")
    print("\n" + ("सब ठीक है" if ok else
                  "कुछ टूटा है — docs/tools-setup.md देखो"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(check())
