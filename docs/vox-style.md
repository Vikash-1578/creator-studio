# Vox जैसा दिखने का तरीक़ा — पूरा, जैसा सीखा

स्रोत: *How To Create VOX STYLE Animation 100% FREE* (16:48), MH370 पर बना
हुआ पूरा उदाहरण. नीचे जो लिखा है वह उसी video के परदे से उतारा गया है —
अंदाज़ा नहीं.

---

## 0. सबसे बड़ी बात, जो हमारे काम के ख़िलाफ़ जाती है

इस शैली की हर image के prompt में यह लिखा होता है:

> **NOT digital illustration, NOT cartoon, NOT 3D render, NOT glossy,
> no gradients, no clutter, no watermark, no logos, no text beyond the
> specified label.**

यानी **Vox शैली में 3D render मना है.** globe, कटी हुई गेंद, console —
तीनों इस शैली के उलट हैं. यह शैली **हाथ से कटे काग़ज़ के कोलाज** की है.

और दूसरी बात उतनी ही बड़ी: **कोई stock footage नहीं.** हर beat की तस्वीर
उसी beat के लिए बनाई जाती है. इसीलिए हर video अलग दिखती है, और इसीलिए
"clip शब्दों से मेल नहीं खाती" वाली समस्या पैदा ही नहीं होती.

---

## 1. क्रम

```
विषय चुनो  →  script (शब्दों के बजट पर)  →  हर beat का समय
   →  हर beat का एक image-prompt  →  सारी images बनाओ
   →  हर image को 6 सेकंड की animation में बदलो
   →  voiceover  →  जोड़ो + music
```

## 2. Script — शब्दों के बजट पर

परदे पर यही दिखा:

```
TARGET: 75 words / 30 seconds
FINAL : 78 words
```

**2.5 शब्द प्रति सेकंड.** फिर हर beat का समय निकलता है:

```
12   24.8s   But repeated seabed searches…
13   28.0s   …or flight recorders.
14   29.2s   The ocean still holds MH370.
```

एक beat ≈ 1–2 सेकंड, एक वाक्य या उसका टुकड़ा. हर beat की **एक** तस्वीर.

## 3. Image prompt का ढाँचा

हर prompt के दो हिस्से होते हैं. पहला हिस्सा हर beat पर बदलता है, दूसरा
**हर beat पर अक्षरशः वही रहता है** — यही वह चीज़ है जो पूरी फ़िल्म को एक
जैसी रंगत देती है.

### (क) नायक — जो बदलता है

एक ही चीज़, frame पर छाई हुई. साथ में ज़्यादा से ज़्यादा **एक या दो**
सहारे, और खुली जगह.

> *A single torn calendar page dominates the frame as the hero element,
> carrying the stamp-printed label **MAR 8 2014** in condensed black type
> inside a hot red rubber-stamp box, pinned at a slight angle to a bare
> aged newsprint surface, with one strip of masking tape and a faint
> circular ink stain as the only supporting elements, wide empty margins
> surrounding the date.*

> *A black and white halftone aerial photograph cutout of Kuala Lumpur
> International Airport dominates the frame… rough scissor-cut edges
> backed by one offset hot red stroke, a small torn paper strip carrying
> the label **KUALA LUMPUR** beneath the image, and one brass pin fixed
> into an aged Southeast Asia map, with broad negative space.*

ध्यान दो: *dominates the frame* · *the only supporting elements* ·
*wide empty margins* / *broad negative space*. तीनों हर prompt में हैं.

### (ख) शैली — जो कभी नहीं बदलती

