"""Veriova voiceover: script.md से आवाज़, और उसी से शब्द-दर-शब्द timing.

README का कदम 4. ElevenLabs का `with-timestamps` हर अक्षर का समय लौटाता है, इसलिए
captions **लिखी हुई script** से बनती हैं — आवाज़ को दोबारा सुनकर अंदाज़ा नहीं लगाना
पड़ता. जो लिखा, वही बोला गया, और वही screen पर, ठीक उसी पल.

    python scripts/voiceover.py plans/petrov/script.md -o cache/petrov

बनती हैं: vo.wav (48 kHz), words.json (build scripts इसी को पढ़ती हैं), captions.srt,
और cost.json में उस video का ख़र्च.
"""
import argparse, base64, json, os, re, subprocess, sys, urllib.error, urllib.request
from datetime import date, datetime, timezone

sys.stdout.reconfigure(encoding="utf-8")

API = "https://api.elevenlabs.io/v1/text-to-speech"
MODEL = "eleven_v4"          # सबसे भावपूर्ण. script के frontmatter से बदला जा सकता है.
# आवाज़ के निशान: बोले नहीं जाते, सिर्फ़ लय और भाव तय करते हैं. [pause] असली चुप्पी
# बनाता है, बाकी सिर्फ़ अंदाज़ बदलते हैं. ये alignment में अक्षरों की तरह आते तो हैं,
# पर लगभग शून्य समय लेकर — इसलिए captions बनाते समय इन्हें छाँट देना पड़ता है.
TAG = re.compile(r"\[[a-z][a-z ]{0,18}\]")
# मिज़ाज -> आवाज़. style guide के "आवाज़ का tone" से मेल खाती हैं.
VOICES = {
    "warm storyteller":   ("JBFqnCBsd6RMkjVDRZzb", "George"),
    "steady documentary": ("xPJ01HVyAnwIcYIyG50D", "Jack"),
    "deep suspense":      ("nPczCjzI2devNBz1zQrb", "Brian"),
    "hi warm":            ("dxhwlBCxCrnzRlP4wDeE", "Arjun"),
    "hi steady":          ("RnauXKDOkyVg9FjwISwR", "Raghav"),
    "hi suspense":        ("P1bg08DkjqiVEzOn76yG", "Viraj"),
}
MAX_CHARS = 1800          # एक request में इससे ज़्यादा नहीं; टूट हमेशा पैराग्राफ़ पर


def read_env(path=".env"):
    env = {}
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def read_script(path):
    """script.md से वही पाठ जो बोला जाएगा: frontmatter और टिप्पणियाँ हटाकर."""
    t = open(path, encoding="utf-8").read()
    meta = {}
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        t = t[m.end():]
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)       # निर्देश बोले नहीं जाते
    t = re.sub(r"^#{1,6} .*$", "", t, flags=re.M)      # headings भी नहीं
    paras = [re.sub(r"\s+", " ", p).strip() for p in t.split("\n\n")]
    return meta, [p for p in paras if p]


def chunks(paras, limit=MAX_CHARS):
    out, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) + 1 > limit:
            out.append(cur); cur = p
        else:
            cur = (cur + " " + p).strip()
    if cur:
        out.append(cur)
    return out


