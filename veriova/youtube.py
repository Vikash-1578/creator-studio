"""YouTube Data API — बिना किसी नए package के.

google-api-python-client नहीं लगाया: वह अपने साथ छह और packages खींचता है, और
हमें सिर्फ़ चार काम चाहिए — चढ़ाना, thumbnail, जानकारी बदलना, और channel पढ़ना.
इसलिए सीधे urllib, जैसे stock.py करता है.

Keys कहाँ: `secrets/youtube-client.json` में Google Cloud से उतारी हुई
"Desktop app" वाली OAuth client, और `secrets/youtube-token.json` में उसका
refresh token. दोनों .gitignore में हैं और इनमें से कुछ भी chat में नहीं आता.

पहली बार `python scripts/publish.py --login` चलाना पड़ता है: वह browser खोलेगा,
तुम अपने ही channel से अनुमति दोगे, और token फ़ाइल बन जाएगी. उसके बाद चुपचाप
चलता रहेगा.
"""

from __future__ import annotations

import json
import mimetypes
import secrets as _secrets
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / "secrets"
CLIENT = SECRETS / "youtube-client.json"
TOKEN = SECRETS / "youtube-token.json"

AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"

# सिर्फ़ उतना ही माँगो जितना चाहिए. youtube.upload चढ़ाने के लिए, youtube
# बदलने और पढ़ने के लिए. analytics अलग scope है — वह तब जोड़ेंगे जब चाहिए.
SCOPES = "https://www.googleapis.com/auth/youtube.upload " \
         "https://www.googleapis.com/auth/youtube"


class _Catch(BaseHTTPRequestHandler):
    code = None
    state = None

    def do_GET(self):                                             # noqa: N802
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        _Catch.code = (q.get("code") or [None])[0]
        _Catch.state = (q.get("state") or [None])[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write("<h2>हो गया — यह खिड़की बंद कर दो.</h2>".encode("utf-8"))

    def log_message(self, *a):                                    # चुप रहो
        pass


def _post(url, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def login():
    """एक बार का काम: browser खोलो, अनुमति लो, refresh token रख लो."""
    if not CLIENT.is_file():
        raise SystemExit(
            f"{CLIENT} नहीं है.\n"
            "Google Cloud Console > APIs & Services > Credentials में\n"
            "'OAuth client ID' > 'Desktop app' बनाओ, JSON उतारो, और उसे\n"
            f"{CLIENT} के नाम से रखो. YouTube Data API v3 चालू करना मत भूलना.")
    conf = json.loads(CLIENT.read_text(encoding="utf-8"))
    conf = conf.get("installed") or conf.get("web") or conf
    cid, csec = conf["client_id"], conf["client_secret"]

    srv = HTTPServer(("127.0.0.1", 0), _Catch)
    redirect = f"http://127.0.0.1:{srv.server_port}/"
    state = _secrets.token_urlsafe(16)
    url = AUTH + "?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code",
        "scope": SCOPES, "access_type": "offline", "prompt": "consent",
        "state": state})
    print("  browser खुल रहा है — अपने ही channel से अनुमति दो.")
    print(f"  न खुले तो यह पता खोलो:\n  {url}")
    webbrowser.open(url)
    srv.handle_request()
    if not _Catch.code or _Catch.state != state:
        raise SystemExit("अनुमति नहीं मिली (या state मेल नहीं खाया)")

    tok = _post(TOKEN_URL, {"code": _Catch.code, "client_id": cid,
                            "client_secret": csec, "redirect_uri": redirect,
                            "grant_type": "authorization_code"})
    SECRETS.mkdir(exist_ok=True)
    TOKEN.write_text(json.dumps(tok, indent=2), encoding="utf-8")
    print(f"  token रख लिया: {TOKEN}  (यह फ़ाइल git में नहीं जाती)")
    return tok


def access_token():
    """हर बार ताज़ा access token — refresh token से."""
    if not TOKEN.is_file():
        raise SystemExit("पहले `python scripts/publish.py --login` चलाओ")
    conf = json.loads(CLIENT.read_text(encoding="utf-8"))
    conf = conf.get("installed") or conf.get("web") or conf
    tok = json.loads(TOKEN.read_text(encoding="utf-8"))
    fresh = _post(TOKEN_URL, {"client_id": conf["client_id"],
                              "client_secret": conf["client_secret"],
                              "refresh_token": tok["refresh_token"],
                              "grant_type": "refresh_token"})
    return fresh["access_token"]


