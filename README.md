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
| ElevenLabs | अभी की voice, क्योंकि इसमें credits हैं | online API |
| OmniVoice (बाद में) | free local TTS, ElevenLabs की जगह लेने के लिए: github.com/k2-fsa/OmniVoice | laptop (NVIDIA GPU) |
| Hermes Agent + DeepSeek | **Manager agent** — मैं इसी से आम बातचीत की तरह बात करूँगा; यह पीछे बाकी tools और sub-agents को सोच-समझकर prompt देकर चलाएगा। Budget करीब $10 | laptop + DeepSeek API |

## Visuals: 5 free sources

1. Pexels और Pixabay: असली photos और video clips। दोनों की free API है। Pixabay की files download करके रखनी होती हैं, और दोनों को credit देना अच्छा है।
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
| 2 | Laptop setup: Python, Node, ffmpeg ([docs/laptop-setup.md](docs/laptop-setup.md)) | अगला |
| 3 | Tools एक-एक करके जोड़ना: WhisperX, librosa, HyperFrames, ElevenLabs | बाकी |
| 4 | **Manager agent** लगाना (Hermes + DeepSeek): मैं उससे normal बातचीत में काम कहूँगा, वो हर tool और sub-agent को अच्छे, सोचे-समझे prompt देकर चलाएगा — [नीचे देखें](#manager-agent-कैसा-होगा) (budget करीब $10) | बाकी |
| 5 | एक छोटा test video बनाना | बाकी |

## Manager agent कैसा होगा

कदम 4 का असली मक़सद यह है:

**एक manager agent होगा, जिससे मैं आम बातचीत की तरह बात करूँगा।** कोई command सीखने की
ज़रूरत नहीं — "कल वाली video में captions थोड़े बड़े कर दो" जैसा कहना काफ़ी हो।

वो manager पीछे खुद तय करेगा कि कौन-सा tool या sub-agent चलाना है (WhisperX, librosa,
HyperFrames, ElevenLabs, Pexels/Pixabay), और **हर एक को सोचा-समझा, पूरा prompt देगा** —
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

## Keys और passwords

ElevenLabs, DeepSeek, Pexels या Pixabay की API key कभी इस repo में नहीं डालनी, और chat में भी नहीं भेजनी। Keys laptop पर `.env` file में रहेंगी। इस repo की `.gitignore` उस file को GitHub पर जाने से रोकती है।

Never commit API keys. Keep them in a local `.env` file, which `.gitignore` already blocks.

## AI agents के लिए (for AI agents)

- काम शुरू करने से पहले यह README और `docs/laptop-setup.md` पढ़ें।
- Plan के कदम क्रम से करें। कोई कदम पूरा न हो तो अगले पर न जाएँ।
- Hard rule हर video पर लागू है: आवाज़ और screen एक ही पल में।
- भारी काम laptop पर चलता है, code GitHub पर रहता है।

## अभी खुले सवाल

- OmniVoice जोड़ने से पहले उसका licence देखना है। पिछली research में लिखा था कि इसका model शायद commercial use के लिए नहीं है, और monetised channel के लिए यह ज़रूरी है।
- HyperFrames में map पूरा load होने तक render रोकने का feature जुड़ा है या नहीं, यह tools वाले कदम में देखना है।
