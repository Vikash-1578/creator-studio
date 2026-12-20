"""तीन thumbnail बनाओ — एक नहीं, ताकि YouTube पर A/B हो सके.

README का कदम 11. YouTube तीन thumbnails तक test करने देता है, और कौन सा चलेगा
यह पहले से नहीं पता होता. इसलिए यह script तीनों एक ही बार में बनाती है, तीन अलग
दाँव पर:

    1. सवाल  — दर्शक से सीधा सवाल, बड़े serif में. जिज्ञासा वाला दाँव.
    2. चेहरा — असली आदमी की तस्वीर और उसका नाम. भरोसे वाला दाँव.
    3. मुहर  — एक शब्द, लाल मुहर में. झटके वाला दाँव.

तीनों Veriova की "खुली फ़ाइल" शक्ल में, 1280x720, और तीनों में **कोई credit नहीं**
(§15 — screen पर credits कभी नहीं).

    python scripts/thumbnail.py projects/veriova-petrov --plan plans/petrov/scene-plan.json
"""
import argparse, json, os, subprocess, sys, textwrap, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
# YouTube अब 3840x2160 माँगता है, 1280x720 नहीं — और 50 MB तक लेता है, 2 MB नहीं.
# (पुराने 1280x720 / 2MB वाले आँकड़े हर जगह दोहराए जाते हैं, पर अब ग़लत हैं.)
# नाप 1280x720 के हिसाब से लिखे हैं और S से बड़े कर दिए जाते हैं, ताकि पढ़ने में
# आसानी रहे और text असली 4K तीखेपन में बने — बाद में खींचकर बड़ा नहीं किया जाता.
BASE_W, BASE_H = 1280, 720
S = 3                      # 3840x2160
W, H = BASE_W * S, BASE_H * S
MAX_BYTES = 50 * 1024 * 1024

DESK, PAPER, INK = (11, 10, 8), (233, 226, 210), (21, 18, 12)
INK_LIGHT, DIM, STAMP, TAB = (243, 238, 226), (167, 158, 140), (192, 57, 43), (217, 164, 65)
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"


def font(name, size):
    for cand in (FONTS / name, Path(name)):
        if cand.is_file():
            return ImageFont.truetype(str(cand), size)
    return ImageFont.load_default(size)


SERIF  = lambda s: font("georgiab.ttf", s)
SERIF_R= lambda s: font("georgia.ttf", s)
MONO   = lambda s: font("courbd.ttf", s)


