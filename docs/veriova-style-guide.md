# Veriova style guide — "खुली फ़ाइल"

हर Veriova video एक ही चीज़ जैसी दिखे: **मेज़ पर खुली हुई एक केस-फ़ाइल।** दर्शक को लगे कि
कोई उसे सबूत दिखा रहा है — जल्दबाज़ी में नहीं, एक-एक करके।

यह guide सिर्फ़ पढ़ने के लिए नहीं है। इसका असली रूप [`styles/veriova.css`](../styles/veriova.css)
है, और हर composition वही file इस्तेमाल करता है। **रंग या नाप यहाँ लिखकर CSS में बदलना
भूल जाना = guide बेकार।** बदलाव CSS में करो, फिर यहाँ लिखो।

> इस guide का एक नियम बाक़ी सबसे ऊपर है: [README का दो पक्के नियम](../README.md) कहता है कि
> **हर channel का look अलग हो और हर video के visuals अलग हों।** यह guide Veriova का ढाँचा
> तय करता है — footage, beats और exhibits हर video में बदलने ही हैं।

---

## 1. विचार

| फ़ाइल की चीज़ | video में क्या बनी |
|---|---|
| मेज़ पर खुली फ़ाइल | पूरा frame — गहरा, गरम, किनारों पर अँधेरा |
| फ़ाइल की पट्टी (tab) | ऊपर बाएँ amber पट्टी + VERIOVA |
| काग़ज़ की पर्ची | lower third ("केस-लेबल") |
| लाल मुहर | ज़ोर देने वाला शब्द — `EXHIBIT`, `ASK NOT` |
| सबूत चिपकाया हुआ | exhibit panel (map, चार्ट, तस्वीर) |
| बंद फ़ाइल का किनारा | नीचे की पतली amber पट्टी (कितना बीत चुका) |

---

## 2. रंग

सिर्फ़ ये। तीसरा accent मत जोड़ो।

| token | रंग | कहाँ |
|---|---|---|
| `--desk` | `#0b0a08` | पूरा background |
| `--paper` | `#e9e2d2` | lower third, पर्चियाँ |
| `--ink` | `#15120c` | काग़ज़ पर लिखा |
| `--ink-light` | `#f3eee2` | अँधेरे पर मुख्य text |
| `--dim` | `#a79e8c` | दूसरे दर्जे का text (desk पर ~6.9:1) |
| `--stamp` | `#c0392b` | मुहर, लाल घेरा, लेबल की रीढ़ |
| `--tab` | `#d9a441` | फ़ाइल पट्टी, ज़ोर वाला शब्द, progress |

**लाल कभी छोटे text का रंग नहीं।** `--stamp` desk पर सिर्फ़ ~3.1:1 देता है। उसे रेखा,
घेरे और बड़ी मुहर के लिए रखो; काग़ज़ पर ही लाल text चलेगा।

---

## 3. Type

| काम | font | नाप |
|---|---|---|
| बोले गए शब्द (captions) | Georgia serif | 54px |
| lower third की पहली लाइन | Georgia serif | 44px |
| मुहर | Courier New, bold | 42px |
| लेबल, meta, HUD | Courier New | 28px |
| VERIOVA | Segoe UI, `.44em` letter-spacing | 30px |

**ऊपर सिर्फ़ VERIOVA।** दाईं ओर कोई tool-label नहीं।

**28px से छोटा कोई पढ़ने वाला text नहीं** (`--floor`)। यह फ़ोन पर पढ़े जाने की सीमा है, और
`hyperframes check` इसे पकड़ता भी है। जो text सिर्फ़ बनावट है (grain, vignette), उस पर
`data-layout-ignore` लगाओ — नाप मत घटाओ।

**पढ़ने का समय:** कोई लाइन कम से कम `0.5 + 0.3 × शब्द` सेकंड टिके। चार शब्द = 1.7 सेकंड।
इससे कम में लाइन मत हटाओ — बेहतर है कि लाइन छोटी कर दो।

---

## 4. बनावट (texture)

तीन परतें, तीनों `pointer-events:none` और `data-layout-ignore`:

1. `.v-desk` — गरम radial रोशनी, बीच में उजाला, किनारों पर अँधेरा
2. `.v-grain` — बारीक scanline + काग़ज़ का दाना (opacity .5)
3. `.v-vignette` — किनारों को दबाने वाला घेरा

Footage पर एक ही grade, पूरे film में एक जैसा:
`saturate(.52) contrast(1.08) brightness(.84) sepia(.10)`.
**Grade को animate मत करो** — seek-आधारित render में वह महँगा और अस्थिर है।

---

## 5. Footage