def tts(key, voice, text, prev, nxt, settings):
    body = json.dumps({
        "text": text, "model_id": MODEL, "voice_settings": settings,
        # पिछला/अगला हिस्सा भेजने से जोड़ पर आवाज़ का सुर नहीं टूटता
        **({"previous_text": prev[-400:]} if prev else {}),
        **({"next_text": nxt[:400]} if nxt else {}),
    }).encode()
    url = f"{API}/{voice}/with-timestamps?output_format=mp3_44100_128"
    req = urllib.request.Request(url, data=body, headers={
        "xi-api-key": key, "Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def wav_seconds(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path])
    return float(r.stdout.strip())


def loudnorm(path, target=-14.0, tp=-1.5, lra=11.0):
    """आवाज़ को सुनने लायक़ एक जैसे स्तर पर लाओ: दो चक्कर वाला EBU R128 loudnorm.

    ElevenLabs की फ़ाइल करीब -24 LUFS पर आती है. बिना इसके दर्शक को हर बार volume
    बढ़ाना पड़ता है. gain ही बदलता है, लंबाई नहीं, इसलिए शब्दों का समय वैसा ही रहता है.

    -14 का आँकड़ा कहाँ से आया: **YouTube अपना कोई LUFS लक्ष्य नहीं बताता.** यह
    चलन देखकर बना है — YouTube इससे तेज़ audio को दबा देता है पर धीमी को बढ़ाता
    नहीं, इसलिए इसके आसपास रहना सुरक्षित है. प्रसारण का असली मानक EBU R128 है:
    -23 LUFS, true peak -1 dBTP — पर वह TV के लिए है, YouTube के लिए नहीं.
    """
    f = f"loudnorm=I={target}:TP={tp}:LRA={lra}"
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
             "-af", f + ":print_format=json", "-f", "null", os.devnull])
    try:
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    except ValueError:
        return None
    before = float(m["input_i"])
    tmp = path + ".norm.wav"
    r = run(["ffmpeg", "-y", "-v", "error", "-i", path, "-af",
             f + f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
             f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
             f":offset={m['target_offset']}:linear=true:print_format=summary",
             "-ar", "48000", "-ac", "1", tmp])
    if r.returncode:
        return None
    os.replace(tmp, path)
    return before


def words_from_alignment(al, offset):
    """अक्षरों के समय को शब्दों में बाँधो, आवाज़ के निशान छोड़कर.

    [pause] जैसे निशान alignment में अक्षरों की तरह आते हैं पर बोले नहीं जाते.
    अगर वे captions में चले गए तो screen पर "[pause]" लिखा दिखेगा — इसलिए यहीं
    छाँट दिए जाते हैं. [pause] का समय अपने-आप शब्दों के बीच की चुप्पी बन जाता है.
    """
    ch = list(al.get("characters", []))
    st = list(al.get("character_start_times_seconds", []))
    en = list(al.get("character_end_times_seconds", []))
    keep = [True] * len(ch)
    for m in TAG.finditer("".join(ch)):
        a, b = m.span()
        spoken = en[b - 1] - st[a]
        if spoken > 0.9 and m.group(0) != "[pause]":
            print(f"  चेतावनी: {m.group(0)} शायद बोला गया ({spoken:.2f}s) — "
                  f"इसे script से हटाओ")
        for i in range(a, b):
            keep[i] = False
    ch = [c for c, k in zip(ch, keep) if k]
    st = [v for v, k in zip(st, keep) if k]
    en = [v for v, k in zip(en, keep) if k]
    words, cur, s = [], "", None
    for i, c in enumerate(ch):
        if c.isspace():
            if cur:
                words.append({"w": cur, "s": round(s + offset, 3),
                              "e": round(en[i - 1] + offset, 3)})
                cur, s = "", None
            continue
        if not cur:
            s = st[i]
        cur += c
    if cur:
        words.append({"w": cur, "s": round(s + offset, 3),
                      "e": round(en[-1] + offset, 3)})
    return words


# पढ़ने की रफ़्तार के मानक (प्रसारण उद्योग से, अंदाज़े से नहीं):
#   Netflix Timed Text Style Guide — एक लाइन में 42 अक्षर, दो लाइन तक, 20 अक्षर
#   प्रति सेकंड तक (बड़ों के लिए). BBC Subtitle Guidelines — 160-180 शब्द प्रति
#   मिनट, और हर शब्द के लिए कम-से-कम 0.3 सेकंड.
# हम 17 cps पर निशाना रखते हैं (थोड़ी गुंजाइश के साथ) और 20 के ऊपर को ख़राब मानते हैं.
CPS_GOOD, CPS_MAX, MIN_EVENT = 17.0, 20.0, 0.833


