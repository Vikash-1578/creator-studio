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

## ffmpeg — और वह जुगाड़ जिसकी ज़रूरत ही नहीं थी

**असल बात:** WhisperX audio पढ़ने के लिए `ffmpeg` **command** चलाता है
(`whisperx/audio.py` का `load_audio()`). उसे shared libraries नहीं चाहिए, बस
PATH में ffmpeg चाहिए — कोई भी version.

**जो जुगाड़ लगा रखा था:** `.venv/Lib/site-packages/` में एक `.pth` फ़ाइल, जो
torchcodec को repo के `tools/ffmpeg7/` (152 MB) की DLL दिखाती थी। वजह यह समझी
गई थी कि WhisperX बिना इसके टूटता है।

**जाँचने पर निकला कि वह समझ ग़लत थी।** `tools/ffmpeg7/` पूरा हटाकर और `.pth`
मिटाकर WhisperX वही **415 शब्द** निकालता है, GPU पर, बिना किसी error के — दोनों
बार बिलकुल बराबर। torchcodec को WhisperX कहीं छूता ही नहीं; उसे सिर्फ़ pyannote
लाता है, और pyannote उसे `try/except` में रखता है — न मिले तो बस एक warning।

इसलिए 152 MB की libraries और वह `.pth` दोनों हटा दिए गए। जुगाड़ का इलाज जुगाड़
सुधारना नहीं था, जुगाड़ हटाना था।

### अब किस चीज़ की सचमुच ज़रूरत है

| चीज़ | क्या चाहिए |
|---|---|
| WhisperX | PATH में `ffmpeg` command — कोई भी version (यहाँ 9.0.2) |
| torch | cu128 build, क्योंकि RTX 5050 Blackwell (sm_120) है |
| torchcodec | **कुछ नहीं** — न चले तो कुछ नहीं बिगड़ता |

### जाँच

```powershell
./.venv/Scripts/python.exe -m veriova.bootstrap
```

नया `.venv` बनाने के बाद **सबसे पहले यही चलाओ**। यह ffmpeg, torch, GPU, whisperx
और librosa — पाँचों देखकर बताता है कि क्या ठीक है और क्या टूटा।

`veriova/bootstrap.py` में `ensure_ffmpeg()` अब भी मौजूद है, पर सिर्फ़ उस दिन के
लिए जब कोई **नई** dependency सचमुच torchcodec माँगे। कुछ न मिले तो चुपचाप कुछ
नहीं करता। यह **repo में** है, `.venv` में नहीं, इसलिए clone करते ही साथ आता है।

### अगर कभी सचमुच torchcodec चाहिए हुआ

तब भी `.pth` मत लिखना — PEP 829 के तहत उसकी import-lines Python 3.15 से
deprecated हैं और 3.18-3.19 में चुपचाप अनदेखी कर दी जाएँगी। तब
`VERIOVA_FFMPEG_DIR` में ffmpeg **4-7** की shared libraries का folder देना
(torchcodec 0.7 ffmpeg 8 नहीं लेता), और उसमें ठीक ये छह चाहिए:
`avcodec`, `avformat`, `avutil`, `avfilter`, `swscale`, `swresample`।

Windows पर `PATH` से DLL नहीं मिलतीं — Python 3.8 से DLL की खोज उसे देखती ही
नहीं (CPython का जानबूझकर किया बदलाव, सुरक्षा के लिए), खोज
`os.add_dll_directory()` से होती है। इसीलिए वह error इतना उलझाने वाला था।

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