- **B-roll पूरी screen पर चलती है**, छोटे डिब्बे में नहीं। डिब्बा तब, जब वह *सबूत* हो
  (exhibit panel), पृष्ठभूमि नहीं।
- **हर beat की clip उस पल बोले गए शब्द से मेल खाए।** "Americans" पर लोग दिखें, पृथ्वी नहीं।
  यह सुझाव नहीं, नियम है — यही [hard rule](../README.md) है।
- Clip beat जितनी लंबी बने (छोटी हो तो loop, बड़ी हो तो कटे), ताकि कहीं काला न पड़े।
- **बहुत काली clip अपने-आप रद्द** — औसत चमक 38 (0–255) से कम हो तो अगली clip ली जाए।
- हर clip का स्रोत `credits.json` में।

---

## 5b. कट की रफ़्तार

एक ही clip 8 सेकंड से ज़्यादा screen पर न रहे. औसत **3-5 सेकंड**.

पहली Petrov video में औसत 9.7 सेकंड था और दो clips 21 सेकंड तक चलीं — आधी video
सिर्फ़ दो तस्वीरों पर टिकी थी. देखने वाले को तुरंत लगता है कि visual बात के साथ
नहीं चल रहा, भले ही clip अपने आप में अच्छी हो.

| | ठीक | ग़लत |
|---|---|---|
| औसत clip | 3-5 सेकंड | 8+ सेकंड |
| सबसे लंबी clip | 8 सेकंड तक | 10 से ऊपर कभी नहीं |
| 2:30 की video में beats | 35-50 | 16 |

हर beat का `at` उसी वाक्यांश पर हो जहाँ वह बात कही जा रही है — शुरू में नहीं, बीच
में नहीं. "Five minutes" बोलते ही घड़ी आए, और बाद में दोबारा न आए.

## 5c. असली आदमी का नाम आए तो उसकी असली तस्वीर

script में जब किसी असली इंसान का नाम लिया जाता है — "Lieutenant Colonel Stanislav
Petrov" — तो वहाँ stock footage नहीं चलती. दर्शक उसी का चेहरा चाहता है, और न
मिलने पर कहानी का भरोसा टूटता है.

तस्वीर सिर्फ़ खुली licence वाली: Wikimedia Commons (CC0, Public domain, CC BY,
CC BY-SA). Credit `credits.json` और YouTube description में — **screen पर कभी नहीं**.

छोटी तस्वीर को खींचकर पूरी screen पर मत डालो. पीछे उसी की धुँधली परत, बीच में
असली तस्वीर — जैसे फ़ाइल में फ़ोटो चिपकी हो. `scripts/build_dossier_video.py` का
`still()` यही करता है; beat में बस `"image"` लिख दो.

## 5d. आवाज़ एक ही सुर में न लगे

`eleven_v4` इस्तेमाल करो, `eleven_multilingual_v2` नहीं — नापकर देखा: सुर का
उतार-चढ़ाव 4.25 से 5.57 हो गया, ठहराव 58 से 76.

पर असली फ़र्क़ model से नहीं, **लिखाई** से आता है. एक जैसे लंबाई वाले वाक्य एक जैसी
लय बनाते हैं, चाहे आवाज़ कोई भी हो. एक शब्द का वाक्य पच्चीस शब्द वाले के बग़ल में
रखो.

script में लय के निशान लगाओ — `[pause]`, `[slow]`, `[tense]`, `[whispers]`,
`[sad]`. ये बोले नहीं जाते; `voiceover.py` इन्हें captions से हटा देती है.

## 6. Lower third ("केस-लेबल")

एक नियम सब कुछ तय करता है:

> **कोई पट्टा कभी text के ऊपर से नहीं गुज़रता।**

इसलिए animation ऐसी है:
1. डिब्बा **चौड़ाई से खुलता है** (0 → 860px, `expo.out`, 0.42s) — अंदर का text पूरी चौड़ाई
   पर पहले से तय है, इसलिए कहीं दबता या खिंचता नहीं
2. 0.14s बाद अंदर का text ऊपर उठकर आता है (0.3s)
3. जाते समय उल्टा — पहले text, फिर डिब्बा

नतीजा: हर frame पर लेबल या तो **पूरा पढ़ने लायक** है, या है ही नहीं। आधा कटा कभी नहीं।

बाईं ओर 8px लाल रीढ़ (`--stamp`) — यही उसे "फ़ाइल की पर्ची" बनाती है।

---

### 5a. B-roll में क्या नहीं चलेगा

"खुली फ़ाइल" का भ्रम कुछ चीज़ें एक पल में तोड़ देती हैं. query लिखते समय इन्हें टालो,
और frame देखकर मिले तो clip बदलो:

