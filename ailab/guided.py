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
SLOW = {"decide": 60, "decide/collect": 60, "find": 60, "projects/live": 45, "projects": 45, "projects/one": 45, "projects/picture": 45, "session/backfill": 150, "session/suggest": 45, "survey/scope": 45, "survey/begin": 45, "loop": 90, "lifebot": 90, "term/run": 25, "hear": 90, "focus": 45, "focus/areas": 45, "attach": 120, "xattach": 90}   # Whisper / first area scan / 📎 a 45 MB upload take longer

GETS = {"tiers", "chats", "chat", "recipes", "guide", "cards",
        "focus", "focus/areas", "focus/pack", "pickup", "estimate", "build", "preflight",
        "builds", "term/peek", "term/screen", "term/log", "index", "session/suggest", "session/errand", "session/backfill",
        "survey/scope", "survey/status", "survey/last", "threads", "threads/one",
        "sessions", "session/timeline", "worktabs",
        "projects", "projects/one", "projects/resume", "find", "projects/live", "decide", "decide/md", "decide/week", "decide/panel", "decide/talk", "kairos/day", "make/job", "make/start", "make/library", "make/helpers", "projects/finishline/week", "content"}                                          # 🗂 build #3 M1 projects                                                           # ⌨️ Terminal Everywhere             # 🎯 guided focus · 🚀 build progress
POSTS = {"new", "send", "mode", "tier", "handoff", "handoff/back", "handoff/auto", "privacy", "card", "guide/start", "guide/answer", "guide/approve", "guide/fix", "guide/add",
         "focus", "shot", "picture", "mark", "marks/clear", "park", "buildprompt", "buildprompt/better", "consolidate", "hear",
         "attach", "attach/remove", "build", "build/merge", "build/undo", "build/touch", "build/next", "writer",                                             # 🚀 1-click build
         "xattach", "xattach/remove", "xattach/list", "xattach/take", "meta", "worktabs", "session/backfill",
         "term/run", "term/keys", "term/paths", "survey", "survey/begin", "loop", "lifebot", "threads/continue",
         "projects/assign", "projects/sub", "projects/update", "projects/finish", "projects/place", "projects/picture", "projects/autopic", "projects/live", "decide/act", "decide/collect", "decide/panel", "decide/build", "make", "make/compare", "make/op", "make/remake", "make/send", "make/rate", "make/keep", "make/upload", "projects/finishline/tick", "projects/finishline/off",
         "plan/split", "plan/approve", "content/folder", "content/ensure", "content/file", "content/auto", "content/rename", "content/password", "content/unlock", "content/lock"}   # 🎨 MASTER P1 Content                    # 📎 Lab 💬 chat files (lc-…)                                                       # 📎 G6 files read on gandalf

OWED_GETS, OWED_POSTS = {"owed", "owed/log"}, {"owed/run", "owed/mark"}   # 🧰 same list + one-tap runs as Iris

# 🧭 M3: plain words → a recipe to offer. First match wins; the screen only OFFERS — Scott taps Start.
SUGGEST = [
    ("portfolio_reel", re.compile(r"\b(reel|clip|film|record|screen ?record|video of (my|the) app|portfolio video)\b", re.I)),
    ("local_art", re.compile(r"\b(nsfw|nude|naked|explicit|adult|erotic|lewd|lustify|pony|illustrious|local (art|pictures?)|uncensored)\b", re.I)),
    ("picture_set", re.compile(r"\b(pictures?|images?|photos?|pics?|art|artwork|draw\w*|illustrat\w*|paint\w*|render\w*|"
                               r"portraits?|wallpapers?|posters?|takes|stills?|shots? of)\b", re.I)),   # live 2026-11-27: "three takes" missed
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


def focus_pack(focus: dict | None, tier: str = "indie") -> str:
    """🎯 G6: the Focus Pack text for {project, area, mode} from Hermes — "" when unset or Hermes can't be reached."""
    f = focus or {}
    if not f.get("project"):
        return ""
    code, d = call("GET", "focus/pack", {"project": f["project"], "area": f.get("area") or "all", "mode": f.get("mode") or "",
                                         "tier": tier})
    return str(d.get("text") or "") if code == 200 else ""


def take_files(key: str) -> tuple[str, list]:
    """📎 The Lab 💬 chat's finished files → (block for the model, file list). Raises ValueError while still reading."""
    if not key:
        return "", []
    code, d = call("POST", "xattach/take", None, {"key": key})
    if code != 200:
        raise ValueError(d.get("error") or "📎 Hermes couldn't hand over the files.")
    return str(d.get("block") or ""), list(d.get("files") or [])


def clean_focus(b: dict) -> dict | None:
    f = b.get("focus") if isinstance(b.get("focus"), dict) else None
    if not f or not str(f.get("project") or "").strip():
        return None
    return {k: str(f.get(k) or "")[:120] for k in ("project", "area", "mode", "label")}


def suggest(text: str) -> str:
    for rid, rx in SUGGEST:
        if rx.search(text or ""):
            return rid
    return ""


def call(method: str, sub: str, query: dict | None = None, body: dict | None = None) -> tuple[int, dict]:
    sub = sub.strip("/")
    if method == "GET" and sub == "suggest":
        return 200, {"ok": True, "recipe": suggest(str((query or {}).get("text", "")))}
    owed = sub in OWED_GETS if method == "GET" else sub in OWED_POSTS     # 🧰 Owed on the Desk (2026-12-07) → /iris/owed…
    if not owed and ((method == "GET" and sub not in GETS) or (method == "POST" and sub not in POSTS)):
        return 404, {"ok": False, "error": "no such guided route"}
    try:
        tok = _token()
    except GuidedError as e:
        return 503, {"ok": False, "error": str(e)}
    url = f"{IRIS}/iris/{sub}" if owed else f"{IRIS}/iris/chat/{sub}"
    if query:
        url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v not in (None, "")})
    data = json.dumps(body or {}).encode() if method == "POST" else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json", "X-Iris-Token": tok})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # loopback never through a proxy
    try:
        with opener.open(req, timeout=SLOW.get(sub, TIMEOUT_S)) as r:                       # noqa: S310 — loopback Iris
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read() or b"{}")
        except ValueError:
            d = {}
        if d.get("needs_confirm"):                      # ⌨️ a risky command: the screen shows the second-tap strip
            return e.code, {**d, "ok": False}
        return e.code, {"ok": False, "error": d.get("error") or f"Iris answered {e.code}"}
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        why = getattr(e, "reason", e)
        return 502, {"ok": False, "error": f"Can't reach Iris at {IRIS} ({why}) — on gandalf: systemctl --user restart iris-receiver"}
    except ValueError:
        return 502, {"ok": False, "error": "Iris sent something that isn't JSON."}