def caption_speed(lines):
    """हर caption कितनी तेज़ पढ़नी पड़ती है — और कितनी बहुत तेज़ हैं."""
    out = []
    for text, s, e in lines:
        dur = max(1e-3, e - s)
        out.append({"text": text, "s": s, "e": e, "dur": round(dur, 2),
                    "cps": round(len(text) / dur, 1), "chars": len(text)})
    return out


def srt(words, max_words=7, max_gap=0.7, max_len=3.6, with_lines=False):
    """शब्दों को पढ़ने लायक़ पंक्तियों में बाँधो.

    with_lines=True देने पर (text, शुरू, अंत) की सूची भी लौटाता है, ताकि पढ़ने की
    रफ़्तार नापी जा सके.
    """
    lines, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words
                    or w["s"] - cur[-1]["e"] > max_gap
                    or w["e"] - cur[0]["s"] > max_len
                    or cur[-1]["w"].endswith((".", "?", "!"))):
            lines.append(cur); cur = []
        cur.append(w)
    if cur:
        lines.append(cur)

    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}"

    out, spans = [], []
    for i, ln in enumerate(lines, 1):
        text = " ".join(w["w"] for w in ln)
        spans.append((text, ln[0]["s"], ln[-1]["e"]))
        out.append(f"{i}\n{ts(ln[0]['s'])} --> {ts(ln[-1]['e'])}\n{text}\n")
    body = "\n".join(out)
    return (body, spans) if with_lines else body


def log_cost(path, entry):
    data = {"note": "हर video का ख़र्च, ताकि बजट से बाहर न जाएँ।", "videos": []}
    if os.path.isfile(path):
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception:
            pass
    data.setdefault("videos", [])
    data["videos"] = [v for v in data["videos"] if v.get("video") != entry["video"]]
    data["videos"].append(entry)
    tot = sum(v.get("elevenlabs", {}).get("characters", 0) for v in data["videos"])
    data["total_elevenlabs_characters"] = tot
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return tot


