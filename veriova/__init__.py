"""Veriova studio का bootstrap — हर script के सबसे ऊपर यह import होता है.

यह package **repo में** रहता है, `.venv` में नहीं. पहले यही काम
`.venv/Lib/site-packages/zz_creator_studio_ffmpeg7.pth` करता था, पर वह virtualenv
के अंदर था: `.venv` मिटाकर दोबारा बनाते ही गायब, और WhisperX बिना साफ़ error के
टूट जाता. अब यह git में है, इसलिए clone करते ही साथ आता है.

    from veriova import ensure_ffmpeg
    ensure_ffmpeg()
"""
__all__ = ["ensure_ffmpeg"]


def ensure_ffmpeg(quiet: bool = True):
    # देर से import, ताकि `python -m veriova.bootstrap` पर runpy चेतावनी न दे
    from .bootstrap import ensure_ffmpeg as _f
    return _f(quiet=quiet)
