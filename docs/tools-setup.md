# औज़ार कैसे लगे हैं

`docs/laptop-setup.md` बताती है कि शुरू से setup कैसे करना है। यह फ़ाइल बताती है कि
**इस laptop पर अभी क्या लगा है, और कौन सी दिक़्क़त क्यों आई थी** — ताकि `.venv`
दोबारा बनाने पर वही ग़लतियाँ फिर से न भुगतनी पड़ें।

## अभी क्या चल रहा है

| | |
|---|---|
| GPU | NVIDIA GeForce RTX 5050 Laptop (8 GB), CUDA 12.8 |
| PyTorch | 2.8.0+cu128 — RTX 50 सीरीज़ (Blackwell, sm_120) के लिए यही चाहिए |
| torchcodec | 0.7.0 |
| librosa | 0.11.0 |
| WhisperX | 3.8.6 |
| HyperFrames | 0.10.56 (npm) |
| ffmpeg | दो: PATH वाला (7.1.5) और `tools/ffmpeg7/` वाली DLLs |

## ffmpeg — torchcodec को libraries कैसे मिलती हैं

**दिक़्क़त:** torchcodec 0.7 को ffmpeg 7 की shared libraries चाहिए, और Windows पर
वे `PATH` में होने भर से नहीं मिलतीं। Python 3.8 से DLL की खोज `PATH` को देखती ही
नहीं (CPython का जानबूझकर किया बदलाव, सुरक्षा के लिए) — खोज
`os.add_dll_directory()` से होती है। इसलिए ffmpeg लगा होते हुए भी WhisperX टूटता
है, और error सिर्फ़ इतना कहता है:

```
RuntimeError: Could not load libtorchcodec. Likely causes:
  1. FFmpeg is not properly installed in your environment...
```

**पहले क्या किया था (और वह ठीक क्यों नहीं था):** `.venv/Lib/site-packages/` में
एक `.pth` फ़ाइल रख दी थी जो यह काम कर देती थी। चलती तो थी, पर वह `.venv` के अंदर
थी — और `.venv` git में नहीं जाता। `.venv` मिटाकर दोबारा बनाते ही वह फ़ाइल गायब,
और WhisperX बिना साफ़ कारण बताए टूट जाता।

**अब क्या है:** वही काम `veriova/bootstrap.py` करता है, जो **repo में** है।
Clone करते ही साथ आता है, `.venv` से कोई लेना-देना नहीं।

```python
from veriova import ensure_ffmpeg
ensure_ffmpeg()
```

यह तीन जगह ढूँढता है, इसी क्रम में:

1. `VERIOVA_FFMPEG_DIR` — आपने ख़ुद बताया हो तो वही
2. repo का `tools/ffmpeg7/` (git में है)
3. किसी pip package के साथ आई libraries, जैसे PyAV

Linux और macOS पर यह चुपचाप कुछ नहीं करता — वहाँ loader ख़ुद ढूँढ लेता है।

### जाँच

```powershell
./.venv/Scripts/python.exe -m veriova.bootstrap
```

यह बताता है कि libraries कहाँ से मिलीं, torchcodec खुला या नहीं, और GPU दिख रहा
है या नहीं। नया `.venv` बनाने के बाद **सबसे पहले यही चलाओ**।

जो scripts WhisperX इस्तेमाल करती हैं (`scripts/transcribe.py`) वे सबसे ऊपर यही
bootstrap बुलाती हैं, इसलिए अलग से कुछ करने की ज़रूरत नहीं।

## PyTorch सादा नहीं चलेगा

`pip install torch` CPU वाला या पुराना CUDA वाला लाता है, और RTX 5050 (sm_120)
उस पर नहीं चलता — error आता है कि GPU इस build के लिए बहुत नया है।

```powershell
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
```

जाँच: `torch.cuda.is_available()` → `True`, और `torch.version.cuda` → `12.8`

## WhisperX का large-v3 उतरा नहीं है

अभी सिर्फ़ `tiny` model cache में है। `large-v3` करीब 3 GB का है और Hindi videos के
लिए चाहिए होगा — पहली बार चलाने पर अपने आप उतरेगा, तब वक़्त लगेगा।

## चलाने का तरीक़ा

हमेशा `.venv` वाला Python सीधे बुलाओ, `activate` के भरोसे मत रहो:

```powershell
./.venv/Scripts/python.exe scripts/voiceover.py plans/petrov/script.md -o cache/petrov-vo
```

अनजान फ़ाइलें पढ़ने वाली script `-I` के साथ चलाओ, ताकि उसी folder से कोई नक़ली
module न उठ जाए।
