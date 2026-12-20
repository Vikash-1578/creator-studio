# औज़ार कैसे लगे हैं

`docs/laptop-setup.md` बताती है कि शुरू से setup कैसे करना है। यह फ़ाइल बताती है कि
**इस laptop पर अभी क्या लगा है, और कौन सा जुगाड़ क्यों लगाना पड़ा** — ताकि `.venv`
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

## जुगाड़ 1 — torchcodec को ffmpeg 7 की DLLs चाहिए

**दिक़्क़त:** WhisperX ऑडियो नहीं खोल पाता था। torchcodec 0.7 ffmpeg 7 की DLLs
माँगता है, और वे `PATH` में होने भर से नहीं मिलतीं — Windows में Python 3.8 से
DLL खोज `PATH` से नहीं होती, `os.add_dll_directory()` से होती है।

**हल:** ffmpeg 7 की shared DLLs `tools/ffmpeg7/` में रखी हैं:

```
avcodec-61.dll  avdevice-61.dll  avfilter-10.dll  avformat-61.dll
avutil-59.dll   postproc-58.dll  swresample-5.dll swscale-8.dll
```

और `.venv` के अंदर एक hook फ़ाइल बनाई है जो हर बार Python शुरू होते ही यह folder
DLL खोज में जोड़ देती है:

`.venv/Lib/site-packages/zz_creator_studio_ffmpeg7.pth`
```python
import os,sys,pathlib; _p=pathlib.Path(sys.prefix).parent/"tools"/"ffmpeg7"; _p.is_dir() and os.add_dll_directory(str(_p))
```

नाम `zz_` से शुरू होता है ताकि यह बाक़ी `.pth` फ़ाइलों के बाद चले।

> **`.venv` दोबारा बनाया तो यह फ़ाइल चली जाएगी।** `tools/ffmpeg7/` git में है, पर
> `.venv` नहीं। नया `.venv` बनाने के बाद यह एक लाइन फिर से लिखनी पड़ेगी, वरना
> WhisperX चुपचाप टूटेगा — error साफ़ नहीं बताता कि DLL की कमी है।

फिर से बनाने पर:

```powershell
python -c "import pathlib,sys; pathlib.Path(sys.prefix,'Lib','site-packages','zz_creator_studio_ffmpeg7.pth').write_text('import os,sys,pathlib; _p=pathlib.Path(sys.prefix).parent/\"tools\"/\"ffmpeg7\"; _p.is_dir() and os.add_dll_directory(str(_p))')"
```

जाँच: `./.venv/Scripts/python.exe -c "import torchcodec; print('ok')"`

## जुगाड़ 2 — PyTorch सादा नहीं चलेगा

`pip install torch` CPU वाला या पुराना CUDA वाला लाता है, और RTX 5050 (sm_120)
उस पर नहीं चलता — error आता है कि GPU इस build के लिए बहुत नया है।

```powershell
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
```

जाँच: `torch.cuda.is_available()` → `True`, और `torch.version.cuda` → `12.8`

## जुगाड़ 3 — WhisperX का large-v3 उतरा नहीं है

अभी सिर्फ़ `tiny` model cache में है। `large-v3` करीब 3 GB का है और Hindi videos के
लिए चाहिए होगा — पहली बार चलाने पर अपने आप उतरेगा, तब वक़्त लगेगा।

## चलाने का तरीक़ा

हमेशा `.venv` वाला Python सीधे बुलाओ, `activate` के भरोसे मत रहो:

```powershell
./.venv/Scripts/python.exe scripts/voiceover.py plans/petrov/script.md -o cache/petrov-vo
```

अनजान फ़ाइलें पढ़ने वाली script `-I` के साथ चलाओ, ताकि उसी folder से कोई नक़ली
module न उठ जाए।