def main():
    ap = argparse.ArgumentParser(description="script.md -> आवाज़ + शब्दों का समय")
    ap.add_argument("script")
    ap.add_argument("-o", "--out", required=True, help="जहाँ vo.wav और words.json जाएँगी")
    ap.add_argument("--mood", help="script के frontmatter पर भारी: " + ", ".join(VOICES))
    ap.add_argument("--voice", help="सीधे voice id")
    ap.add_argument("--cost", default="cost.json")
    ap.add_argument("--dry-run", action="store_true", help="कुछ न बनाओ, सिर्फ़ ख़र्च बताओ")
    a = ap.parse_args()

    key = read_env().get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit(".env में ELEVENLABS_API_KEY नहीं है")

    meta, paras = read_script(a.script)
    parts = chunks(paras)
    total_chars = sum(len(p) for p in parts)
    mood = a.mood or meta.get("voice_mood", "warm storyteller")
    if a.voice:
        vid, vname = a.voice, a.voice[:8]
    else:
        if mood not in VOICES:
            sys.exit(f"मिज़ाज '{mood}' नहीं पहचाना. चुनो: {', '.join(VOICES)}")
        vid, vname = VOICES[mood]

    print(f"script : {a.script}")
    print(f"आवाज़   : {vname} ({mood})")
    print(f"पाठ    : {len(paras)} पैराग्राफ़, {total_chars} अक्षर, {len(parts)} request")
    print(f"ख़र्च   : {total_chars} ElevenLabs characters")
    if a.dry_run:
        return 0

    os.makedirs(a.out, exist_ok=True)
    tmp = os.path.join(a.out, "_tts")
    os.makedirs(tmp, exist_ok=True)
    settings = {"stability": 0.35, "similarity_boost": 0.75, "style": 0.45,
                "use_speaker_boost": True}

    words, offset, wavs = [], 0.0, []
    for i, part in enumerate(parts):
        prev = parts[i - 1] if i else ""
        nxt = parts[i + 1] if i + 1 < len(parts) else ""
        try:
            d = tts(key, vid, part, prev, nxt, settings)
        except urllib.error.HTTPError as e:
            sys.exit(f"ElevenLabs ne mana kiya ({e.code}): {e.read().decode('utf-8','replace')[:300]}")
        mp3 = os.path.join(tmp, f"p{i}.mp3")
        wav = os.path.join(tmp, f"p{i}.wav")
        open(mp3, "wb").write(base64.b64decode(d["audio_base64"]))
        r = run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", "48000", "-ac", "1", wav])
        if r.returncode:
            sys.exit(f"ffmpeg: {r.stderr[:200]}")
        al = d.get("alignment") or d.get("normalized_alignment") or {}
        words += words_from_alignment(al, offset)
        dur = wav_seconds(wav)
        offset += dur
        wavs.append(wav)
        print(f"  हिस्सा {i + 1}/{len(parts)}: {len(part)} अक्षर -> {dur:.2f}s")

    out_wav = os.path.join(a.out, "vo.wav")
    if len(wavs) == 1:
        os.replace(wavs[0], out_wav)
    else:
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w", encoding="utf-8") as f:
            for w in wavs:
                f.write(f"file '{os.path.abspath(w)}'\n")
        r = run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                 "-i", lst, "-c", "copy", out_wav])
        if r.returncode:
            sys.exit(f"ffmpeg concat: {r.stderr[:200]}")
    before = loudnorm(out_wav)
    if before is not None:
        print(f"  आवाज़ का स्तर: {before:.1f} -> -14.0 LUFS (आम चलन; YouTube अपना कोई आँकड़ा नहीं बताता)")
    dur = wav_seconds(out_wav)

    with open(os.path.join(a.out, "words.json"), "w", encoding="utf-8") as f:
        json.dump({"audio": out_wav.replace("\\", "/"), "duration": round(dur, 3),
                   "language": meta.get("language", "en"), "source": "elevenlabs-timestamps",
                   "model": MODEL, "voice": vname, "words": words}, f,
                  ensure_ascii=False, indent=2)
    srt_text, srt_lines = srt(words, with_lines=True)
    open(os.path.join(a.out, "captions.srt"), "w", encoding="utf-8").write(srt_text)
    speed = caption_speed(srt_lines)
    fast = [x for x in speed if x["cps"] > CPS_MAX]
    short = [x for x in speed if x["dur"] < MIN_EVENT]
    worst = max(speed, key=lambda x: x["cps"]) if speed else None
    print(f"पढ़ने की रफ़्तार: {len(speed)} captions, सबसे तेज़ "
          f"{worst['cps'] if worst else 0} cps "
          f"(निशाना {CPS_GOOD:.0f}, हद {CPS_MAX:.0f})")
    if fast or short:
        if fast:
            print(f"  {len(fast)} बहुत तेज़ — पढ़ने का वक़्त नहीं मिलेगा:")
            for x in fast[:4]:
                print(f"    {x['cps']} cps  {x['dur']}s  \"{x['text'][:52]}\"")
        if short:
            print(f"  {len(short)} बहुत छोटी ({MIN_EVENT}s से कम)")
    else:
        print("  सब पढ़ने लायक़ हैं")

    tot = log_cost(a.cost, {
        "video": meta.get("case") or os.path.basename(a.script),
        "date": date.today().isoformat(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "elevenlabs": {"characters": total_chars, "requests": len(parts),
                       "model": MODEL, "voice": vname, "seconds": round(dur, 2)},
        "deepseek": {"usd": 0.0, "note": "अभी इस्तेमाल नहीं हुआ"},
    })

    print(f"\nआवाज़  : {out_wav}  ({dur:.2f}s, {len(words)} शब्द)")
    print(f"समय   : {a.out}/words.json")
    print(f"captions: {a.out}/captions.srt")
    print(f"ख़र्च   : {total_chars} अक्षर इस video में; अब तक कुल {tot} अक्षर ({a.cost})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
