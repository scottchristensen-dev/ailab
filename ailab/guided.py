"""🧭 Guided — the Lab's door to Hermes's one chat engine (guided chat G5b, 2026-11-27).

The engine and its recipes live in Hermes (iris_receiver, /iris/chat/…, header X-Iris-Token). The page never sees that
token: this module adds it on the loopback hop. Only the routes the Guided screen needs are passed through."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

IRIS = os.environ.get("IRIS_URL", "http://127.0.0.1:8788").rstrip("/")
TOKEN_FILE = Path(os.environ.get("IRIS_INBOX", str(Path.home() / "hermes-forge" / "inbox" / "iris"))).expanduser() / ".iris_token"
TIMEOUT_S = 20

GETS = {"tiers", "chats", "chat", "recipes", "guide", "cards"}
POSTS = {"new", "send", "tier", "card", "guide/start", "guide/answer", "guide/approve", "guide/fix"}

# 🧭 M3: plain words → a recipe to offer. First match wins; the screen only OFFERS — Scott taps Start.
SUGGEST = [
    ("portfolio_reel", re.compile(r"\b(reel|clip|film|record|screen ?record|video of (my|the) app|portfolio video)\b", re.I)),
    ("picture_set", re.compile(r"\b(pictures?|images?|photos?|art|draw|illustrat\w*)\b", re.I)),
]


class GuidedError(Exception):
    pass


def _token() -> str:
    try:
        t = TOKEN_FILE.read_text().strip()
    except OSError:
        t = ""
    if not t:
        raise GuidedError(f"Iris's token isn't at {TOKEN_FILE} — is the Iris receiver set up on this machine?")
    return t


def suggest(text: str) -> str:
    for rid, rx in SUGGEST:
        if rx.search(text or ""):
            return rid
    return ""


def call(method: str, sub: str, query: dict | None = None, body: dict | None = None) -> tuple[int, dict]:
    sub = sub.strip("/")
    if method == "GET" and sub == "suggest":
        return 200, {"ok": True, "recipe": suggest(str((query or {}).get("text", "")))}
    if (method == "GET" and sub not in GETS) or (method == "POST" and sub not in POSTS):
        return 404, {"ok": False, "error": "no such guided route"}
    try:
        tok = _token()
    except GuidedError as e:
        return 503, {"ok": False, "error": str(e)}
    url = f"{IRIS}/iris/chat/{sub}"
    if query:
        url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v not in (None, "")})
    data = json.dumps(body or {}).encode() if method == "POST" else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json", "X-Iris-Token": tok})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # loopback never through a proxy
    try:
        with opener.open(req, timeout=TIMEOUT_S) as r:                       # noqa: S310 — loopback Iris
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read() or b"{}")
        except ValueError:
            d = {}
        return e.code, {"ok": False, "error": d.get("error") or f"Iris answered {e.code}"}
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        why = getattr(e, "reason", e)
        return 502, {"ok": False, "error": f"Can't reach Iris at {IRIS} ({why}) — on gandalf: systemctl --user restart iris-receiver"}
    except ValueError:
        return 502, {"ok": False, "error": "Iris sent something that isn't JSON."}
