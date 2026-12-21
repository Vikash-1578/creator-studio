# Creator Studio

नया video studio, बिल्कुल शुरू से। इसे इस तरह बनाया जा रहा है कि कोई भी AI agent इसे पढ़कर चला सके।

A new video studio, built from scratch so that any AI agent can read this repo and run it.

- Shorts और long videos, दोनों बनेंगे।
- Hindi और English, दोनों भाषाओं में।
- आगे चलकर 10 से 20 channels इसी से चलेंगे। पहला channel Veriova है।
- सारा code इसी GitHub repo में रहेगा। भारी काम (GPU वाले tools) laptop पर चलेगा: Windows 11, ASUS ROG, NVIDIA GPU।

## सबसे ज़रूरी नियम (hard rule)

Voice जो बोले, screen पर वही दिखे, और ठीक उसी पल दिखे।

What the voice says is what shows on screen, at the exact moment it is said.

## Tools

| Tool | काम | कहाँ चलता है |
|---|---|---|
| WhisperX | हर शब्द का time निकालता है (word-level timestamps), ताकि captions और callouts आवाज़ के साथ मिलें | laptop (GPU) |
| librosa | music की beat ढूँढता है, ताकि cut beat पर लगे | laptop |
| HyperFrames | HTML से MP4 video बनाता है, agents के लिए ही बना है | laptop (Node + Chrome) |
| Three.js | **नक़्शे और 3D shots** — 3D globe, camera fly-through, particles, कमरे जैसे scenes। HyperFrames के अंदर, browser में render | laptop (GPU, WebGL 2) |
| D3 | 2D नक़्शे, चार्ट, और 3D globe की texture बनाना | laptop |
| ElevenLabs | अभी की voice, क्योंकि इसमें credits हैं | online API |
| OmniVoice (बाद में) | free local TTS, ElevenLabs की जगह लेने के लिए: github.com/k2-fsa/OmniVoice | laptop (NVIDIA GPU) |
| Hermes Agent + OpenRouter | **Manager agent** — मैं इसी से आम बातचीत की तरह बात करूँगा; यह पीछे बाकी tools और sub-agents को सोच-समझकर prompt देकर चलाएगा। एक ही key से कई models, और frames देखने वाला model भी इसी से। Budget करीब $10 | laptop + OpenRouter API |

## Visuals: 5 free sources

1. Pixabay: असली photos और video clips, free API के साथ। files download करके रखनी होती हैं, और credit `credits.json` में दर्ज होता है (screen पर कभी नहीं)। **Pexels अपनी API key नहीं देता, इसलिए B-roll का एकमात्र स्रोत Pixabay है।**
2. Library of Congress और Openverse: documentary वाला पुराना feel, जैसे पुराने maps, पुरानी photos और अखबार। हर image का licence एक बार देखना है।
3. D3 और Natural Earth: globe, देश को highlight करना और रास्ते की लाइनें, सब code से बनेगा। Satellite जैसा look चाहिए तो MapLibre।
4. HTML news cards: headline, source का नाम और तारीख HTML card में, highlight animation के साथ, HyperFrames में ही। असली news site का screenshot नहीं लेंगे, क्योंकि उसमें copyright और logo की दिक्कत आ सकती है। Paper collage वाला background ambientCG की free texture से।
5. Lucide icons और LottieFiles: icons और छोटे animations। HyperFrames, Lottie animations सीधे चला देता है।

## Documentary के 7 नियम

ये नियम उन documentary reels से निकाले गए हैं जो Vikash को पसंद आए।

1. Hook: शुरुआत में कोई चौंकाने वाला सवाल या बात, साथ में एक symbolic title card (जैसे "THE OLD WEAPON")।
2. Structure: पहले कहानी लिखी जाती है, फिर storyboard। हर beat का नंबर और नाम होता है। पहले पुराना उदाहरण (जैसे Japan, 1986), फिर आज की बात (जैसे India, 2026)।
3. Visuals: पुराने maps, news cards जिनमें headline highlight हो, globe पर देश और रास्ते की लाइनें, paper collage background, date card और stamp।
4. Callouts: लाल गोला, लाल लाइन और zoom ठीक उसी पल आते हैं जब narration वो बात बोलता है।
5. Voice और layout: शांत, cinematic narration। Shorts में ऊपर B-roll और नीचे चेहरा भी चल सकता है।
6. Captions: बीच में शब्द-दर-शब्द captions, ज़रूरी शब्द पीले रंग में।
7. Music: Netflix documentary जैसा background music।

