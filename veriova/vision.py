"""एक तस्वीर vision model को दिखाकर पूछने का एक ही तरीक़ा.

दो जगह काम आता है:

* `scripts/evidence.py` — script लिखने से **पहले**: यह clip सचमुच दिखाती क्या है?
* `scripts/check_frames.py` — build के **बाद**: जो दिख रहा है वह शब्दों से मेल
  खाता है या नहीं.

key सिर्फ़ यहाँ से गुज़रती है, कहीं लिखी नहीं जाती.
"""
from __future__ import annotations

import base64
import json
import re
import time
import urllib.error
import urllib.request

API = "https://openrouter.ai/api/v1/chat/completions"

# पहले मुफ़्त, फिर सस्ते. पहला जो चल जाए वही इस्तेमाल होता है.
MODELS = [
    "nvidia/nemotron-3.5-super-vl:free",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "deepseek/deepseek-v4.1-flash-1214",      # ~$0.034 / 1M input
    "qwen/qwen3.7-flash",                     # ~$0.030 / 1M input
    "google/gemma-4-26b-a4b-it",              # ~$0.033 / 1M input
]


def pick_model(key, image, probe="Reply with the single word: ok"):
    """पहला model जो सचमुच जवाब दे. मुफ़्त वाले अक्सर 429/503 देते हैं."""
    for mdl in MODELS:
        out, _u, err = ask(key, mdl, image, probe, tries=1)
        if out:
            return mdl, None
    return None, "कोई भी vision model जवाब नहीं दे रहा"


def ask(key, model, image, prompt, tries=3):
    b64 = base64.b64encode(open(image, "rb").read()).decode()
    body = json.dumps({
        "model": model, "max_tokens": 800, "temperature": 0,
        # सोचने वाले models पूरा budget सोचने में लगा देते हैं और जवाब ख़ाली आता है
        "reasoning": {"enabled": False},
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}],
    }).encode()
    last = ""
    for t in range(tries):
        req = urllib.request.Request(API, data=body, headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as f:
                j = json.load(f)
            return j["choices"][0]["message"]["content"], j.get("usage", {}), None
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code} {e.read().decode('utf-8', 'replace')[:180]}"
            if e.code in (429, 502, 503) and t + 1 < tries:
                time.sleep(4 * (t + 1)); continue
            return None, {}, last
        except Exception as e:
            last = f"{type(e).__name__} {str(e)[:140]}"
            if t + 1 < tries:
                time.sleep(3); continue
    return None, {}, last


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
