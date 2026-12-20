"""आवाज़ के नीचे संगीत — बोलते समय दबा, चुप्पी में खुला.

README का कदम 7. दो काम हैं, और मुश्किल दूसरा है:

1. संगीत को आवाज़ के नीचे लगाना.
2. **Ducking** — जब narrator बोले तब संगीत अपने आप नीचे चला जाए, और जहाँ वह
   रुके वहाँ भर आए. बिना इसके या तो शब्द दबते हैं, या संगीत सुनाई ही नहीं देता.

यह ffmpeg के `sidechaincompress` से होता है: आवाज़ ही वह हाथ है जो संगीत का
गला दबाता है. attack छोटा (बोलते ही दबे), release लंबा (चुप होते ही धीरे-धीरे
भरे, झटके से नहीं).

    python scripts/mix_audio.py cache/petrov-vo/vo.wav --music bed.mp3 -o mixed.wav
    python scripts/mix_audio.py vo.wav --music bed.mp3 --sfx 12.4:whoosh.wav -o out.wav

संगीत न हो तो `--tone` से एक सादा गहरा drone बन जाता है — जाँचने के लिए,
असली video के लिए नहीं.
"""
import argparse, json, math, os, re, subprocess, sys, wave
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SR = 48000


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg रुका:\n" + (r.stderr or "")[-700:])
    return r


def seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        sys.exit(f"{path} की लंबाई नहीं पढ़ी गई")


def loudness(path):
    """EBU R128 — बोलने से पहले और बाद, दोनों बार नापने के लिए."""
    # loudnorm अपना JSON INFO स्तर पर लिखता है — "-v error" उसे निगल जाता है
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                        "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", r.stderr, re.S)
    return json.loads(m.group(0)) if m else {}


def drone(dest, secs):
    """जाँचने भर का गहरा drone — दो पास-पास की आवाज़ें, धीमी धड़कन के साथ."""
    run(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", f"sine=frequency=55:duration={secs:.2f}:sample_rate={SR}",
         "-f", "lavfi", "-i", f"sine=frequency=82.4:duration={secs:.2f}:sample_rate={SR}",
         "-filter_complex",
         "[0:a]volume=0.5[a];[1:a]volume=0.26[b];[a][b]amix=inputs=2:normalize=0,"
         "tremolo=f=0.12:d=0.3,lowpass=f=320,aformat=channel_layouts=mono",
         "-c:a", "pcm_s16le", str(dest)])
    return dest


def main():
    ap = argparse.ArgumentParser(description="आवाज़ + संगीत + sound effects, ducking के साथ")
    ap.add_argument("voice", help="narrator की wav")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--music", help="संगीत की फ़ाइल")
    ap.add_argument("--tone", action="store_true", help="संगीत की जगह सादा drone (सिर्फ़ जाँच)")
    ap.add_argument("--sfx", nargs="*", default=[], metavar="SEC:FILE",
                    help="जैसे 12.4:whoosh.wav — उस पल पर बजेगा")
    ap.add_argument("--bed", type=float, default=-26.0,
                    help="संगीत का अपना स्तर, dB में (default -26: पीछे रहे, सामने नहीं)")
    ap.add_argument("--duck", type=float, default=7.0,
                    help="बोलते समय संगीत कितना और दबे (dB)")
    ap.add_argument("--target", type=float, default=-14.0, help="आख़िरी स्तर, LUFS")
    a = ap.parse_args()

    vo = Path(a.voice)
    if not vo.is_file():
        sys.exit(f"{vo} नहीं मिली")
    dur = seconds(vo)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.parent / "_mix_tmp"
    tmp.mkdir(exist_ok=True)

    music = Path(a.music) if a.music else None
    if a.tone and not music:
        music = drone(tmp / "drone.wav", dur)
        print(f"  संगीत : सादा drone ({dur:.1f}s) — सिर्फ़ जाँच के लिए")
    elif music:
        print(f"  संगीत : {music.name} ({seconds(music):.1f}s)")

    if not music and not a.sfx:
        sys.exit("न संगीत, न sfx — मिलाने को कुछ नहीं")

    ins = ["-i", str(vo)]
    parts, mixes = [], []
    # आवाज़ दो काम करती है: सुनाई देना, और संगीत को दबाना. इसलिए उसकी नक़ल बनानी पड़ती है.
    parts.append("[0:a]aformat=sample_fmts=fltp:sample_rates=%d:channel_layouts=stereo,"
                 "asplit=2[vo][key]" % SR)
    n = 1
    if music:
        ins += ["-stream_loop", "-1", "-i", str(music)]
        parts.append(
            f"[{n}:a]aformat=sample_fmts=fltp:sample_rates={SR}:channel_layouts=stereo,"
            f"atrim=0:{dur:.3f},asetpts=N/SR/TB,volume={a.bed}dB,"
            f"afade=t=in:st=0:d=2.5,afade=t=out:st={max(0, dur - 3.5):.3f}:d=3.5[bed]")
        # यहीं असली काम: आवाज़ (key) संगीत (bed) को दबाती है
        ratio = max(1.0, min(20.0, a.duck))
        parts.append(f"[bed][key]sidechaincompress=threshold=0.03:ratio={ratio:.1f}:"
                     f"attack=12:release=420:makeup=1[ducked]")
        mixes.append("[ducked]")
        n += 1
    for item in a.sfx:
        if ":" not in item:
            sys.exit(f"--sfx ऐसे दो: 12.4:file.wav (मिला: {item})")
        at, f = item.rsplit(":", 1)
        if not Path(f).is_file():
            sys.exit(f"{f} नहीं मिली")
        ins += ["-i", f]
        ms = int(float(at) * 1000)
        parts.append(f"[{n}:a]aformat=sample_fmts=fltp:sample_rates={SR}:"
                     f"channel_layouts=stereo,adelay={ms}|{ms},volume=-9dB[s{n}]")
        mixes.append(f"[s{n}]")
        n += 1

    chain = ";".join(parts) + ";" + "[vo]" + "".join(mixes) + \
        f"amix=inputs={1 + len(mixes)}:normalize=0:dropout_transition=0," \
        f"atrim=0:{dur:.3f},alimiter=limit=0.97[mix]"
    rough = tmp / "rough.wav"
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", chain,
         "-map", "[mix]", "-c:a", "pcm_s24le", "-ar", str(SR), str(rough)])

    # आख़िर में पूरा मिश्रण YouTube के स्तर पर
    m = loudness(rough)
    if m:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(rough), "-af",
             f"loudnorm=I={a.target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:"
             f"measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
             f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
             "-ar", str(SR), "-c:a", "pcm_s24le", str(out)])
    else:
        rough.replace(out)
    after = loudness(out)
    print(f"  ducking: बोलते समय संगीत {a.duck:.0f} dB और नीचे "
          f"(attack 12ms, release 420ms)")
    print(f"  स्तर   : {m.get('input_i','?')} -> {after.get('input_i','?')} LUFS")
    print(f"  लिखा   : {out}  ({seconds(out):.2f}s)")
    for f in tmp.glob("*"):
        if f != out:
            f.unlink(missing_ok=True)
    tmp.rmdir() if not any(tmp.iterdir()) else None


if __name__ == "__main__":
    sys.exit(main())
