"""Veriova studio का bootstrap.

`ensure_ffmpeg()` — Windows पर, अगर ffmpeg की shared libraries कहीं रखी हों तो
उन्हें DLL खोज में जोड़ देता है. आज इसकी किसी को ज़रूरत नहीं: WhisperX `ffmpeg`
command से audio पढ़ता है. पूरी कहानी `bootstrap.py` के ऊपर और
`docs/tools-setup.md` में.

stack ठीक है या नहीं, यह देखने के लिए:

    ./.venv/Scripts/python.exe -m veriova.bootstrap
"""
__all__ = ["ensure_ffmpeg"]


def ensure_ffmpeg(quiet: bool = True):
    # देर से import, ताकि `python -m veriova.bootstrap` पर runpy चेतावनी न दे
    from .bootstrap import ensure_ffmpeg as _f
    return _f(quiet=quiet)