> hand-cut documentary paper collage on aged newsprint and archival map
> surfaces, black and white halftone photograph cutouts with rough
> scissor-cut edges and offset accent strokes, torn paper edges, masking
> tape fragments, typewriter caption strips, rubber stamp marks, red
> string and brass pins where the story calls for connections,
> desaturated archival palette of tan, ink black, and halftone gray with
> ONE hot red signal accent and a restrained mustard yellow secondary,
> condensed bold headline lettering only where a label is specified,
> visible print grain and paper fiber, matte, flat even documentary
> lighting with soft cutout drop shadows. Every element must appear
> physically hand-cut and layered from real paper, with visible cutout
> edges, halftone print texture, and soft shadow separation between
> layers. The composition stays clean, minimal, and editorial with
> generous negative space. NOT digital illustration, NOT cartoon, NOT 3D
> render, NOT glossy, no gradients, no clutter, no watermark, no logos,
> no text beyond the specified label. Premium documentary collage
> aesthetic, 16:9, ultra-detailed, 8K.

**रंग तय हैं:** tan, ink black, halftone gray — और सिर्फ़ **एक** चटक लाल,
साथ में दबा हुआ mustard पीला. बस.

## 4. हरकत — "UNIVERSAL VIDEO PROMPT"

> Transform the provided image into a **6-second** premium editorial
> documentary paper-collage animation. **Preserve the final composition
> of the provided image exactly.** Do not redesign, reposition, resize,
> or replace any element. **The provided image is the FINISHED frame that
> the animation builds toward.**
>
> **Style:** hand-cut documentary paper collage in motion… Every element
> moves as a **rigid physical paper piece**. Visible cutout thickness,
> print grain, soft layered shadows. **Stop-motion cadence, stepped
> easing, 2–3 frame holds, the hand-made "cutting on twos" feel. Never
> smooth CGI motion.**
>
> **CAMERA, STRICT:** the camera stays **completely locked** for the
> entire clip. No zoom, no pan, no tilt, no rotation, no orbit, no dolly,
> no tracking, no handheld shake, no focus pulls, no reframing, no cuts,
> no transitions, no morphing, no object replacement, no time skips.
> **One continuous static shot.**
>
> **0 TO 4 SECONDS, BUILD-ON ASSEMBLY:** the frame opens on the **EMPTY
> background plate only** — the bare aged-newsprint or archival surface
> with its stains, grain, and any fixed scaffolding (a map base, timeline
> line, corkboard). **Every story element is initially absent.** Elements
> enter **one by one, back to front**, in fast but readable narrative
> order. Background scraps settle first. The hero cutout slides in with
> **paper drag and a small settle**. Supporting cutouts drop or pin on
> with a **2-frame stamp settle**. Tape…

यही पूरी शैली की जान है:

| नियम | मतलब |
| --- | --- |
| camera बिलकुल जड़ | कोई zoom/pan/tilt नहीं. हमारी "punch-in" आदत यहाँ मना है. |
| एक shot, कोई cut नहीं | beat के अंदर काटना मना. |
| ख़ाली पन्ने से शुरू | पहला frame सिर्फ़ काग़ज़. चीज़ें बाद में आती हैं. |
| पीछे से आगे | परतें उसी क्रम में, जिस क्रम में हाथ चिपकाता. |
| कड़ी easing, 2–3 frame रुकना | smooth नहीं. "cutting on twos" — हर दूसरे frame पर. |

## 5. हमारे pipeline के लिए इसका क्या मतलब है

| अभी | होना चाहिए |
| --- | --- |
| Pixabay/Commons से clip ढूँढना | हर beat की अपनी collage image बनाना |
| तीन.js globe / cutaway / console | काग़ज़ का कोलाज. 3D इस शैली में मना है. |
| GSAP की चिकनी easing, punch-in | `steps()` वाली कड़ी easing, जड़ camera |
| शैली template में बिखरी हुई | एक तय style block, हर prompt में वही |
| "कौन-सी clip मिल जाए" | "इस लाइन का नायक क्या है" |

जो चीज़ें बच जाती हैं: evidence-first का क्रम (असली तस्वीरें अब भी सबूत
हैं), caption का हिसाब, loudness, thumbnails, और HyperFrames का जड़
deterministic render — जिस पर stop-motion cadence `steps()` से बिलकुल
ठीक बैठेगी.