| क्या | क्यों |
|---|---|
| camera में घूरता आधुनिक चेहरा | stock portrait जैसा लगता है, documentary नहीं — दर्शक को लगता है कोई presenter है |
| graffiti, urbex, आज की सड़क | कहानी जिस दशक की है, frame उस दशक का दिखे |
| पढ़े जा सकने वाले आधुनिक brand, logo, अख़बार के नाम | तारीख़ पकड़ में आ जाती है और झूठ लगने लगता है |
| smartphone, laptop, आज के कपड़े | वही वजह |
| एक ही footage दो beats पर | film सस्ती लगती है; builder अब ख़ुद रोकता है |

इनकी जगह: हाथ, औज़ार, काग़ज़, धुआँ, मौसम, जगहें, बनावट, और चेहरा हो तो वह जो
camera की ओर न देखे.

## 6a. Screen पर क्या नहीं आएगा

फ़िल्म में सिर्फ़ फ़िल्म दिखे। ये चीज़ें **कभी frame में नहीं**:

- कौन-से tool इस्तेमाल हुए (`WHISPERX · D3 · NATURAL EARTH` जैसा कुछ भी)
- `FILM TIME` या कोई timer/timecode
- footage का credit (`B-roll: … / Pixabay`)
- कोई भी debug या preview वाली चीज़ — frame number, grid, safe-area

ऊपर बाएँ **सिर्फ़ VERIOVA** रहेगा, और कुछ नहीं।

**Credits कहाँ जाएँगे:** हर video की `credits.json` में, और वहीं से YouTube की
description में। दर्शक को screen पर दिखाने की ज़रूरत नहीं — Pixabay और Pexels दोनों की
शर्त यही है कि credit देना अच्छा है, screen पर चिपकाना ज़रूरी नहीं।

## 7. Transitions

| कहाँ | कैसी | कितनी देर |
|---|---|---|
| beat से beat | cross-dissolve, दोनों clips 0.5s साथ | 0.5s `power2.inOut` |
| title आना | mask के पीछे से ऊपर उठना | 0.8s `expo.out` |
| रेखा/पट्टी | बाएँ से खुलना (`scaleX`) | 0.6s `expo.out` |
| लेबल, exhibit | चौड़ाई/ऊँचाई से खुलना | 0.42s `expo.out` |
| मुहर | ज़रा बड़ी से अपनी नाप पर, हल्का झटका | 0.3s `back.out(2)` |

**कभी नहीं:** घुमाव वाले 3D flip, bounce, या 0.8s से लंबी transition। फ़ाइल शांत है।

सब कुछ GSAP timeline पर, `fromTo` से। CSS `transition`/`animation` बिलकुल नहीं — render
हर frame पर seek करता है, और CSS animation seek को नहीं मानती।

---

## 8. आवाज़ का tone

लिखते और बुलवाते समय:

- **ठहरी हुई, भरोसे वाली।** जैसे कोई सबूत रखकर कह रहा हो "ये देखिए"।
- **छोटे वाक्य।** एक वाक्य में एक बात।
- **बढ़ा-चढ़ाकर नहीं।** "चौंकाने वाला", "अविश्वसनीय", "आप यक़ीन नहीं करेंगे" — नहीं।
- **स्रोत बोलकर बताओ**, छिपाओ मत: "यह बात उसी की अपनी चिट्ठी में लिखी है।"
- **सवाल से खोलो, जवाब से बंद करो।** बीच में सवाल लटकाए रखो।
- **जो पक्का न हो, वैसा ही कहो** — "माना जाता है", "दस्तावेज़ यही कहता है"। झूठा
  आत्मविश्वास नहीं।
- **रफ़्तार:** लगभग 140 शब्द प्रति मिनट। ज़ोर वाले शब्द के बाद ठहराव।

Captions वही शब्द दिखाएँ जो बोले गए — उसी पल। ज़ोर वाला शब्द `--tab` रंग में।

---

## 9. आवाज़ का स्तर

- पूरी mix **−14 LUFS** (YouTube का स्तर)
- narration के नीचे music **−18 से −22 dB** दबी हुई (ducking)
- clip की अपनी आवाज़ तभी, जब वही बात हो; वरना `muted`

---

## 10. 3D shots (Three.js)

नक़्शे और 3D **Three.js** से बनते हैं, HyperFrames के अंदर ही। जाँचा हुआ: headless Chrome में
WebGL 2.0 हार्डवेयर GPU पर चलता है (ANGLE/D3D11)।

### 10.1 तीन पक्के नियम

