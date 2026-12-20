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

## नया जोड़ते समय

1. पहले उसे video में बनाओ और चलाकर देखो
2. `npx hyperframes check` साफ़ निकले
3. तभी उसे `styles/`, `components/` या `templates/` में निकालो
4. ऊपर की तालिका में एक पंक्ति जोड़ो — **नाम, एक लाइन, कहाँ, पहली बार कहाँ बनी**
