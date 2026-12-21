# Veriova component library

जो भी visual, 3D scene या effect किसी video के लिए बना और **अच्छा निकला** (पसंद आया, या
`hyperframes check` साफ़ पास हुआ), वो यहाँ दर्ज होता है — ताकि अगली video शून्य से शुरू न हो।
यह नियम [README, कदम 16](../README.md) में लिखा है।

## सूची

| नाम | क्या करता है | कहाँ है | पहली बार |
|---|---|---|---|
| `veriova.css` | पूरा "खुली फ़ाइल" look — रंग, type, texture, scrim, label, exhibit, HUD | [`styles/veriova.css`](../styles/veriova.css) | veriova-dossier |
| केस-लेबल (lower third) | चौड़ाई से खुलने वाला paper लेबल; कोई पट्टा कभी text के ऊपर नहीं गुज़रता | `.v-label` in `styles/veriova.css` | veriova-dossier |
| मुहर (stamp) | लाल टाइपराइटर मुहर, हल्के झटके के साथ आती है | `.v-stamp` in `styles/veriova.css` | veriova-dossier |
| full-screen beat shots | हर beat की अपनी B-roll, पूरी screen पर, बीच में cross-dissolve | [`templates/dossier/`](../templates/dossier/) | veriova-dossier |
| 3D globe (Three.js) | D3 से बनी texture पर असली 3D globe, camera fly-to, great-circle arcs, pulse ring | [`templates/dossier/`](../templates/dossier/) | veriova-dossier |
| word-sync captions | WhisperX के timestamps पर शब्द-दर-शब्द captions | [`templates/sync-captions/`](../templates/sync-captions/) | veriova-demo |
| 2D map exhibit (SVG) | D3 orthographic globe, देश highlight + routes — हल्का विकल्प | [`templates/map-doc/`](../templates/map-doc/) | veriova-map |

| पंक्ति वाले captions | एक बार screen पर एक पूरी पंक्ति; अपने आप इतनी देर रुकती है कि पढ़ी जा सके | `styles/veriova.css` → `.v-caps .line` | The night the computer lied |
| नई फ़ाइल की पट्टी | हर मोड़ पर काग़ज़ी पट्टी screen पर से गुज़रती है: "FILE 02 · THE SUN" | `styles/veriova.css` → `.v-turn` | The night the computer lied |
| शब्दों से beat ढूँढना | plan में शब्द-नंबर नहीं, वही वाक्य लिखो जो उस पल बोला जाता है | `scripts/build_dossier_video.py` → `find_at()` | The night the computer lied |
| विषय की जाँच | Pixabay की भटकी हुई clip अपने आप छँट जाती है (stem के बाद पूरा शब्द मिले) | `scripts/build_dossier_video.py` → `relevant()` | JFK dossier |
| एक clip दो बार नहीं | चुनी हुई हर clip दर्ज होती है, दोबारा नहीं आती | `scripts/build_dossier_video.py` → `used` | The night the computer lied |

| frame की जाँच | हर beat का frame बोले गए शब्दों से मिलाकर देखा जाता है; tags पर भरोसा नहीं | `scripts/check_frames.py` | The night the computer lied |

| फ़ाइल में चिपकी फ़ोटो | असली आदमी की तस्वीर — पीछे धुँधली परत, बीच में फ़ोटो, बहुत धीमा zoom | `still()` in `scripts/build_dossier_video.py` | The night the computer lied |
| लय के निशान | script में `[pause]`/`[slow]`; बोले नहीं जाते, captions से हटते हैं | `scripts/voiceover.py` | The night the computer lied |

## नया जोड़ते समय

1. पहले उसे video में बनाओ और चलाकर देखो
2. `npx hyperframes check` साफ़ निकले
3. तभी उसे `styles/`, `components/` या `templates/` में निकालो
4. ऊपर की तालिका में एक पंक्ति जोड़ो — **नाम, एक लाइन, कहाँ, पहली बार कहाँ बनी**

## नियम: हर video अपनी चीज़ें ख़ुद बनाती है

यहाँ सिर्फ़ **साज़-सामान** रहता है — texture बनाने वाला, render का अनुबंध.
**कोई शक्ल नहीं.**

जो चीज़ screen पर दिखती है — वह console, वह इमारत, वह नक़्शा, वह मशीन — वह
उसी video के साथ बनती है: `plans/<name>/built/`. दोबारा इस्तेमाल नहीं होती.

वजह साफ़ है. Real Engineering हर episode में *उसी* मशीन का 3D बनाता है,
generic engine नहीं. Johnny Harris हर कहानी के लिए *उसी* सरहद का नक़्शा.
Kurzgesagt हर episode की हर चीज़ नए सिरे से. जिस दिन हम एक globe बनाकर उसे
हर फ़िल्म में लगाने लगेंगे, उसी दिन हर फ़िल्म एक जैसी दिखने लगेगी.

नीचे वाली दो चीज़ें (`globe.js`, `cutaway.js`) इसी ग़लती में बनी थीं. इन्हें
किसी नई फ़िल्म में बिना सोचे मत लगाना — ज़रूरत हो तो उस फ़िल्म की अपनी चीज़
बनाओ, भले ही कोड यहाँ से देखकर लिखो.

## three/ — साज़-सामान और दो पुरानी चीज़ें

| फ़ाइल | क्या करती है | एक अंक से चलती है |
| --- | --- | --- |
| `globe.js` | गेंद, जो खुलकर चपटा नक़्शा बन जाती है | `flat` 0→1 |
| `cutaway.js` | बंद चीज़, जो कटकर अंदर की परतें दिखाती है | `cut` 0→1 |
| `earth-texture.js` | d3 से नक़्शे का texture, बिना network | — |

`cutaway.js` के लिए composition में एक लाइन ज़रूरी है:
`renderer.localClippingEnabled = true;`

हर component का एक ही नियम: **समय का ज़िक्र उसके अंदर नहीं.** वह सिर्फ़
`set({...})` से अपनी हालत बदलता है. समय की डोर composition के हाथ में रहती है,
इसलिए किसी भी पल पर सीधे पहुँचा जा सकता है और render हर बार एक जैसा निकलता है.

HyperFrames रुकी हुई timeline को frame-दर-frame खींचता है, इसलिए हर composition
को अपनी timeline दर्ज करनी पड़ती है:

```js
(window.__timelines ||= {})["main"] = tl;   // वरना पन्ना असली घड़ी पर चलता रहेगा
```