## 5 कदम का plan

| # | कदम | हालत |
|---|---|---|
| 1 | फैसले: tools, voice और visuals तय करना | हो गया (20 Dec 2026) |
| 2 | Laptop setup: Python, Node, ffmpeg ([docs/laptop-setup.md](docs/laptop-setup.md)) | हो गया (20 Dec 2026) |
| 3 | Tools एक-एक करके जोड़ना: WhisperX, librosa, HyperFrames, ElevenLabs | हो गया (20 Dec 2026) |
| 4 | **Manager agent** लगाना (Hermes + OpenRouter): मैं उससे normal बातचीत में काम कहूँगा, वो हर tool और sub-agent को अच्छे, सोचे-समझे prompt देकर चलाएगा — [ख़ाका तैयार](docs/manager-agent.md) (budget करीब $10) | ख़ाका बन गया, बनाना बाकी |
| 5 | एक छोटा test video बनाना | पहला demo बन गया (20 Dec 2026) |
| 6 | Research (`sources.json`), script के नियम, ElevenLabs आवाज़ + captions, Pixabay-only B-roll, Three.js globe | हो गया (20 Dec 2026) |
| 7 | पहली पूरी Veriova video: *The night the computer lied* (Stanislav Petrov, 1983) | हो गया (20 Dec 2026) |
| 8 | ऊपर का पूरा तरीक़ा लागू करना — [हर video का तरीक़ा](#हर-video-का-तरीक़ा-manager-agent-इसी-क्रम-से-चलेगा) | बाकी |

## Manager agent कैसा होगा

कदम 4 का असली मक़सद यह है:

**एक manager agent होगा, जिससे मैं आम बातचीत की तरह बात करूँगा।** कोई command सीखने की
ज़रूरत नहीं — "कल वाली video में captions थोड़े बड़े कर दो" जैसा कहना काफ़ी हो।

वो manager पीछे खुद तय करेगा कि कौन-सा tool या sub-agent चलाना है (WhisperX, librosa,
HyperFrames, ElevenLabs, Pixabay), और **हर एक को सोचा-समझा, पूरा prompt देगा** —
आधा-अधूरा निर्देश नहीं। उसके ज़िम्मे ये बातें हैं:

- **मेरी बात को पूरे काम में खोलना।** एक लाइन की माँग से पूरा brief बनाना: किस भाग में
  बदलाव, कौन-सा शब्द कब, कौन-सा visual source, कौन-सा हिस्सा हाथ नहीं लगाना।
- **हर sub-agent को उसका context देना।** उसे यह भी बताना कि नतीजा कैसा *लगना* चाहिए,
  सिर्फ़ यह नहीं कि क्या करना है।
- **नतीजा ख़ुद जाँचना** — `hyperframes check` चलाना, frames देखना — और ठीक न लगे तो
  बेहतर prompt के साथ दोबारा करवाना, मुझसे पूछे बिना।
- **मुझसे इंसान की तरह बात करना:** क्या हुआ, क्या बाकी है, कहाँ फँसा।

**सबसे ज़रूरी शर्त: नतीजा robotic या अजीब न लगे।** न आवाज़, न शब्द, न cuts, न captions।
यही इस agent की सफलता की कसौटी है — "काम हो गया" काफ़ी नहीं, "देखने-सुनने में अच्छा लगा"
चाहिए। इसीलिए prompt की गुणवत्ता इस कदम का मुख्य काम है, कोई बाद में जोड़ी जाने वाली चीज़ नहीं।

## हर video का तरीक़ा (manager agent इसी क्रम से चलेगा)

हर video इन्हीं कदमों से बनेगी। हर कदम की अपनी file होगी, ताकि काम किसी एक demo पर न
टिके और हर बार दोहराया जा सके।

### 1. पहले channel देखो, फिर काम शुरू  ✅ बना
```
python scripts/publish.py --login          # सिर्फ़ पहली बार
python scripts/channel_check.py --json plans/<name>/channel.json
```
अपनी ही पिछली फ़िल्मों से तीन बातें निकलती हैं: कौन से विषय चले, कितनी लंबी
फ़िल्में चलीं, और **किस दिन-किस घंटे चढ़ाई गई फ़िल्मों ने औसत से ज़्यादा पाया**।
तीसरी ही "सही समय" है — वही `publish.py --publish-at` में जाता है।

Analytics API की अलग अनुमति नहीं ली: `publishedAt` और `viewCount` सार्वजनिक हैं
और उन्हीं से हिसाब बन जाता है। 10 से कम videos हों तो script साफ़ कह देती है कि
अभी समय पर कुछ कहना जल्दबाज़ी है — अंदाज़ा नहीं लगाती।

### 2. Research
`python scripts/research.py "<topic>" --claims claims.txt -o sources.json` और fact-check
हर दावे का source `sources.json` में लिखा जाए — दावा, link, तारीख़, और कहाँ से लिया।
**हर दावा कम से कम दो अलग sources से जाँचा जाए** (Wikipedia / Wikidata पहली पसंद)।
जो दावा दो जगह से पक्का न हो, वो video में नहीं जाएगा।

### 2b. सबूत पहले, script बाद में  ← **यही क्रम है, उल्टा नहीं**

```powershell
python scripts/evidence.py plans/<name>/needs.json --per 3
python scripts/evidence.py plans/<name>/needs.json --shelf   # बनी हुई ताक़ देखो
```

`needs.json` में लिखो कि किन-किन चीज़ों की तस्वीर चाहिए (हर एक का `id`, `kind`
clip/photo, और English खोज-शब्द)। script यह पढ़कर Pixabay और Wikimedia Commons
पर ढूँढता है, हर उम्मीदवार का एक frame vision model को दिखाता है और पूछता है कि
**यह सचमुच दिखाता क्या है** — किसी वाक्य से मेल खाता है या नहीं, यह नहीं पूछता,
क्योंकि अभी वाक्य लिखा ही नहीं गया। नतीजा `evidence.json` में एक "ताक़" है।

**Script इसी ताक़ को देखकर लिखी जाती है। जो ताक़ पर नहीं है, उसका वाक्य मत लिखो।**

फिर scene-plan के beat में `query` की जगह `evidence: "<id>"` जाता है — चुनाव
पहले ही हो चुका, build के वक़्त कोई खोज नहीं।

<details><summary>यह क्रम क्यों बदला</summary>

पहले हम script लिखते थे, फिर footage ढूँढते थे, फिर `check_frames.py` से
ग़लतियाँ पकड़ते थे। जाल काम करता है, पर तब तक script लिखी जा चुकी होती है और
बदलने की गुंजाइश नहीं बचती — इसीलिए "Petrov does not report it" एक दुकान की
तस्वीर पर बैठ गया और "the satellite system was new" hoodie पहने coder पर।

Vox इसे उल्टा करता है: पहले यह देखो कि किस चीज़ का सबूत मौजूद है, फिर उसी पर
वाक्य लिखो। उनकी producer का नियम — narrator जो कहे, वह दिखना चाहिए।

`check_frames.py` हटा नहीं है। वह अब भी आख़िरी जाल है। पर जाल पर चलना नहीं है।
</details>

### 3. Script
हर video की अपनी `script.md`, और उसके नियम एक ही जगह:
**[docs/script-rules.md](docs/script-rules.md)** — cold-open hook (पहले 3 सेकंड में झटका,
10 सेकंड में दाँव, कोई भूमिका नहीं), हर डेढ़-दो मिनट पर नया मोड़, एक असली किरदार के साथ
चलती कहानी, सबसे बड़ा राज़ आख़िर में + अटकने वाली लाइन, और subscribe/like/comment कहानी
तोड़े बिना। **Script ताक़ (§2b) देखकर लिखो** — जो तस्वीर मौजूद नहीं, उसका वाक्य नहीं।

### 3b. आवाज़ और captions
`python scripts/voiceover.py <script.md> -o <folder>`

ElevenLabs की `with-timestamps` एक ही बार में आवाज़ और **हर शब्द का सटीक समय** देती है,
इसलिए captions लिखी हुई script से बनती हैं — आवाज़ को दोबारा सुनकर अंदाज़ा नहीं लगाना
पड़ता। साथ में `captions.srt` बनती है और `cost.json` में उस video का ख़र्च दर्ज होता है।
आवाज़ का मिज़ाज script के frontmatter में (`voice_mood`), style guide से मेल खाता हुआ।
आवाज़ अपने आप **−14 LUFS** पर लाई जाती है (EBU R128, दो चक्कर)। ElevenLabs की फ़ाइल करीब
−24 LUFS पर आती है और बिना इसके दर्शक को हर बार volume बढ़ाना पड़ता। **−14 का आँकड़ा आम चलन
है, YouTube का कोई मानक नहीं** — YouTube अपना कोई LUFS लक्ष्य बताता ही नहीं; वह इससे तेज़
audio दबा देता है पर धीमी को बढ़ाता नहीं, इसलिए इसके आसपास रहना सुरक्षित है। प्रसारण का असली
मानक EBU R128 है: −23 LUFS, true peak −1 dBTP — पर वह TV के लिए है।

### 3b-2. आवाज़ एक ही सुर में न लगे
Model **`eleven_v4`** (सबसे भावपूर्ण). script में लय के निशान लगाओ — `[pause]`,
`[slow]`, `[tense]`, `[whispers]`, `[sad]`। ये बोले नहीं जाते; `voiceover.py`
इन्हें alignment से छाँटकर captions साफ़ रखती है।

पर model से ज़्यादा फ़र्क़ **लिखाई** से पड़ता है: एक जैसी लंबाई वाले वाक्य एक जैसी लय
बनाते हैं। एक शब्द का वाक्य पच्चीस शब्द वाले के बग़ल में रखो। नाप: सुर का
उतार-चढ़ाव 4.25 → 5.57, ठहराव 58 → 76।

### 3c. हर frame शब्दों से मिलता है या नहीं
`python scripts/check_frames.py <project> --plan <scene-plan.json>`

Pixabay के tags झूठ बोलते हैं — "kitchen, table" वाली clip में भालू का mug निकला था।
वैसी ग़लती सिर्फ़ frame देखकर पकड़ी जाती है। यह script हर beat के बीच का frame लेकर
एक देखने वाले model को उन्हीं शब्दों के साथ भेजती है जो उस पल बोले जाते हैं, और तीन
सवाल पूछती है: footage बात से मेल खाता है? कोई camera में घूर रहा है? कोई आधुनिक
brand/logo दिख रहा है? जवाब `frame-check.json` में, ख़र्च `cost.json` में।

OpenRouter से चलती है (`OPENROUTER_API_KEY`)। 16 frames पर करीब **$0.0005** —
आधे पैसे से भी कम। Laptop पर कोई बोझ नहीं।

### 4. Scene plan (`scene-plan.json`)
एक clip **8 सेकंड से ज़्यादा** screen पर न रहे, औसत **3-5 सेकंड**। 2:30 की video में
35-50 beats। हर beat का `at` ठीक उसी वाक्यांश पर जहाँ वह बात कही जा रही है।

असली इंसान का नाम आए तो beat में `"image"` दो — खुली licence वाली तस्वीर
(Wikimedia Commons)। Stock footage वहाँ नहीं चलती। Credit `credits.json` में,
screen पर कभी नहीं।
हर video के लिए एक JSON: **कौन-सा शब्द, उस पल कौन-सा visual, और कितनी देर।** यही file
build script को चलाती है, इसलिए pipeline किसी एक demo (JFK) पर निर्भर नहीं रहती।
**Manager agent यही file भरता है** — बाकी सब इसी से निकलता है।

### 5. Voice और captions
ElevenLabs से voice, **with-timestamps** विकल्प के साथ, ताकि captions लिखी हुई script से
बनें (सुनकर दोबारा पहचानने की ज़रूरत नहीं)। साथ में `.srt` file भी बने — YouTube पर
चढ़ाने और खोज में आने के लिए।

### 6. Hindi videos  ✅ बना
हर builder में `--lang hi`:
```
python scripts/voiceover.py plans/x/script.md -o plans/x --mood "hi warm"
python scripts/build_short.py plans/x/scene-plan.json -o projects/x --lang hi
```
- आवाज़ें: `hi warm` (Arjun), `hi steady` (Raghav), `hi suspense` (Viraj)
- Font: **Noto Sans Devanagari** `assets/fonts/` में, हर project में अपने-आप जाता है
  (Windows का Nirmala UI headless Chrome में नहीं होता)
- captions **14.5 अक्षर/सेकंड**, हद 17 — Netflix का Hindi Timed Text Style Guide।
  अंग्रेज़ी के 17/20 से कम, क्योंकि देवनागरी में मात्राएँ ऊपर-नीचे लगती हैं
- WhisperX पर **large-v3**, क्योंकि छोटे model हिंदी पर कमज़ोर हैं

### 7. Music और SFX  ✅ बना
```
python scripts/soundtrack.py plans/<name> --voice plans/<name>/vo.wav -o plans/<name>/mix.wav
```
`plans/<name>/sound.json` पढ़कर पूरा sound एक बार में बनता है — bed के टुकड़े
जुड़ते हैं, मौक़े की आवाज़ें अपनी जगह बैठती हैं, और सब आवाज़ के नीचे मिल जाता है।

**आवाज़ें ख़रीदी नहीं, बनाई जाती हैं** (`veriova/sound.py`)। वजह वही है जो 3D की
है: stock का "whoosh" हर channel में एक जैसा बजता है, जबकि Oko के console का
अलार्म असल में एक सुर था — 800 Hz, चार बार प्रति सेकंड। आठ जनरेटर हैं: `bed`,
`pulse`, `riser`, `oko-alarm`, `mains-hum` (सोवियत बिजली 50 Hz), `relay-click`,
`paper`, `sub-hit`। सब ffmpeg के lavfi पर — न कोई install, न licence।

(Pixabay की audio API हमारी key को 403 कहती है; vidIQ का संगीत 25 credits
माँगता है जबकि खाते में 15 हैं। इसलिए यह रास्ता।)

नीचे का हिस्सा, जो `soundtrack.py` ख़ुद बुलाता है:
`python scripts/mix_audio.py <vo.wav> --music bed.wav -o mixed.wav`

असली काम **ducking** है: बोलते समय संगीत अपने आप नीचे, चुप्पी में भर आए। ffmpeg
का `sidechaincompress` — आवाज़ ही वह हाथ है जो संगीत दबाती है। attack 12ms (बोलते
ही दबे), release 420ms (झटके से नहीं, धीरे भरे)।

संगीत का अपना स्तर `--bed` (default −26 dB), कितना और दबे `--duck` (default 7 dB)।
Sound effects `--sfx 12.4:whoosh.wav` से उस पल पर। आख़िर में पूरा मिश्रण −14 LUFS।

`--tone` से एक सादा drone बन जाता है — सिर्फ़ जाँचने के लिए, असली video के लिए नहीं।


### 8. Shorts  ✅ बना
```
python scripts/build_short.py plans/<name>/scene-plan.json -o projects/<name>
```
9:16 (**1080×1920**) का अपना template — landscape काटकर नहीं। हद **59 सेकंड**:
60 से ऊपर का Short copyright claim पड़ने पर पूरी दुनिया में बंद हो जाता है।

सुरक्षित जगह: ऊपर ~13% और नीचे ~20% में YouTube के अपने बटन आते हैं, इसलिए सब
कुछ बीच की पट्टी में। captions 26 अक्षर प्रति पंक्ति (लंबी फ़िल्म के 42 नहीं —
परदा एक तिहाई चौड़ा है और अक्षर दोगुने बड़े)। हर जड़ तस्वीर पर बहुत धीमा खिंचाव,
वरना `dead_stretch` आती है और frame मरा हुआ लगता है।

### 9. Credits और cache
- हर video का `credits.json` — कौन-सा clip, किसका, किस licence पर। यही description में जाएगा।
- **Screen पर कोई credit नहीं।** Credit सिर्फ़ `credits.json` और YouTube description में।
- Pixabay के search results **24 घंटे cache** (उनकी शर्त भी यही है), ताकि हर build पर
  दोबारा API न पुकारनी पड़े
- `gsap` और `d3` repo में रहें, CDN पर निर्भर न रहें — ताकि video सालों बाद भी वैसी ही बने

### 10. Render से पहले quality check
अपने-आप जाँचा जाए: कहीं **placeholder** तो नहीं रह गया, कहीं **काली screen** तो नहीं,
कहीं **खामोशी** तो नहीं। कुछ भी मिले तो render रोक दो।

### 11. Thumbnail
`python scripts/thumbnail.py <project> --plan <scene-plan.json>`

**तीन** बनते हैं, 3840×2160, तीन अलग दाँव पर — YouTube तीन तक A/B करने देता है:

1. **सवाल** — दर्शक से सीधा सवाल, बड़े Georgia serif में (जिज्ञासा)
2. **चेहरा** — असली आदमी की तस्वीर और नाम (भरोसा)
3. **मुहर** — एक शब्द, लाल रेखा के नीचे (झटका)

तीनों "खुली फ़ाइल" शक्ल में, ऊपर सिर्फ़ VERIOVA, कोई credit नहीं (§15)।
50 MB से बड़ी निकले तो script चेतावनी देती है (YouTube की असली हद यही है) — YouTube उससे बड़ी नहीं लेता।


### 12. Publish  ✅ बना
```
python scripts/publish.py renders/x.mp4 --plan plans/x \
       --thumbnail renders/x.jpg --publish-at 2027-01-05T14:00:00Z
```
क्रम जान-बूझकर ऐसा है: **private पर चढ़ाओ → `videos.list` से जाँचो → thumbnail
लगाओ → तभी खोलो**। YouTube का अपना default `public` है, इसलिए `privacyStatus`
हर बार भेजा जाता है — एक अधूरी फ़िल्म ग़लती से सबके सामने नहीं जानी चाहिए।

कोई नया package नहीं लगा (`veriova/youtube.py` सीधे urllib पर है)। OAuth की
फ़ाइलें `secrets/` में रहती हैं, जो gitignored है।
- **सही समय पर**: `channel_check.py` के `best_slot` से, अंदाज़े से नहीं
- **मेरी हाँ के बाद ही।** Agent सब बना ले, पर YouTube पर publish तभी हो जब मैं एक बार
  देखकर हाँ कह दूँ। बिना मेरी हाँ के कुछ भी live नहीं जाएगा।

### 13. ख़र्च का हिसाब (`cost.json`)
हर video में कितना लगा, लिखा जाए: ElevenLabs के credits और OpenRouter का पैसा (tokens और
डॉलर दोनों)। साथ में अब तक का कुल जोड़, ताकि **करीब $10 का budget चुपचाप न निकल जाए**।
Budget के पास पहुँचते ही मुझे बताया जाए।

### 14. सीख (`learnings.md`)
हर video के बाद लिखा जाए: क्या चला, क्या नहीं, views और retention क्या रहे, अगली बार क्या
बदलना है। अगली video इसी file को पढ़कर शुरू हो।

### 14a. 3D shots (Three.js)

नक़्शे और 3D के लिए **Three.js** — HyperFrames के अंदर ही, browser में render होता है
(जाँच लिया: WebGL 2.0 हार्डवेयर पर चलता है)। कौन-सा 3D style कब, यह
[style guide](docs/veriova-style-guide.md#10-3d-shots-threejs) में लिखा है। छोटा सार:

- **बिंदुओं वाला globe** — धरती हज़ारों points से बनी। डेटा और "दुनिया भर में" वाले shots के लिए
- **चमकते particles** — धूल, तारे, जुड़ती हुई रेखाएँ; beat के बीच की साँस के लिए
- **असली धरती (NASA)** — NASA की free satellite तस्वीरों से: दिन का नक़्शा, **रात की रोशनी**,
  **बादल**, और camera का किसी देश पर उतरना
- **कमरा / desk वाला scene** — मेज़ पर खुली फ़ाइल, काग़ज़, लैंप — यानी Veriova का विचार असल 3D में
- **उभरा हुआ नक़्शा** — देशों पर डेटा के खंभे (3D choropleth)
- **सबूत की दीवार** — हवा में तैरते काग़ज़/तस्वीरें, camera एक-एक पर जाता हुआ

**Models और textures सिर्फ़ free/CC0** — Poly Haven, ambientCG, Kenney (तीनों CC0), और
NASA की तस्वीरें। हर asset का स्रोत `credits.json` में, चाहे licence credit माँगे या न माँगे।

Car, city या game वाले demos नहीं — वो सिर्फ़ उदाहरण थे कि Three.js क्या कर सकता है।

### 15. Screen साफ़ रहे
Video में सिर्फ़ video दिखे। कौन-से tool लगे (WhisperX, D3 वग़ैरह), कोई timer या
"film time", और footage का credit — इनमें से कुछ भी frame में नहीं आएगा। ऊपर सिर्फ़
**VERIOVA**। पूरा विवरण [style guide](docs/veriova-style-guide.md) में।

### 16. Studio हर video के साथ बढ़े

किसी video के लिए जो भी नया बनाना पड़े — visual, 3D scene, template या effect — वो
**धीरे-धीरे बने**, एक बार में सब कुछ नहीं।

और जो **अच्छा निकले** (मैं पसंद करूँ, या `hyperframes check` साफ़ पास करे), वो उसी video
में पड़ा न रह जाए — उसे studio की दोबारा-इस्तेमाल होने वाली library में डाल दिया जाए:

- नए component या effect → [`components/`](components/) (नाम + छोटा description के साथ)
- पूरे ढाँचे → [`templates/`](templates/)
- साझा styles → [`styles/`](styles/)

हर जोड़ी गई चीज़ [`components/README.md`](components/README.md) की सूची में लिखी जाए:
**नाम, एक लाइन में क्या करती है, कहाँ पहली बार बनी।**

इसका मतलब: हर अगली video पिछली से कम मेहनत माँगे। Studio हर video के साथ बड़ा होता जाए,
शून्य से शुरू न हो।

## दो पक्के नियम

**हर channel का look अलग हो, और हर video के visuals अलग हों।** एक ही template पर दोहराई
हुई videos को YouTube "दोहराया हुआ content" मान सकता है और कमाई बंद हो सकती है। इसलिए
हर channel का अपना रंग, font और ढाँचा; और हर video में visuals बदलें — यह सुविधा की बात
नहीं, कमाई बचाने की शर्त है।

**कुछ भी robotic न लगे।** न आवाज़, न captions, न cuts। "काम हो गया" काफ़ी नहीं —
"देखने-सुनने में अच्छा लगा" चाहिए।

## Keys और passwords

ElevenLabs, OpenRouter या Pixabay की API key कभी इस repo में नहीं डालनी, और chat में भी नहीं भेजनी। Keys laptop पर `.env` file में रहेंगी। इस repo की `.gitignore` उस file को GitHub पर जाने से रोकती है।

Never commit API keys. Keep them in a local `.env` file, which `.gitignore` already blocks.

## AI agents के लिए (for AI agents)

- काम शुरू करने से पहले यह README और `docs/laptop-setup.md` पढ़ें।
- Plan के कदम क्रम से करें। कोई कदम पूरा न हो तो अगले पर न जाएँ।
- Hard rule हर video पर लागू है: आवाज़ और screen एक ही पल में।
- भारी काम laptop पर चलता है, code GitHub पर रहता है।

## अभी खुले सवाल

- OmniVoice जोड़ने से पहले उसका licence देखना है। पिछली research में लिखा था कि इसका model शायद commercial use के लिए नहीं है, और monetised channel के लिए यह ज़रूरी है।
- HyperFrames में map पूरा load होने तक render रोकने का feature जुड़ा है या नहीं, यह tools वाले कदम में देखना है।