1. **render सिर्फ़ timeline के `onUpdate` में।** कोई `requestAnimationFrame` loop नहीं।
   HyperFrames हर frame पर timeline को *seek* करता है; rAF वाला scene seek को नहीं मानेगा
   और render में जम जाएगा या काँपेगा।
2. **कोई यादृच्छिकता नहीं।** तारे और particles `Math.random()` से नहीं — तय बीज वाला
   (seeded) छोटा PRNG इस्तेमाल करो, वरना हर render अलग निकलेगा।
3. **Texture पहले से लोड।** तस्वीरें project के `assets/` में हों (build के समय उतरी हुई),
   runtime पर network से नहीं। Timeline तभी रजिस्टर हो जब सब texture लोड हो चुकें —
   वरना पहले कुछ frames खाली जाएँगे।

Three.js आजकल UMD build नहीं देता, इसलिए import map से ES module के रूप में आता है।

### 10.2 Veriova के 3D styles

| style | कब | कैसे |
|---|---|---|
| **बिंदुओं वाला globe** | "दुनिया भर में", डेटा फैला हुआ | देशों के भीतर के बिंदु `Points` + `BufferGeometry`; amber रंग |
| **चमकते particles** | beats के बीच साँस, "समय बीता" | `Points` + additive blending, धीमा बहाव; बहुत हल्का रखो |
| **असली धरती (NASA)** | जगह असली लगे; किसी देश पर उतरना | दिन का नक़्शा + **रात की रोशनी** (emissive) + **बादल** की अलग परत + किनारे की चमक (fresnel) |
| **camera fly-through** | किसी देश/शहर पर पहुँचना | camera के lon/lat/दूरी को GSAP से चलाओ, हर frame `lookAt(0,0,0)` |
| **उभरा हुआ नक़्शा** | देशों की तुलना, आँकड़े | देश की आकृति `ExtrudeGeometry`, ऊँचाई = आँकड़ा |
| **सबूत की दीवार** | कई दस्तावेज़ एक साथ | हवा में तैरते plane, हर एक पर काग़ज़ की texture; camera एक से दूसरे पर |
| **कमरा / desk** | खुलने और बंद होने वाला shot | HDRI रोशनी (Poly Haven CC0), उथली depth-of-field; मेज़ पर वही फ़ाइल |
| **great-circle arcs** | जोड़, रास्ते, फैलाव | `QuadraticBezierCurve3` सतह से ऊपर; `setDrawRange` से खिंचती हुई |

ये सब documentary के काम के हैं। **Car, city और game वाले demos नहीं** — वे सिर्फ़ यह
दिखाने के उदाहरण थे कि Three.js क्या कर सकता है।

### 10.3 रंग और रोशनी

3D भी उसी palette में रहे: ज़मीन `--desk`, land `#33302a`, ज़ोर `--tab`, सबूत `--stamp`।
एक मुख्य directional light + हल्की ambient। Bloom हो तो **बहुत कम** — फ़ाइल चमकती नहीं,
पढ़ी जाती है।

### 10.4 Assets का licence

**सिर्फ़ free/CC0:**

| कहाँ से | क्या | licence |
|---|---|---|
| [NASA Visible Earth](https://visibleearth.nasa.gov/) | Blue Marble, बादल | ज़्यादातर public domain |
| [NASA Earth at Night](https://earthobservatory.nasa.gov/features/NightLights) | रात की रोशनी | ज़्यादातर public domain |
| [Poly Haven](https://polyhaven.com/) | HDRI, textures, models | CC0 |
| [ambientCG](https://ambientcg.com/) | materials | CC0 |
| [Kenney](https://kenney.nl/assets) | models | CC0 |

NASA की सामग्री आम तौर पर copyright में नहीं है, पर **हर बार उसी page पर जाँचो** — NASA के
logo और किसी और का भेजा हुआ content अपवाद हैं। Sketchfab से कुछ लेना हो तो licence filter
**CC0** पर लगाओ।

हर asset का स्रोत `credits.json` में लिखा जाए — चाहे licence credit माँगे या न माँगे।
**Screen पर फिर भी कोई credit नहीं** (देखें 6a)।

## 11. नई composition शुरू करते समय

1. `styles/veriova.css` को `<style>` में डालो (build script यह ख़ुद करता है)
2. ढाँचा: `.v-desk` → `.v-shot` (footage) → `.v-scrim-*` → सामग्री → `.v-grain` + `.v-vignette`
3. हर timed चीज़ को `data-start` दो; texture परतों को `data-layout-ignore`
4. `npx hyperframes check` — सब 0 होना चाहिए
5. `npx hyperframes snapshot` — **frames देखो**, तभी मानो कि बन गई