def grab(video, at, dest):
    """video के एक पल की तस्वीर."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video),
                    "-frames:v", "1", str(dest)], check=True)
    return dest


def backdrop(img, target=78, blur=0):
    """frame thumbnail की पीठ है, उसका विषय नहीं.

    बिना धुँधलाए video के अपने overlays — caption, "UNITED STATES" चिप, title —
    पीठ पर पढ़े जाते हैं और thumbnail ग़लती जैसी लगती है. इसलिए ख़ूब धुँधला.

    **पहले सीधे गुणा करता था (0.42 वग़ैरह) और यही ग़लती थी:** यह film अपने-आप
    गहरी है, तो गहरे frame को और गहरा करने पर thumbnail लगभग काली निकलती थी —
    phone पर feed में कुछ दिखता ही नहीं. अब `target` माँगी गई औसत चमक है
    (0-255). frame चाहे कितना भी गहरा या चमकीला हो, उसे उठाकर या दबाकर वहीं
    लाया जाता है, इसलिए हर thumbnail एक जैसी पढ़ने लायक़ बनती है.
    """
    im = Image.open(img).convert("RGB")
    r = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * r + 1), int(im.height * r + 1)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur * S))
    im = ImageEnhance.Color(im).enhance(0.45)

    # औसत चमक नापकर उतना ही उठाओ/दबाओ जितना चाहिए
    small = im.resize((160, 90), Image.LANCZOS).convert("L")
    mean = max(4.0, sum(small.getdata()) / (160 * 90))
    im = ImageEnhance.Brightness(im).enhance(
        min(3.2, max(0.25, target / mean)))
    # थोड़ा और contrast, ताकि आकार दिखे और सपाट धुँध न लगे
    im = ImageEnhance.Contrast(im).enhance(1.18)
    return im


def scrim(im, top, strength=215):
    """सिर्फ़ जहाँ लिखा है वहाँ गहरा करो, पूरी तस्वीर नहीं.

    पूरी पीठ दबाने पर text तो पढ़ा जाता है पर thumbnail मर जाती है. ऊपर का
    हिस्सा खुला रहता है और नीचे अक्षरों के पीछे ही अँधेरा उतरता है.
    """
    g = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(g)
    span = max(1, H - top)
    for i in range(span):
        d.line((0, top + i, W, top + i), fill=int(strength * (i / span) ** 0.7))
    g = g.filter(ImageFilter.GaussianBlur(10 * S))
    return Image.composite(Image.new("RGB", (W, H), (10, 9, 8)), im, g)


def halo(im, lines, spread=22):
    """अक्षरों के ठीक पीछे नरम अँधेरा, ताकि किसी भी पीठ पर पढ़े जाएँ.

    thumbnail phone पर अँगूठे के नाखून जितनी दिखती है. अगर पीठ का कोई चमकीला
    हिस्सा अक्षर के पीछे आ जाए तो शब्द गुम हो जाता है. पूरी पीठ दबाने की जगह
    सिर्फ़ अक्षरों की शक्ल धुँधलाकर उसी जगह गहरा किया जाता है.

    lines: (text, x, y, font) की सूची.
    """
    m = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(m)
    for text, x, y, f in lines:
        md.text((x, y), text, font=f, fill=235)
    m = m.filter(ImageFilter.GaussianBlur(spread * S))
    m = m.point(lambda v: min(255, int(v * 2.1)))
    return Image.composite(Image.new("RGB", (W, H), (6, 5, 5)), im, m)


def vignette(im, strength=190):
    """किनारे गहरे — नज़र बीच में टिके."""
    g = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(g)
    d.ellipse((-W * 0.35, -H * 0.5, W * 1.35, H * 1.5), fill=strength)
    g = g.filter(ImageFilter.GaussianBlur(160 * S))
    return Image.composite(im, Image.new("RGB", (W, H), DESK), g)


def fit(draw, text, maker, width, size, lines_max=4, floor=40):
    """इतना छोटा करो कि हर लाइन चौड़ाई में आ जाए.

    पहली बार "HE HAD FIVE MINUTES" का आख़िरी शब्द किनारे से कट गया था: wrap()
    लंबे शब्द को अकेली लाइन पर डाल देता है, चाहे वह चौड़ाई से बाहर जाए.
    इसलिए अब नाप लेकर font घटाया जाता है, जब तक सब भीतर न आ जाए.
    """
    while size > floor:
        f = maker(size)
        ls = wrap(draw, text, f, width)
        if len(ls) <= lines_max and all(draw.textlength(l, font=f) <= width for l in ls):
            return f, ls
        size -= 4
    f = maker(floor)
    return f, wrap(draw, text, f, width)[:lines_max]


def wrap(draw, text, fnt, width):
    out, line = [], ""
    for word in text.split():
        t = (line + " " + word).strip()
        if draw.textlength(t, font=fnt) <= width or not line:
            line = t
        else:
            out.append(line); line = word
    if line:
        out.append(line)
    return out


def brand(d):
    """ऊपर बाएँ सिर्फ़ VERIOVA — और कुछ नहीं (§15)."""
    f = MONO(26 * S)
    d.text((54 * S, 46 * S), "V E R I O V A", font=f, fill=INK_LIGHT)
    d.line((54 * S, 84 * S, 54 * S + d.textlength("V E R I O V A", font=f), 84 * S),
           fill=TAB, width=3 * S)


def stamp_box(d, xy, text, size=40 * 3, pad=(26 * 3, 14 * 3)):
    f = MONO(size)
    w = d.textlength(text, font=f)
    x, y = xy
    d.rounded_rectangle((x, y, x + w + pad[0] * 2, y + size + pad[1] * 2), 6,
                        outline=STAMP, width=5)
    d.text((x + pad[0], y + pad[1] - 2), text, font=f, fill=STAMP)
    return x + w + pad[0] * 2


def one_question(frame, question, kicker):
    im = vignette(backdrop(frame, 86, 15))
    im = scrim(im, H - 470 * S)
    d = ImageDraw.Draw(im, "RGBA")
    brand(d)
    f, lines = fit(d, question.upper(), SERIF, W - 150 * S, 84 * S, 3, 54 * S)
    step = f.size + 14 * S
    y0 = H - 104 * S - len(lines) * step
    placed = [(ln, 76 * S, y0 + i * step, f) for i, ln in enumerate(lines)]
    im = halo(im, placed)
    d = ImageDraw.Draw(im, "RGBA")
    brand(d)
    for ln, x, y, fnt in placed:
        d.text((x, y), ln, font=fnt, fill=INK_LIGHT)
    y = y0 + len(lines) * step
    d.text((78 * S, y + 10 * S), kicker.upper(), font=MONO(30 * S), fill=TAB)
    return im


def two_face(frame, photo, name, line):
    im = vignette(backdrop(frame, 52, 18))
    d = ImageDraw.Draw(im, "RGBA")
    p = Image.open(photo).convert("RGB")
    ph = 520 * S
    p = p.resize((max(1, int(p.width * ph / p.height)), ph), Image.LANCZOS)
    p = ImageEnhance.Color(p).enhance(0.22)
    p = ImageEnhance.Contrast(p).enhance(1.12)
    px, py = 70 * S, (H - ph) // 2
    d.rectangle((px - 14 * S, py - 14 * S, px + p.width + 14 * S, py + ph + 14 * S),
                fill=PAPER)
    im.paste(p, (px, py))
    brand(d)
    tx = px + p.width + 48 * S
    avail = W - tx - 54 * S
    f, lines = fit(d, line.upper(), SERIF, avail, 70 * S, 4, 40 * S)
    step = f.size + 12 * S
    y = (H - len(lines) * step) // 2 + 6 * S
    for ln in lines:
        d.text((tx, y), ln, font=f, fill=INK_LIGHT)
        y += step
    nf = MONO(26 * S)
    while d.textlength(name.upper(), font=nf) > avail and nf.size > 16 * S:
        nf = MONO(nf.size - 2 * S)
    d.text((tx, y + 18 * S), name.upper(), font=nf, fill=DIM)
    return im


def three_stamp(frame, word, under):
    im = vignette(backdrop(frame, 80, 13), 205)
    d = ImageDraw.Draw(im, "RGBA")
    brand(d)
    size = 190 * S
    f = SERIF(size)
    while d.textlength(word.upper(), font=f) > W - 180 * S and size > 90 * S:
        size -= 6 * S
        f = SERIF(size)
    w = d.textlength(word.upper(), font=f)
    x, y = (W - w) / 2, H / 2 - 150 * S
    im = halo(im, [(word.upper(), x, y, f)], spread=30)
    d = ImageDraw.Draw(im, "RGBA")
    brand(d)
    d.text((x, y), word.upper(), font=f, fill=INK_LIGHT)
    base = y + f.size * 1.08
    d.line((x, base, x + w, base), fill=STAMP, width=7 * S)
    f2 = MONO(34 * S)
    t = under.upper()
    d.text(((W - d.textlength(t, font=f2)) / 2, base + 34 * S), t, font=f2, fill=TAB)
    return im


def main():
    ap = argparse.ArgumentParser(description="तीन thumbnail — A/B के लिए")
    ap.add_argument("project")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--video", help="कौन सी mp4; न दो तो सबसे नई render")
    ap.add_argument("--at", default="1.6,40,150",
                    help="तीन पल (सेकंड) जिनसे पीठ बनेगी")
    ap.add_argument("--question", help="पहले thumbnail का सवाल")
    ap.add_argument("--word", help="तीसरे thumbnail का एक शब्द")
    a = ap.parse_args()

    proj = Path(a.project)
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    vid = Path(a.video) if a.video else max(
        (proj / "renders").glob("*.mp4"), key=os.path.getmtime, default=None)
    if not vid or not vid.is_file():
        sys.exit("कोई render नहीं मिली — पहले video बना लो, या --video दो")

    out = proj / "thumbnails"
    out.mkdir(exist_ok=True)
    tmp = ROOT / "cache" / "thumb"
    tmp.mkdir(parents=True, exist_ok=True)
    ats = [float(x) for x in a.at.split(",")]
    frames = [grab(vid, t, tmp / f"f{i}.png") for i, t in enumerate(ats)]

    # तस्वीर वाला beat — वही चेहरा जो video में है
    # असली तस्वीर सीधे उतारो. clip का frame लेने पर उसमें पहले से काग़ज़ का किनारा
    # और धुँधली पीठ होती है — उसके ऊपर फिर किनारा लगाओ तो डिब्बे में डिब्बा दिखता है.
    photo = None
    for i, b in enumerate(plan.get("beats", [])):
        if b.get("image"):
            photo = tmp / "face.jpg"
            try:
                req = urllib.request.Request(b["image"]["url"], headers={
                    "User-Agent": "Mozilla/5.0 (compatible; media-fetch/1.0)"})
                with urllib.request.urlopen(req, timeout=60) as r, open(photo, "wb") as f:
                    f.write(r.read())
            except Exception as e:
                print(f"  तस्वीर नहीं उतरी ({type(e).__name__}) — clip से ले रहा हूँ")
                photo = grab(proj / "assets" / f"shot{i}.mp4", 1.0, tmp / "face.png")
            break

    q = a.question or "WHAT WOULD YOU HAVE DONE?"
    word = a.word or "LYING"
    sub = plan.get("subtitle", "")
    name = plan.get("topic") or plan.get("title", "")

    made = []
    made.append(("1-sawal", one_question(frames[0], q, sub)))
    if photo:
        made.append(("2-chehra", two_face(frames[1], photo, name,
                                          "he had five minutes to decide")))
    made.append(("3-muhar", three_stamp(frames[-1], word, sub)))

    for nm, im in made:
        p = out / f"{nm}.jpg"
        im.save(p, "JPEG", quality=92, optimize=True)
        n_bytes = p.stat().st_size
        flag = "  ⚠ 50MB से बड़ी — YouTube नहीं लेगा!" if n_bytes > MAX_BYTES else ""
        print(f"  {p}  {im.width}x{im.height}  {n_bytes // 1024} KB{flag}")
    print(f"\n{len(made)} thumbnails — तीनों YouTube पर डालकर A/B करो")


if __name__ == "__main__":
    sys.exit(main())
