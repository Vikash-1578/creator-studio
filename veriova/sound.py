"""फ़िल्म की अपनी आवाज़ें — ख़रीदी हुई नहीं, बनाई हुई.

क्यों बनाई हुई: Veriova का नियम है कि परदे पर जो चीज़ दिखे वह उसी script की
हो, किसी library से उठाई हुई नहीं. आवाज़ पर भी वही नियम लगता है. किसी stock
पैकेट का "whoosh" हर channel में एक जैसा बजता है; Oko के console का अलार्म
असल में एक सुर था, और वह सुर गिना जा सकता है.

और एक व्यावहारिक वजह: Pixabay की audio API हमारी key को 403 कहती है, और
vidIQ का संगीत 25 credits माँगता है जबकि खाते में 15 हैं. इसलिए यहाँ सिर्फ़
ffmpeg के lavfi जनरेटर चलते हैं — न कोई install, न कोई खाता, न कोई licence.

हर आवाज़ अपने मानकों से तय होती है, इसलिए दो बार चलाने पर एक ही फ़ाइल बनती है.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

SR = 48000

# पश्चिमी पर्दे का नीचला सुर. documentary का bed इन्हीं पर बैठता है: जड़, पाँचवाँ
# और ऊपर का तीसरा — उदास लगे पर भारी न हो.
KEYS = {
    "a_minor":  (55.00, 82.41, 130.81),   # A1  E2  C3
    "d_minor":  (73.42, 110.00, 174.61),  # D2  A2  F3
    "c_minor":  (65.41, 98.00, 155.56),   # C2  G2  Eb3
    "e_minor":  (82.41, 123.47, 196.00),  # E2  B2  G3
}


def _ff(args):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", *args],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:400])


def _wav(dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest


# ---------------------------------------------------------------- संगीत

def bed(dest, secs, key="a_minor", swell=0.0, bright=320):
    """फ़िल्म के नीचे चलता रहने वाला सुर.

    तीन आवाज़ें एक साथ: जड़ सबसे भारी, पाँचवाँ उसका साथ, तीसरा सबसे धीमा — वही
    रंग तय करता है. tremolo बहुत धीमा (0.1 Hz) रखा है ताकि साँस जैसा लगे, धड़कन
    जैसा नहीं. lowpass ऊपर की कड़क काट देता है, वरना आवाज़ पर चढ़ जाता है.

    swell: 0 से 1 — कहानी जैसे-जैसे कसती है, सुर ज़रा ऊपर उठता है.
    """
    dest = _wav(dest)
    f1, f2, f3 = KEYS[key]
    cut = int(bright * (1 + swell * 1.6))
    _ff(["-f", "lavfi", "-i", f"sine=frequency={f1:.2f}:duration={secs:.2f}:sample_rate={SR}",
         "-f", "lavfi", "-i", f"sine=frequency={f2:.2f}:duration={secs:.2f}:sample_rate={SR}",
         "-f", "lavfi", "-i", f"sine=frequency={f3:.2f}:duration={secs:.2f}:sample_rate={SR}",
         "-filter_complex",
         f"[0:a]volume=0.52[a];[1:a]volume={0.22 + swell * 0.10:.3f}[b];"
         f"[2:a]volume={0.09 + swell * 0.12:.3f}[c];"
         f"[a][b][c]amix=inputs=3:normalize=0,tremolo=f=0.10:d=0.22,"
         f"lowpass=f={cut},afade=t=in:st=0:d=2.5,"
         f"afade=t=out:st={max(0, secs - 3):.2f}:d=3,"
         f"aformat=channel_layouts=stereo:sample_fmts=s16",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


def pulse(dest, secs, bpm=52, key="a_minor"):
    """धीमी धड़कन — तब, जब समय बीत रहा हो और सुनने वाले को वह महसूस हो.

    52 bpm जान-बूझकर: आराम की नब्ज़ से भी धीमी, इसलिए बेचैन करती है.
    """
    dest = _wav(dest)
    f1 = KEYS[key][0]
    hz = bpm / 60.0
    _ff(["-f", "lavfi", "-i", f"sine=frequency={f1:.2f}:duration={secs:.2f}:sample_rate={SR}",
         "-af", f"tremolo=f={hz:.4f}:d=0.92,lowpass=f=140,volume=0.42,"
                f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0, secs - 2):.2f}:d=2,"
                f"aformat=channel_layouts=stereo:sample_fmts=s16",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


def riser(dest, secs=4.0, lo=90, hi=900):
    """नीचे से ऊपर चढ़ता सुर — किसी मोड़ से ठीक पहले. कटाव पर ख़त्म होना चाहिए."""
    dest = _wav(dest)
    _ff(["-f", "lavfi",
         "-i", f"sine=frequency={lo}:duration={secs:.2f}:sample_rate={SR}",
         "-af", f"asetrate={SR}*1,atempo=1,"
                f"volume=0.0001+0.5*t/{secs:.2f}:eval=frame,"
                f"highpass=f=60,aformat=channel_layouts=stereo:sample_fmts=s16",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


# ------------------------------------------------- इसी फ़िल्म की अपनी आवाज़ें

def oko_alarm(dest, secs=3.0):
    """Oko के console का अलार्म.

    सोवियत चेतावनी-घंटियाँ एक सादा चौकोर सुर थीं, तेज़ी से चालू-बंद होता हुआ —
    आज के फ़िल्मी अलार्म जैसा चढ़ाव-उतार नहीं. 800 Hz, 4 बार प्रति सेकंड.
    """
    dest = _wav(dest)
    _ff(["-f", "lavfi", "-i", f"sine=frequency=800:duration={secs:.2f}:sample_rate={SR}",
         "-af", "tremolo=f=4:d=1,highpass=f=400,lowpass=f=3200,volume=0.38,"
                "aformat=channel_layouts=stereo:sample_fmts=s16",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


def mains_hum(dest, secs):
    """50 Hz की भिनभिनाहट — सोवियत बिजली 50 Hz पर चलती थी.

    यह सुनाई नहीं देती, महसूस होती है: कमरा भरा हुआ लगता है. बहुत धीमी रखो.
    """
    dest = _wav(dest)
    _ff(["-f", "lavfi", "-i", f"sine=frequency=50:duration={secs:.2f}:sample_rate={SR}",
         "-f", "lavfi", "-i", f"sine=frequency=150:duration={secs:.2f}:sample_rate={SR}",
         "-filter_complex",
         "[0:a]volume=0.10[a];[1:a]volume=0.03[b];[a][b]amix=inputs=2:normalize=0,"
         "aformat=channel_layouts=stereo:sample_fmts=s16",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


def relay_click(dest):
    """एक relay का खटका — शोर का बहुत छोटा टुकड़ा, तुरंत बंद."""
    dest = _wav(dest)
    _ff(["-f", "lavfi", "-i", f"anoisesrc=d=0.05:c=white:r={SR}:a=0.5",
         "-af", "highpass=f=900,lowpass=f=5000,"
                "afade=t=out:st=0.012:d=0.038,volume=0.55,"
                "aformat=channel_layouts=stereo:sample_fmts=s16",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


def paper(dest):
    """काग़ज़ पलटने की आवाज़ — "खुली फ़ाइल" वाले रूप के लिए, दृश्य बदलने पर."""
    dest = _wav(dest)
    _ff(["-f", "lavfi", "-i", f"anoisesrc=d=0.42:c=pink:r={SR}:a=0.35",
         "-af", "highpass=f=1600,lowpass=f=9000,tremolo=f=11:d=0.7,"
                "afade=t=in:st=0:d=0.05,afade=t=out:st=0.18:d=0.24,volume=0.30,"
                "aformat=channel_layouts=stereo:sample_fmts=s16",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


def sub_hit(dest):
    """नीचे से एक धक्का — किसी भारी बात के ठीक नीचे. कम इस्तेमाल करो."""
    dest = _wav(dest)
    _ff(["-f", "lavfi", "-i", f"sine=frequency=44:duration=1.1:sample_rate={SR}",
         "-af", "volume=0.75-0.68*t:eval=frame,lowpass=f=120,"
                "aformat=channel_layouts=stereo:sample_fmts=s16",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


MAKERS = {
    "bed": bed, "pulse": pulse, "riser": riser,
    "oko-alarm": oko_alarm, "mains-hum": mains_hum,
    "relay-click": relay_click, "paper": paper, "sub-hit": sub_hit,
}