def _json_call(method, url, token, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"YouTube {e.code}: {e.read().decode()[:600]}")


def upload(path, snippet, status, token=None, on_progress=None):
    """resumable upload — बड़ी फ़ाइल टुकड़ों में जाती है.

    status में privacyStatus हमेशा भेजा जाता है. YouTube की अपनी default
    'public' है: न भेजो तो फ़िल्म सीधे सबके सामने चली जाती है. इसीलिए
    publish.py हमेशा पहले 'private' भेजता है.
    """
    token = token or access_token()
    path = Path(path)
    size = path.stat().st_size
    meta = json.dumps({"snippet": snippet, "status": status}).encode()
    url = UPLOAD + "/videos?" + urllib.parse.urlencode(
        {"part": "snippet,status", "uploadType": "resumable"})
    req = urllib.request.Request(url, data=meta, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/json; charset=UTF-8")
    req.add_header("X-Upload-Content-Length", str(size))
    req.add_header("X-Upload-Content-Type", "video/*")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            session = r.headers["Location"]
    except urllib.error.HTTPError as e:
        raise SystemExit(f"YouTube {e.code}: {e.read().decode()[:600]}")

    chunk = 8 * 1024 * 1024
    sent = 0
    with open(path, "rb") as f:
        while sent < size:
            blob = f.read(chunk)
            end = sent + len(blob) - 1
            r2 = urllib.request.Request(session, data=blob, method="PUT")
            r2.add_header("Content-Length", str(len(blob)))
            r2.add_header("Content-Range", f"bytes {sent}-{end}/{size}")
            try:
                with urllib.request.urlopen(r2, timeout=600) as resp:
                    out = json.loads(resp.read().decode() or "{}")
                    if on_progress:
                        on_progress(size, size)
                    return out
            except urllib.error.HTTPError as e:
                if e.code != 308:                 # 308 = और भेजो
                    raise SystemExit(f"YouTube {e.code}: {e.read().decode()[:600]}")
                rng = e.headers.get("Range")
                sent = int(rng.split("-")[1]) + 1 if rng else sent + len(blob)
                if on_progress:
                    on_progress(sent, size)
    raise SystemExit("upload अधूरा रह गया")


def set_thumbnail(video_id, image, token=None):
    token = token or access_token()
    image = Path(image)
    kind = mimetypes.guess_type(image.name)[0] or "image/jpeg"
    url = UPLOAD + f"/thumbnails/set?videoId={video_id}"
    req = urllib.request.Request(url, data=image.read_bytes(), method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", kind)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"thumbnail {e.code}: {e.read().decode()[:400]}")


def get_video(video_id, token=None, part="snippet,status,statistics"):
    token = token or access_token()
    return _json_call("GET", f"{API}/videos?part={part}&id={video_id}", token)


def set_status(video_id, status, token=None):
    """privacy बदलो — private से public, या किसी समय पर छूटने के लिए."""
    token = token or access_token()
    return _json_call("PUT", f"{API}/videos?part=status", token,
                      {"id": video_id, "status": status})


def my_channel(token=None):
    token = token or access_token()
    return _json_call(
        "GET", f"{API}/channels?part=snippet,statistics,contentDetails&mine=true", token)


def playlist_items(playlist_id, token=None, limit=50):
    token = token or access_token()
    got, page = [], None
    while len(got) < limit:
        q = {"part": "snippet,contentDetails", "playlistId": playlist_id,
             "maxResults": min(50, limit - len(got))}
        if page:
            q["pageToken"] = page
        d = _json_call("GET", f"{API}/playlistItems?" + urllib.parse.urlencode(q), token)
        got += d.get("items", [])
        page = d.get("nextPageToken")
        if not page:
            break
    return got


def videos_stats(ids, token=None):
    token = token or access_token()
    out = []
    for i in range(0, len(ids), 50):
        d = _json_call("GET", f"{API}/videos?part=snippet,statistics,contentDetails&id="
                              + ",".join(ids[i:i + 50]), token)
        out += d.get("items", [])
    return out
