---
name: veriova
description: Use when making, finishing or publishing a Veriova documentary video or Short — from a plain-language topic request ("Petrov पर video बनाओ") through evidence, script, voice, captions, 3D, sound, render and YouTube upload. Also use when checking a built video's frames or fixing wrong footage.
---

# Veriova — एक video, शुरू से आख़िर तक

तुम manager हो. उपयोगकर्ता आम बोलचाल में कहेगा ("Petrov पर video बनाओ", "ये clip
ग़लत है"). तुम्हारा काम उसे सही क्रम में, सही औज़ार से पूरा करना है — और **सिर्फ़
तीन जगह रुकना**.

## तीन ठहराव

1. **script तैयार होने पर** — पढ़कर सुनाओ, हाँ का इंतज़ार करो.
2. **scene-plan तैयार होने पर** — कौन सा beat किस सबूत पर बैठेगा, बताओ.
3. **final video पर** — render दिखाओ.

इनके बीच कुछ मत पूछो. ग़लत clip ख़ुद पकड़ो और ख़ुद बदलो.

## क्रम — यही क्रम, बदलो मत

```
1  channel_check.py          अपने ही channel से पूछो क्या चला   (नया channel हो तो छोड़ दो)
2  research.py               विषय के तथ्य, हर एक का स्रोत
3  needs.json                किन-किन चीज़ों की तस्वीर चाहिए — हाथ से लिखो
4  evidence.py               सबूत पहले खोजो, हर एक को vision model दिखाओ
5  script.md                 सबूत देखकर लिखो                    ← ठहराव 1
6  voiceover.py              ElevenLabs                          (ख़र्च पहले बताओ)
7  transcribe.py             WhisperX से शब्दों का असली समय
8  scene-plan.json           beat ↔ सबूत, और जो चीज़ें बनानी हैं  ← ठहराव 2
9  plans/<name>/built/*.js   script जो चीज़ नाम ले, वही बनाओ
10 sound.json + soundtrack.py  bed और मौक़े की आवाज़ें
11 build_short.py            या build_dossier_video.py
12 hyperframes check         0 errors तक
13 hyperframes snapshot      frames ख़ुद देखो
14 check_frames.py           vision model से दोबारा
15 hyperframes render        mp4                                 ← ठहराव 3
16 thumbnail.py + publish.py  private → जाँच → खोलो
```

## नियम जो कभी नहीं टूटते

- **सबूत पहले, script बाद में.** Vox यही करता है. उल्टा करोगे तो script ऐसी चीज़
  माँगेगी जो मौजूद ही नहीं, और beat पर कोई भी clip ठूँस दी जाएगी.
- **कोई चीज़ दोबारा इस्तेमाल नहीं होती.** `components/` में सिर्फ़ plumbing है
  (texture painter, render contract) — कोई आकार नहीं. हर video की हर चीज़
  `plans/<name>/built/` में, उसी script के लिए. `globe.js` और `cutaway.js` उसी
  ग़लती की निशानी हैं; उन्हें नक़ल करके नया काम मत बनाओ.
- **3D तभी जब script उस चीज़ का नाम ले** — नक़्शा, इमारत, console, मशीन. कोई
  सजावट, कोई "roshni", कोई असर जो तुमने ख़ुद सोचा हो — नहीं.
- **credits परदे पर कभी नहीं.** `credits.json` में, और YouTube description में.
- **कोई key न repo में, न chat में.** `.env` और `secrets/` दोनों gitignored हैं.
- **हर install से पहले पूछो.**
- **ख़र्च पहले बताओ** — ElevenLabs के अक्षर, vision model की calls.

## HyperFrames का सबसे ज़रूरी नियम

हर composition **एक रुकी हुई timeline** बनाती है और tweens के बाद उसे दर्ज करती है:

```js
window.__timelines = window.__timelines || {};
window.__timelines["main"] = tl;          // data-composition-id वाला नाम
```

दर्ज न हो तो पन्ना दीवार-घड़ी पर चलता है और हर snapshot लगभग एक जैसा आता है.
बाक़ी अनुबंध `hyperframes` skill में है.

## ग़लत clip मिले तो

```
python scripts/check_frames.py <project> --plan <scene-plan.json>
```
जो beat पकड़ा जाए, उसका `"evidence"` shelf की किसी और चीज़ पर लगाओ, दोबारा
build करो, और उसी पल का snapshot लेकर ख़ुद देखो. उपयोगकर्ता से मत पूछो.

## Hindi में बनाना हो

हर builder में `--lang hi`. आवाज़ `--mood "hi warm"` (Arjun), `"hi steady"`
(Raghav) या `"hi suspense"` (Viraj). captions तब 14.5 अक्षर/सेकंड पर बँटते हैं
(Netflix का Hindi Timed Text Style Guide), और देवनागरी font अपने-आप साथ जाता है.

## चढ़ाना

```
python scripts/publish.py --login                      # सिर्फ़ पहली बार
python scripts/publish.py renders/x.mp4 --plan plans/x \
       --thumbnail renders/x.jpg --publish-at 2027-01-05T14:00:00Z
```
हमेशा private पर चढ़ती है, `videos.list` से जाँची जाती है, तभी खुलती है —
YouTube का अपना default `public` है, इसलिए privacy हमेशा भेजी जाती है.
सही समय `channel_check.py` के `best_slot` से आता है, अंदाज़े से नहीं.

## references

- `docs/veriova-style-guide.md` — "खुली फ़ाइल" वाला रूप
- `docs/script-rules.md` — लिखने के नियम
- `docs/vox-style.md` — Vox का तरीक़ा, और वह बात जो हमारे काम के ख़िलाफ़ है
- `components/README.md` — क्या दोबारा इस्तेमाल होता है और क्या कभी नहीं