VIDEO = {".mp4": "video/mp4", ".webm": "video/webm"}
BID_RX = re.compile(r"^[a-z0-9-]{4,40}$")
SHOT_RX = re.compile(r"^[0-9a-f]{7,40}_(before|after)\.png$")


def build_shot(bid: str, name: str) -> tuple[int, bytes, dict]:
    """🖼 Show me M4: one Before/After picture of a build commit (png) from Hermes. Names are checked here too."""
    if not BID_RX.match(bid or "") or not SHOT_RX.match(name or ""):
        return 404, b"No such picture.", {}
    try:
        tok = _token()
    except GuidedError as e:
        return 503, str(e).encode(), {}
    url = f"{IRIS}/iris/chat/build/shot?" + urllib.parse.urlencode({"bid": bid, "name": name})
    req = urllib.request.Request(url, headers={"X-Iris-Token": tok})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=TIMEOUT_S) as r:                                      # noqa: S310 — loopback Iris
            data = r.read(8_000_000)
    except urllib.error.HTTPError as e:
        return (404 if e.code == 404 else 502), b"No such picture.", {}
    except (urllib.error.URLError, TimeoutError, OSError):
        return 502, b"Can't reach Iris.", {}
    if not data.startswith(b"\x89PNG"):
        return 502, b"Not a picture.", {}
    return 200, data, {"Content-Type": "image/png", "Cache-Control": "private, max-age=86400"}   # a commit's picture never changes


PID_RX = re.compile(r"^[a-z0-9-]{1,40}$")
PROJ_PIC = {b"\x89PNG": "image/png", b"\xff\xd8\xff": "image/jpeg", b"GIF8": "image/gif", b"RIFF": "image/webp", b"<svg": "image/svg+xml"}


