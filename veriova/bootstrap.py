"""audio-stack की जाँच, और ज़रूरत पड़े तो ffmpeg की libraries दिखाना.

**पहले यहाँ क्या था, और वह ग़लत क्यों था.** `.venv` के अंदर एक `.pth` फ़ाइल
torchcodec को `tools/ffmpeg7/` की DLL दिखाती थी, और repo में 152 MB की वे
libraries पड़ी थीं. जाँचने पर निकला कि **WhisperX torchcodec इस्तेमाल करता ही
नहीं** — वह `ffmpeg` command चलाकर audio पढ़ता है (`whisperx/audio.py` का
`load_audio()`). torchcodec सिर्फ़ pyannote लाता है, और pyannote उसे try/except
में रखता है: न मिले तो बस एक warning. यानी 152 MB और वह `.pth` दोनों बेकार थे.

जाँचकर देखा: `tools/ffmpeg7/` पूरा हटाकर WhisperX वही 415 शब्द निकालता है,
GPU पर, बिना किसी error के.

**तो अब किस चीज़ की ज़रूरत है:**

* WhisperX  → `ffmpeg` command PATH में (कोई भी version)
* torch     → cu128 build, क्योंकि RTX 5050 (Blackwell, sm_120)
* torchcodec→ किसी चीज़ की ज़रूरत नहीं; न चले तो कुछ नहीं बिगड़ता

`ensure_ffmpeg()` अब भी है, पर सिर्फ़ उस दिन के लिए जब कोई नई dependency सचमुच
torchcodec माँगे. कुछ मिले नहीं तो चुपचाप कुछ नहीं करता.

Windows पर `PATH` से DLL नहीं मिलतीं — Python 3.8 से DLL की खोज उसे देखती ही
नहीं (CPython का जानबूझकर किया बदलाव), खोज `os.add_dll_directory()` से होती है.
इसीलिए वह error इतना उलझाने वाला था. `.pth` का रास्ता अब वैसे भी बंद है:
PEP 829 के तहत उसकी import-lines 3.15 से deprecated हैं और 3.18-3.19 में चुपचाप
अनदेखी कर दी जाएँगी.

    from veriova import ensure_ffmpeg
    ensure_ffmpeg()

नया `.venv` बनाने के बाद सबसे पहले यह चलाओ:

    ./.venv/Scripts/python.exe -m veriova.bootstrap
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# torchcodec 0.7 को ffmpeg 4-7 की libraries चाहिए (8 नहीं चलती), और ठीक ये छह:
NEEDED = ("avcodec", "avformat", "avutil", "avfilter", "swscale", "swresample")

_done = False
_handles = []        # DLL directory का handle ज़िंदा रखना पड़ता है


def _has_libs(d: Path) -> bool:
    if not d.is_dir():
        return False
    names = [f.name.lower() for f in d.iterdir() if f.is_file()]
    return all(any(n.startswith(lib) for n in names) for lib in NEEDED)


def candidates():
    """जहाँ ffmpeg की shared libraries हो सकती हैं, पसंद के क्रम में."""
    told = os.environ.get("VERIOVA_FFMPEG_DIR")
    if told:
        yield Path(told)
    yield ROOT / "tools" / "ffmpeg7"


def ensure_ffmpeg(quiet: bool = True) -> Path | None:
    """मिल जाएँ तो ffmpeg की libraries DLL खोज में जोड़ो, वरना चुपचाप छोड़ दो.

    आज किसी को इसकी ज़रूरत नहीं — WhisperX `ffmpeg` command से काम चलाता है.
    यह सिर्फ़ उस दिन के लिए रखा है जब कोई dependency torchcodec माँगे.
    """
    global _done
    if _done or sys.platform != "win32":
        _done = True
        return None
    _done = True
    for d in candidates():
        if _has_libs(d):
            _handles.append(os.add_dll_directory(str(d)))
            if not quiet:
                print(f"ffmpeg libraries: {d}")
            return d
    return None


def _ffmpeg_version():
    exe = shutil.which("ffmpeg")
    if not exe:
        return None, None
    try:
        out = subprocess.run([exe, "-version"], capture_output=True, text=True,
                             timeout=20).stdout.splitlines()[0]
        return exe, out.split(" version ")[-1].split()[0]
    except Exception:
        return exe, "?"


def check() -> int:
    """असली stack ठीक है या नहीं. नया .venv बनाने के बाद यही चलाना है."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ok = True
    print(f"मंच        : {sys.platform}  |  Python {sys.version.split()[0]}")

    exe, ver = _ffmpeg_version()
    if exe:
        print(f"ffmpeg     : {ver}  ({exe})")
    else:
        ok = False
        print("ffmpeg     : नहीं मिला — WhisperX इसी से audio पढ़ता है, "
              "यह सबसे ज़रूरी चीज़ है")

    try:
        import torch
        gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
        print(f"torch      : {torch.__version__} | CUDA {torch.version.cuda} | "
              f"{gpu or 'GPU नहीं दिख रहा — सब CPU पर चलेगा, बहुत धीमा'}")
        if not gpu:
            ok = False
    except Exception as e:
        ok = False
        print(f"torch      : टूटा — {type(e).__name__}: {str(e)[:120]}")

    try:
        import whisperx  # noqa: F401
        from whisperx.audio import load_audio  # noqa: F401
        print("whisperx   : ठीक है (ffmpeg command से audio पढ़ता है)")
    except Exception as e:
        ok = False
        print(f"whisperx   : टूटा — {type(e).__name__}: {str(e)[:120]}")

    try:
        import librosa  # noqa: F401
        import soundfile  # noqa: F401
        print("librosa    : ठीक है")
    except Exception as e:
        ok = False
        print(f"librosa    : टूटा — {type(e).__name__}")

    # torchcodec वैकल्पिक है: न चले तो कुछ नहीं बिगड़ता
    ensure_ffmpeg()
    try:
        from torchcodec.decoders import AudioDecoder  # noqa: F401
        print("torchcodec : चल रहा है (ज़रूरी नहीं, बस चल रहा है)")
    except Exception:
        print("torchcodec : नहीं चल रहा — कोई बात नहीं, कुछ भी इसे इस्तेमाल "
              "नहीं करता. pyannote बस एक warning देता है.")

    print("\n" + ("सब ठीक है" if ok else
                  "कुछ टूटा है — docs/tools-setup.md देखो"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(check())
