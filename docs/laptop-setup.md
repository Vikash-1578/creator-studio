# Laptop setup (Windows 11)

यह plan का कदम 2 है: Python, Node और ffmpeg लगाना। इसमें करीब आधा घंटा लगता है। Tools (WhisperX वगैरह) इसके बाद एक-एक करके लगेंगे।

This is step 2 of the plan. All commands go in PowerShell.

## 0. GPU check

Start menu में "PowerShell" खोलें और लिखें:

```powershell
nvidia-smi
```

अगर GPU का नाम और driver version दिखे, तो ठीक है। अगर error आए, तो पहले NVIDIA App या ASUS Armoury Crate से GPU driver update करें।

## 1. ज़रूरी software

Windows 11 में `winget` पहले से होता है। ये चार commands एक-एक करके चलाएँ:

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.11 -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Gyan.FFmpeg -e
```

Python 3.11 इसलिए, क्योंकि WhisperX जैसे tools नए Python पर कई बार नहीं चलते। Google Chrome भी चाहिए (HyperFrames के लिए), ज़्यादातर पहले से होता है।

## 2. Check करें

PowerShell बंद करके दोबारा खोलें, फिर:

```powershell
git --version
python --version
node --version
ffmpeg -version
```

चारों का version दिखना चाहिए। Node का version 22 या उससे ऊपर होना चाहिए।

## 3. Repo laptop पर लाएँ

```powershell
cd $HOME\Documents
git clone https://github.com/Vikash-1578/creator-studio.git
cd creator-studio
```

## 4. Python का अलग environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

अगर "running scripts is disabled" वाला error आए, तो यह एक बार चलाएँ और फिर ऊपर वाली दूसरी line दोबारा:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Line की शुरुआत में `(.venv)` दिखने लगे, तो environment चालू है।

## 5. Keys की file

`creator-studio` folder में `.env` नाम की file बनाएँ (Notepad से)। इसमें बाद में keys जाएँगी, जैसे:

```
ELEVENLABS_API_KEY=
DEEPSEEK_API_KEY=
PEXELS_API_KEY=
PIXABAY_API_KEY=
```

`=` के बाद अपनी key laptop पर ही लिखें। यह file GitHub पर नहीं जाती, और key किसी chat में न भेजें।

## आगे क्या

यह हो जाए, तो कदम 3 में tools एक-एक करके लगेंगे: WhisperX (GPU वाला PyTorch इसी के साथ आएगा), librosa, HyperFrames और ElevenLabs।