def project_pic(pid: str, sub: str = "", which: str = "pic") -> tuple[int, bytes, dict]:
    """🗂 build #3 M1: a project / sub-project picture from Hermes (stored upload, or its drawn badge).
    which="live/pic" → 🖥 M4 the page's live picture (png only)."""
    if not PID_RX.match(pid or "") or (sub and not PID_RX.match(sub)) or which not in ("pic", "live/pic"):
        return 404, b"No such project.", {}
    try:
        tok = _token()
    except GuidedError as e:
        return 503, str(e).encode(), {}
    url = f"{IRIS}/iris/chat/projects/{which}?" + urllib.parse.urlencode({"id": pid, **({"sub": sub} if sub else {})})
    req = urllib.request.Request(url, headers={"X-Iris-Token": tok})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=TIMEOUT_S) as r:                                      # noqa: S310 — loopback Iris
            data = r.read(9_000_000)
    except urllib.error.HTTPError as e:
        return (404 if e.code == 404 else 502), b"No such picture.", {}
    except (urllib.error.URLError, TimeoutError, OSError):
        return 502, b"Can't reach Iris.", {}
    ct = next((v for m, v in PROJ_PIC.items() if data.startswith(m)), "")
    if not ct or (which != "pic" and ct != "image/png"):
        return 502, b"Not a picture.", {}
    hd = {"Content-Type": ct, "Cache-Control": "private, max-age=300"}
    if ct == "image/svg+xml":
        hd["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'"     # a drawn badge, never scripts
    return 200, data, hd


MAKE_FILE = ((b"ID3", "audio/mpeg"), (b"\xff\xfb", "audio/mpeg"), (b"\xff\xf3", "audio/mpeg"), (b"OggS", "audio/ogg"),
             (b"\x1aE\xdf\xa3", "video/webm"),
             (b"\x89PNG", "image/png"), (b"\xff\xd8\xff", "image/jpeg"))   # 🖼 2026-12-01: full-size pictures (viewer, ⬇ Full size) were refused


def _make_ct(data: bytes) -> str:
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "audio/wav"
    if data[4:8] == b"ftyp":
        return "video/mp4"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return next((v for m, v in MAKE_FILE if data.startswith(m)), "")


def make_file(path: str) -> tuple[int, bytes, dict]:
    """🎵🎞 build #3 M9: play a Make-box sound or clip on the page. Hermes only serves files the Make box made."""
    if not path or len(path) > 1000 or "\x00" in path or not path.startswith("/"):
        return 404, b"No such file.", {}
    try:
        tok = _token()
    except GuidedError as e:
        return 503, str(e).encode(), {}
    req = urllib.request.Request(f"{IRIS}/iris/chat/make/file?" + urllib.parse.urlencode({"path": path}), headers={"X-Iris-Token": tok})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=TIMEOUT_S) as r:                                      # noqa: S310 — loopback Iris
            data = r.read(80_000_001)
    except urllib.error.HTTPError as e:
        return (404 if e.code in (400, 404) else 502), b"No such file.", {}
    except (urllib.error.URLError, TimeoutError, OSError):
        return 502, b"Can't reach Iris.", {}
    ct = _make_ct(data)
    if not ct or len(data) > 80_000_000:
        return 502, b"Not a picture, sound or clip.", {}
    return 200, data, {"Content-Type": ct, "Cache-Control": "private, max-age=3600"}


def find_thumb(path: str) -> tuple[int, bytes, dict]:
    """🔎 build #3 M3: a small picture of a media hit. Hermes checks the file sits under its media folders."""
    if not path or len(path) > 1000 or "\x00" in path or not path.startswith("/"):
        return 404, b"No such picture.", {}
    try:
        tok = _token()
    except GuidedError as e:
        return 503, str(e).encode(), {}
    req = urllib.request.Request(f"{IRIS}/iris/chat/find/thumb?" + urllib.parse.urlencode({"path": path}), headers={"X-Iris-Token": tok})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=TIMEOUT_S) as r:                                      # noqa: S310 — loopback Iris
            data = r.read(7_000_000)
    except urllib.error.HTTPError as e:
        return (404 if e.code == 404 else 502), b"No such picture.", {}
    except (urllib.error.URLError, TimeoutError, OSError):
        return 502, b"Can't reach Iris.", {}
    ct = next((v for m, v in PROJ_PIC.items() if data.startswith(m) and m != b"<svg"), "")
    if not ct:
        return 502, b"Not a picture.", {}
    return 200, data, {"Content-Type": ct, "Cache-Control": "private, max-age=3600"}


PICS = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}   # 🎯 focus shots only


def media(rel: str, rng: str = "") -> tuple[int, bytes, dict]:
    """🎞 G5c: a reel/clip for the player — only a video file under hermes-data (captures/, media/). Range-aware for phones."""
    base = Path(os.environ.get("HERMES_DATA", str(Path.home() / "hermes-data"))).expanduser().resolve()
    try:
        p = Path(rel).expanduser().resolve(strict=True)
    except (OSError, RuntimeError):
        return 404, b"No such video.", {}
    ct = VIDEO.get(p.suffix.lower())
    if not ct and p.suffix.lower() in PICS and p.is_file() and \
            ((base / "chat" / "shots") in p.parents or (base / "chat" / "attach") in p.parents):   # 🖼 + attachment thumbs
        return 200, p.read_bytes(), {"Content-Type": PICS[p.suffix.lower()], "Cache-Control": "max-age=3600"}
    if not ct or base not in p.parents or not p.is_file():
        return 404, b"Not a Hermes video.", {}
    size = p.stat().st_size
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng or "")
    if m and (m.group(1) or m.group(2)):
        a = int(m.group(1)) if m.group(1) else max(0, size - int(m.group(2)))
        b = min(int(m.group(2)) if m.group(1) and m.group(2) else size - 1, a + 8 * 1024 * 1024 - 1, size - 1)
        if a >= size:
            return 416, b"", {"Content-Range": f"bytes */{size}"}
        with p.open("rb") as f:
            f.seek(a)
            data = f.read(b - a + 1)
        return 206, data, {"Content-Type": ct, "Content-Range": f"bytes {a}-{b}/{size}", "Accept-Ranges": "bytes"}
    if size > 200 * 1024 * 1024:
        return 413, b"Too big to send whole - the player asks in pieces.", {}
    return 200, p.read_bytes(), {"Content-Type": ct, "Accept-Ranges": "bytes"}
