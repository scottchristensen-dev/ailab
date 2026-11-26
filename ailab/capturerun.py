"""🎥 Capture runs (Lab capture C2, BUILD_PROMPT_2026-11-25_lab-capture.md).

Scott types one sentence ("phone walk-through of Epochron's Family view") with the 🎥 Capture chip on:

  1. ✍️ the uncensored writer turns it into a SHOT PLAN — steps of target · open · tap/scroll · wait · shot or record N s
     (📓 Craft Book "capture" notes ride along). A writer that fails → a one-step plan from the known pages.
  2. 🗺 the plan shows as the usual plan card (▶ Start ⭐ · or type what to change → rewritten, up to 3 times).
  3. ✋ any desktop step: a plain card first (which window, how long, sound) — the real OK is Scott's ✋ in Hermes
     Needs You; the Lab can't approve itself. Skipping desktop steps is the ⭐.
  4. ▶ each step runs through Hermes capture_shot / capture_clip_start (C1), live line from the job ("📱 tapping…").
  5. 👁 Eyes asks "does this frame show X?"; a miss retries once with a fix (longer wait, top of page), then asks
     with numbered options. Clips get their poster frame from Hermes.
  6. Results land in the project (captures/ — the Keep loop), plus Hermes's own copy in the picture / Media library.

  7. 🎞 Content brief (M2, 2026-11-26): "…and put it together as a reel for my portfolio" → the plan carries a reel
     (title, shape) and, when he asks for made art, a 🎨 title picture from the Lab's own picture maker. After the
     captures: Hermes capture_assemble joins them (caption line each) → one reel in captures/ → ✋ asks before it goes
     to the portfolio inbox. Nothing is published.
  8. 🖥 Desktop control (M4, Scott's pick 1): desktop steps may name a window by its title and focus / press keys /
     type / click — Hermes runs them only inside his ✋ session and re-checks it at every step.

$0: capturing and looking both run on gandalf. Test surfaces never wait for Scott; nothing leaves the machine.
"""
from __future__ import annotations

import base64
import json
import re
import shutil
import time
from pathlib import Path

from . import eyes, makers, picture
from .mcp_client import HermesRefused
from .transport import HttpError

TARGETS = ("argus", "browser", "vm", "desktop")
ICON = {"argus": "📱", "browser": "🌐", "vm": "🪟", "desktop": "🖥"}
MAX_STEPS = 8
MAX_REPLANS = 3
JOB_WAIT_S = 20
START_WAIT_S = 780
HARD = ("refused", "not_enabled", "needs_approval")

PLAN_SYS = (
    "You plan screen captures for Scott's apps. Reply ONLY with JSON: {\"steps\": [...], \"reel\": {...}} — 1 to 8 "
    "steps. \"reel\" ONLY when he wants the captures put together (a reel, montage, showcase, one video, content for his "
    "portfolio): {\"title\": \"opening words, max 60 characters\", \"shape\": \"16:9\"|\"9:16\", \"card\": \"a picture "
    "prompt for an AI-made opening picture — only when he asks for made art, a banner or a hero picture\"}. Each step:\n"
    "{\"target\": \"argus\"|\"browser\"|\"vm\"|\"desktop\", \"url\": \"http://127.0.0.1:…\" (pages on this computer only), "
    "\"viewport\": \"phone\"|\"desktop\" (browser), \"theme\": \"light\"|\"dark\", "
    "\"do\": [{\"click\": \"text=Family\"} | {\"scroll\": 600} | {\"wait\": 1.5}] (browser), "
    "[{\"tap\": \"text=Family\"} | {\"swipe\": [540,1600,540,600]} | {\"wait\": 1.5}] (argus — tap by the words on "
    "the button, never by position), "
    "\"shot\": true OR \"record\": <seconds 3-60>, \"expect\": \"what the picture must show, in plain words\", "
    "\"label\": \"3-6 word step name\", \"caption\": \"one line shown under this piece in the reel\"}.\n"
    "desktop steps: \"window\": \"words in the window's title bar\", \"do\": [{\"focus\": \"title words\"} | "
    "{\"key\": \"ctrl+t\"} | {\"type\": \"one line of text\"} | {\"click\": [x, y]} | {\"wait\": 1.5}] — prefer keys over "
    "clicks; never guess a click position he didn't give.\n"
    "Rules: a web page on a phone that needs clicks → browser with viewport phone (clicks by visible text: \"text=…\"); "
    "an installed app → argus. "
    "argus = the real test phone (\"app\": \"<package>\" opens an installed app instead of a url; to reach a deeper "
    "screen, tap the words that open it, then wait 1.5). vm = the Windows test VM (no url). desktop = Scott's real screen — "
    "only when he asks for his desktop or a window by name. Use only the pages listed below; never invent a host. "
    "Give exactly the number of shots and clips he asks for. \"expect\" = words or things you can SEE on the screen "
    "(\"a page titled 'What are we making?'\", \"a list of books\"), never the app's name unless it is printed on "
    "the screen, never the device, length or shot number. Prefer a page he names.")


# ---------------------------------------------------------------- plan

_URL = re.compile(r"https?://(?:127\.0\.0\.1|localhost)(?::\d+)?[^\s\"'<>)]*")


def pages(run, words: str = "") -> dict[str, str]:
    """Pages the writer may use: a local URL in Scott's words first, config `capture_pages` {name: url}, the AI Lab
    itself, then this project's own preview (last: a new project's preview is a blank page — 2026-11-25 live)."""
    out = {f"from your words {i + 1}": u.replace("localhost", "127.0.0.1") for i, u in enumerate(_URL.findall(words or ""))}
    out.update({str(k): str(v) for k, v in (run.cfg.get("capture_pages") or {}).items()
                if str(v).startswith("http://127.0.0.1")})
    port = int(run.cfg.get("port") or 8850)
    out.setdefault("the AI Lab (this app)", f"http://127.0.0.1:{port}/")
    out.setdefault("this project (preview)", f"http://127.0.0.1:{port}/preview/{run.project['id']}/")
    return out


_META = re.compile(r"(?:\b(?:a |an |the )?\d+[ -]?(?:second|sec|s)\b(?: video| screen)?(?: clip| recording)?(?: of)?"
                   r"|\b(?:clip|recording|screenshot|screen shot|shot|picture)s?(?: \d+)?(?: of)?\b"
                   r"|\b(?:on|in|from|using) (?:the )?(?:argus|test phone|phone|vm|test vm|browser|headless browser|desktop)\b"
                   r"|\b(?:page|step) \d+\b)", re.I)


def eyes_want(s: dict) -> str:
    """👁 asks about what's ON the screen. Step labels ("shot 3", "10 second clip", "on Argus") can't be seen in a
    frame, so they're stripped (2026-11-25 live: two correct frames called misses)."""
    t = _META.sub(" ", str(s.get("expect") or ""))
    return re.sub(r"\s{2,}", " ", t).strip(" ,.-") or ""


def _json(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
        return d if isinstance(d, dict) else None
    except ValueError:
        return None


def norm(steps, known: dict[str, str]) -> list[dict]:
    """Keep only what the C1 tools accept: known targets, local pages, bounded clips, ≤ 8 steps."""
    out = []
    for s in steps if isinstance(steps, list) else []:
        if not isinstance(s, dict):
            continue
        t = str(s.get("target") or "browser").lower()
        if t not in TARGETS:
            continue
        st = {"target": t, "label": str(s.get("label") or s.get("expect") or t)[:60],
              "expect": str(s.get("expect") or "")[:160]}
        url = str(s.get("url") or "")
        app = str(s.get("app") or "")
        if t == "argus" and re.match(r"^[A-Za-z]\w*(\.[A-Za-z]\w*)+$", app):   # 🧭 C4: an installed app on the test phone
            st["app"] = app
        elif t in ("argus", "browser"):
            if not url.startswith(("http://127.0.0.1", "http://localhost")):
                url = next(iter(known.values()), "")
            st["url"] = url
        if t == "browser":
            st["viewport"] = "desktop" if str(s.get("viewport")) == "desktop" else "phone"
            st["theme"] = "light" if str(s.get("theme")) == "light" else "dark"
        do = [d for d in (s.get("do") or []) if isinstance(d, dict)][:10]
        if do:
            st["do"] = do
        rec = s.get("record")
        try:
            rec = int(rec) if rec not in (None, False, "", True) else 0
        except (TypeError, ValueError):
            rec = 0
        if rec:
            st["record"] = max(3, min(rec, 180))
        else:
            st["shot"] = True
        cap = " ".join(str(s.get("caption") or "").split())[:60]
        if cap:
            st["caption"] = cap
        if t == "desktop":
            if s.get("window"):
                st["window"] = " ".join(str(s["window"]).split())[:80]
            for k in ("window_id", "box", "display"):
                if s.get(k):
                    st[k] = s[k]
            st["sound"] = bool(s.get("sound"))
        out.append(st)
    return out[:MAX_STEPS]


REEL_WORDS = re.compile(r"\b(reel|montage|showcase|highlight|put (?:it|them|this|these) together|assemble|stitch|"
                        r"one video|portfolio (?:video|piece|content|media)|content for my portfolio)\b", re.I)


def norm_reel(d, words: str, n_steps: int) -> dict | None:
    """The reel part of a plan: what the writer sent, else a plain one when Scott's words ask for one."""
    d = d if isinstance(d, dict) else None
    if d is None and not (REEL_WORDS.search(words or "") and n_steps):
        return None
    d = d or {}
    out = {"title": " ".join(str(d.get("title") or "").split())[:60],
           "shape": "9:16" if str(d.get("shape")) == "9:16" else "16:9"}
    card = " ".join(str(d.get("card") or "").split())[:600]
    if card:
        out["card"] = card
    return out


def reel_line(r: dict) -> str:
    return (f"🎞 then one reel — “{r['title'] or 'no title card'}” · {r['shape']}"
            + (" · 🎨 a made opening picture" if r.get("card") else "") + " · ✋ asks before the portfolio inbox")


def line(s: dict) -> str:
    what = f"🎥 record {s['record']} s" if s.get("record") else "📸 shot"
    where = s.get("url", "").split("127.0.0.1", 1)[-1] if s.get("url") else ""
    taps = f" · {len(s['do'])} tap/scroll" if s.get("do") else ""
    return f"{ICON[s['target']]} {s['label']} — {s['target']}{(' ' + where) if where else ''}{taps} · {what}"


def make_plan(run, words: str, change: str = "", old: list[dict] | None = None) -> tuple[list[dict], str]:
    known = pages(run, f"{words} {change}")
    user = (f"Scott's words: {words}\n\nPages on this computer:\n" + "\n".join(f"- {k}: {v}" for k, v in known.items()))
    if old:
        user += f"\n\nThe plan so far:\n{json.dumps({'steps': old})}\nScott wants this changed: {change}\nSend the whole new plan."
    text, who = makers.write(run, PLAN_SYS, user, 1200, "Planning the shots", "lab-capture",
                             craft="capture")
    d = _json(text) or {}
    steps = norm(d.get("steps"), known)
    if steps:
        run.capture_reel = norm_reel(d.get("reel"), f"{words} {change}", len(steps))
        return steps, who
    if old:
        return old, f"kept the old plan ({who})"
    run.capture_reel = norm_reel(None, words, 1)
    # writer failed: one phone shot of the first known page — still zero manual steps
    return norm([{"target": "browser", "viewport": "phone", "shot": True, "label": "the page", "expect": words[:120]}],
                known), f"a simple plan ({who})"


# ---------------------------------------------------------------- run one step

def _args(run, s: dict, n: int, retry: bool) -> dict:
    a = {"target": s["target"], "project": run.project["id"], "what": s.get("label", "")}
    for k in ("url", "app", "viewport", "theme", "window", "window_id", "box", "display", "sound"):
        if k in s:
            a[k] = s[k]
    steps = [dict(d) for d in s.get("do") or []]
    if s["target"] in ("argus", "desktop") and s.get("record") and steps:  # ✨ C3: phone taps/scrolls play WHILE recording → a click
        a["during"] = steps                                   # track Polish can zoom on (browser clicks already do)
        steps = []
    if retry and s["target"] == "desktop":        # 🖥 never replay keys/typing on his real desktop — just look again
        steps = []
        a.pop("during", None)
    elif retry:                                   # the one fix: give the page longer, start from the top
        steps = [{"wait": 2.5}] + [{**d, "wait": max(float(d.get("wait", 0.8)), 1.5)} for d in steps]
        if s["target"] == "browser":
            steps = [{"scroll": -5000, "wait": 0.5}] + steps
    if steps:
        a["steps"] = steps
    if s.get("record"):
        a["seconds"] = s["record"]
    return a


def capture(run, s: dict, n: int, total: int, retry: bool = False) -> dict:
    """One capture through Hermes. → job result {path, thumb, …} or {"error", "fix", "code"}."""
    tool = "capture_clip_start" if s.get("record") else "capture_shot"
    try:
        start = run.lab.mcp.call(tool, _args(run, s, n, retry))
    except HermesRefused as e:
        return {"error": e.message, "fix": e.fix, "code": e.code}
    except HttpError as e:
        return {"error": f"Hermes didn't answer: {e.body}", "fix": "Check hermes-mcp is running, then try again."}
    t0, drops = time.time(), 0
    while True:
        run._check_stop()
        try:
            res = run.lab.mcp.call("job_wait", {"key": start["key"], "max_s": JOB_WAIT_S})
        except HermesRefused as e:
            return {"error": e.message, "fix": e.fix, "code": e.code}
        except HttpError as e:                    # the job keeps running in Hermes — a dropped answer is asked again
            drops += 1
            if drops > 3:
                return {"error": f"Hermes stopped answering: {e.body}", "fix": "Check hermes-mcp is running, then try again."}
            picture.stage(run, "🔌", f"{n}/{total} · Hermes connection dropped — asking again")
            time.sleep(2.0)
            continue
        if res.get("finished") or res.get("state") in ("done", "failed", "cancelled"):
            break
        phase = (res.get("detail") or {}).get("phase") or "working"
        picture.stage(run, ICON[s["target"]], f"{n}/{total} · {phase} — {int(time.time() - t0)} s")
        if time.time() - t0 > START_WAIT_S + int(s.get("record") or 0):   # the Lab may be starting the phone / VM itself
            try:
                run.lab.mcp.call("job_cancel", {"key": start["key"]})
            except HermesRefused:
                pass
            return {"error": "Nothing came back after 13 minutes.", "fix": "Check the target is running, then try again."}
    if res.get("state") != "done":
        err = res.get("error") or {}
        return {"error": err.get("message") or "The capture didn't finish.", "fix": err.get("fix", ""), "code": err.get("code", "")}
    return res.get("result") or {}


def _into_project(run, res: dict, n: int, s: dict) -> dict:
    """Copy into the project (captures/ — the Keep loop sees it) + the poster frame."""
    src = Path(res["path"])
    rel = picture.claim(run.root, f"captures/{makers.stamp()}-{n}-{makers.slug(s.get('label', ''), 30, 'capture')}{src.suffix}")
    shutil.copy2(src, run.root / rel)
    item = {"path": rel, "target": s["target"], "kind": "clip" if s.get("record") else "shot", "w": res.get("w"),
            "h": res.get("h"), "hermes": res.get("path"), "library": res.get("library", ""), "usd": 0.0,
            "prompt": s.get("expect") or s.get("label", ""), "caption": s.get("caption") or s.get("label", "")}
    if res.get("thumb") and Path(res["thumb"]).is_file():
        prel = rel.rsplit(".", 1)[0] + ".poster.jpg"
        shutil.copy2(res["thumb"], run.root / prel)
        item["poster"] = prel
    return item


def look(run, item: dict, s: dict) -> dict:
    """👁 does the frame show what the step expects? (and isn't a sign-in or error page)."""
    p = run.root / item["path"]
    raw = eyes.frame(p) if item["kind"] == "clip" else p.read_bytes()
    pts = [{"q": "Is this a sign-in page, an error page, or a blank screen?", "what": "not a sign-in / error / blank screen",
            "kind": "screen", "want": False}]
    want = eyes_want(s)
    if want:
        pts.insert(0, {"q": f"Does this screen show {want}?", "what": want, "kind": "subject", "want": True})
    e = eyes.ask(run, raw, pts, s.get("label", "the capture"))
    if not e.get("error"):
        e["low"] = e.get("score") is not None and e["score"] < 100 and bool(e.get("missing"))
    return e


# ---------------------------------------------------------------- the run

def _desktop_ok(run, steps: list[dict]) -> list[dict]:
    desk = [s for s in steps if s["target"] == "desktop"]
    if not desk:
        return steps
    what = "; ".join(f"{s['label']} ({'window “' + s['window'] + '”' if s.get('window') else 'window ' + str(s['window_id']) if s.get('window_id') else 'box' if s.get('box') else 'screen'}"
                     f"{', the Lab will ' + ' → '.join(next(iter(d)) for d in s['do']) if s.get('do') else ''}"
                     f", {str(s['record']) + ' s clip' if s.get('record') else 'one picture'}, sound {'on' if s.get('sound') else 'off'})"
                     for s in desk)
    ch = makers.ask(run, "capture-desktop", [{
        "q": f"✋ {len(desk)} step{'s' if len(desk) > 1 else ''} film{' and work' if any(s.get('do') for s in desk) else ''} your real desktop: {what}. Mic stays off.",
        # ⭐ follows Scott's own words (2026-11-26 live walk: his "record my desktop window…" test was skipped by the ⭐):
        # he named the desktop → ⭐ go on (his ✋ in Hermes is still the real gate); otherwise ⭐ skip.
        "choices": ["Skip the desktop steps", "I'll tap ✋ Allow in Hermes Needs You — go on"],
        "best": 1 if re.search(r"\b(desktop|window|my screen)\b", str(getattr(run, "task", "") or ""), re.I) else 0,
        "why": "test surfaces need no OK; the desktop needs your ✋ in Hermes (one tap, 2 h)"}], always=True)
    ans = " ".join(ch.values()).lower()
    if "skip" in ans:
        run._record({"action": "capture", "why": "✋ desktop steps skipped", "result": {"skipped": len(desk)}, "usd": 0.0})
        return [s for s in steps if s["target"] != "desktop"]
    return steps


def _on_fail(run, s: dict, n: int, why: str, can_keep: bool = True) -> str:
    choices = ["Skip this step", "Keep it anyway", "Stop here"] if can_keep else ["Skip this step", "Stop here"]
    ch = makers.ask(run, f"capture-fail-{n}", [{"q": f"Step {n} ({s['label']}) didn't come out right: {why[:160]}",
                                               "choices": choices, "best": 0,
                                               "why": "the rest of the plan still runs"}], always=True)
    a = " ".join(ch.values()).lower()
    return "keep" if "keep" in a else "stop" if "stop" in a else "skip"


def _resumed(run) -> tuple[list[dict] | None, set[int]]:
    """After a Lab restart the run replays from the top: the agreed plan and the steps already captured come back
    from the run's own record (2026-11-25 live: a restart mid-run re-planned and lost Scott's plan change)."""
    plan, done = None, set()
    for st in run.steps:
        res = st.get("result") if isinstance(st.get("result"), dict) else {}
        if st.get("action") == "capture" and str(st.get("why", "")).startswith("🗺") and isinstance(res.get("steps"), list):
            plan, done = res["steps"], set()
            run.capture_reel = res.get("reel") if isinstance(res.get("reel"), dict) else None
        elif plan is not None and isinstance(res.get("step"), int) and (
                st.get("action") in ("picture", "video") or res.get("skipped") or res.get("error")):
            done.add(res["step"])
    return plan, done


def _stale(run) -> tuple[int, str]:
    """An answer Scott gave to a card the restart caught: (step it was about, keep|skip|stop) — never a plan change."""
    if not getattr(run, "_answered", None) or not run._answered.is_set():
        return 0, ""
    a = str(getattr(run, "_answer", "") or "").lower()
    run._answered.clear()
    q = json.dumps(getattr(run, "question", None) or {}, ensure_ascii=False)   # the card the restart caught
    run.question = None
    m = re.search(r"Step (\d+)", q)
    return (int(m.group(1)) if m else 0), ("keep" if "keep" in a else "stop" if "stop" in a else "skip" if "skip" in a else "")


def run(run) -> None:
    if not run.connected or not getattr(run.lab, "mcp", None):
        run.state, run.why = "failed", "🎥 Captures run through Hermes — switch the Lab to connected mode."
        return
    words = picture.picture_words(run.task).strip()
    run.cap_usd = max(run.cap_usd, 0.10)
    old, done = _resumed(run)
    sn, sa = _stale(run)
    if old:
        steps = old
        if sa == "stop":
            run.state, run.why = "done", "🎥 Stopped where you said — what was captured is in captures/."
            return
        if sa == "skip" and sn:
            done.add(sn)                                   # "keep" → that step is captured again (its file wasn't kept)
        picture.stage(run, "🔄", f"Carrying on after a Lab restart — {len(done)} of {len(steps)} steps already done")
        run._record({"action": "capture", "why": "🔄 resumed the agreed shot plan", "result": {"done": sorted(done)},
                     "usd": 0.0})
        _loop(run, steps, words, done)
        return
    steps, who = make_plan(run, words)
    for i in range(MAX_REPLANS + 1):
        picture.stage(run, "🗺", "Your shot plan")
        run.question = {"kind": "plan", "title": "🎥 Shot plan", "go": "▶ Start ⭐", "text": "Here is the shot plan. Start?",
                        "choices": ["▶ Start", "✏️ Change it"],
                        "plan": [line(s) for s in steps] + ([reel_line(run.capture_reel)] if getattr(run, "capture_reel", None) else [])}
        ans = run._wait()
        if re.sub(r"[^a-z]", "", ans.lower()).startswith(("go", "start")):
            break
        if i == MAX_REPLANS:
            run.state, run.why = "failed", "🎥 No plan agreed after 3 changes — type the shots you want in your own words and start again."
            return
        steps, who = make_plan(run, words, ans, steps)
    run._record({"action": "capture", "why": f"🗺 shot plan ({makers.short(who)})", "result": {"steps": steps, "reel": getattr(run, "capture_reel", None)}, "usd": 0.0})
    steps = _desktop_ok(run, steps)
    if not steps:
        run.state, run.why = "done", "🎥 Nothing to capture (desktop steps skipped)."
        return
    _loop(run, steps, words, set())


def _loop(run, steps: list[dict], words: str, done: set[int]) -> None:
    got, failed, tips = [], 0, []
    got += [{"kind": "shot" if st.get("action") == "picture" else "clip"} for st in run.steps
            if st.get("action") in ("picture", "video") and (st.get("result") or {}).get("step") in done]
    for n, s in enumerate(steps, 1):
        if n in done:
            continue
        run._check_stop()
        res = capture(run, s, n, len(steps))
        e, item = {}, None
        for attempt in (1, 2):
            if res.get("error"):
                break
            item = _into_project(run, res, n, s)
            e = look(run, item, s)
            eyes.record(run, item["path"], e)
            if e.get("error") or not e.get("low") or attempt == 2:
                break
            tips.append(f"{s['target']}: '{s.get('label')}' needed a longer wait / start at the top")
            picture.stage(run, "🔁", f"{n}/{len(steps)} · trying once more with a longer wait")
            (run.root / item["path"]).unlink(missing_ok=True)
            res = capture(run, s, n, len(steps), retry=True)
        if res.get("error"):
            why = res["error"] + (f" 👉 {res['fix']}" if res.get("fix") else "")
            run._record({"action": "capture", "why": f"{ICON[s['target']]} {s['label']}", "result": {"error": why, "step": n},
                         "usd": 0.0})
            failed += 1
            # a refusal / target not running already says what to do — no question; the next step may work
            if res.get("code") not in HARD and n < len(steps) and _on_fail(run, s, n, why, can_keep=False) == "stop":
                break
            continue
        if e.get("low") and _on_fail(run, s, n, "👁 missing: " + ", ".join(e.get("missing") or [])) != "keep":
            (run.root / item["path"]).unlink(missing_ok=True)
            run._record({"action": "capture", "why": f"⏭ {s['label']}", "result": {"skipped": True, "step": n}, "usd": 0.0})
            failed += 1
            continue
        if res.get("private"):             # 🙈 a keep-private word is on this screen (Hermes read the phone's own text)
            item["private"] = list(res["private"])
            ch = makers.ask(run, f"capture-private-{n}", [{
                "q": f"🙈 Step {n} ({s['label']}) shows a keep-private word: {', '.join(item['private'])}. "
                     "It stays in captures/ either way.",
                "choices": ["Keep it out of the reel", "Use it in the reel anyway"], "best": 0,
                "why": "the portfolio inbox refuses it in both cases — capture another screen for the site"}], always=True)
            item["private_ok"] = "anyway" in " ".join(ch.values()).lower()
        item["eyes"] = {k: e.get(k) for k in ("score", "missing", "caption")} if not e.get("error") else {}
        (run.pictures if item["kind"] == "shot" else run.videos).append(item)
        got.append(item)
        run._record({"action": "picture" if item["kind"] == "shot" else "video", "path": item["path"],
                     "why": f"{ICON[s['target']]} {s['label']}", "result": {**{k: v for k, v in item.items() if k != "prompt"}, "step": n},
                     "usd": 0.0})
        picture._craft_seen(run, "capture", e, s.get("expect") or words, compare=False)
    run.capture_tips = tips
    shots = sum(1 for g in got if g["kind"] == "shot")
    clips = len(got) - shots
    why = (f"🎥 {shots} shot{'s' if shots != 1 else ''} + {clips} clip{'s' if clips != 1 else ''} in captures/"
           + (f" · {failed} step{'s' if failed != 1 else ''} didn't make it" if failed else "")
           + " · also in Hermes's picture / Media library ($0, on gandalf).")
    reel = getattr(run, "capture_reel", None)
    pieces = [g for g in got if g.get("hermes") and (not g.get("private") or g.get("private_ok"))]
    left_out = sum(1 for g in got if g.get("private") and not g.get("private_ok"))
    if left_out:
        why += f" · 🙈 {left_out} private piece{'s' if left_out != 1 else ''} left out of the reel"
    if reel and pieces:                    # the run stays "running" while the reel is joined and ✋ is asked — live
        why += make_reel(run, pieces, reel)   # 2026-11-26: "done" was set first, so the Lab showed a finished run with no reel
    run.state = "done" if got else "failed"
    run.why = why
    picture.stage(run, "✅" if got else "⚠️", "Done" if got else "Nothing came out")


# ---------------------------------------------------------------- 🎞 the reel (content brief, M2)

def _job(run, start: dict, icon: str, label: str, max_s: int = 1200) -> dict:
    """Wait for one Hermes job → its result, or {"error", "fix"}."""
    t0 = time.time()
    while True:
        run._check_stop()
        try:
            res = run.lab.mcp.call("job_wait", {"key": start["key"], "max_s": JOB_WAIT_S})
        except HermesRefused as e:
            return {"error": e.message, "fix": e.fix}
        except HttpError:
            if time.time() - t0 > 60:
                return {"error": "Hermes stopped answering.", "fix": "Check hermes-mcp is running, then try again."}
            time.sleep(2.0)
            continue
        if res.get("finished") or res.get("state") in ("done", "failed", "cancelled"):
            break
        picture.stage(run, icon, f"{label} · {(res.get('detail') or {}).get('phase') or 'working'} — {int(time.time() - t0)} s")
        if time.time() - t0 > max_s:
            return {"error": "The reel didn't finish in 20 minutes.", "fix": "Try fewer pieces."}
    if res.get("state") != "done":
        err = res.get("error") or {}
        return {"error": err.get("message") or "It didn't finish.", "fix": err.get("fix", "")}
    return res.get("result") or {}


def make_reel(run, pieces: list[dict], reel: dict) -> str:
    """Join what was captured into one reel through Hermes. → a sentence for the run's last line."""
    args = {"items": [{"path": g["hermes"], "caption": g.get("caption", ""),
                       **({"allow_private": True} if g.get("private_ok") else {})} for g in pieces][:12],
            "title": reel.get("title", ""), "shape": reel.get("shape", "16:9"), "project": run.project["id"]}
    if reel.get("card"):                                     # 🎨 the Lab's own picture maker draws the opening picture
        picture.stage(run, "🎨", "Making the reel's opening picture")
        pic = makers.make_picture(run, reel["card"], reel.get("shape", "16:9"),
                                  f"captures/{makers.stamp()}-reel-card", "the reel's opening picture")
        raw = (run.root / pic["path"]).read_bytes() if pic.get("path") else b""
        if raw and len(raw) <= 8 * 1024 * 1024:
            args["card_b64"] = base64.b64encode(raw).decode()
        else:
            run._record({"action": "capture", "why": "🎨 opening picture didn't come out — plain title card instead",
                         "result": {"error": pic.get("error", "too big")}, "usd": 0.0})
    picture.stage(run, "🎞", f"Joining {len(args['items'])} piece{'s' if len(args['items']) != 1 else ''} into one reel")
    try:
        start = run.lab.mcp.call("capture_assemble", args)
    except HermesRefused as e:
        res = {"error": e.message, "fix": e.fix}
    except HttpError as e:
        res = {"error": f"Hermes didn't answer: {e.body}", "fix": "Check hermes-mcp is running, then try again."}
    else:
        res = _job(run, start, "🎞", "The reel")
    if res.get("error") or not res.get("path"):
        why = (res.get("error") or "no reel came back") + (f" 👉 {res['fix']}" if res.get("fix") else "")
        run._record({"action": "capture", "why": "🎞 the reel", "result": {"error": why}, "usd": 0.0})
        return f" · 🎞 the reel didn't come out: {why[:140]}"
    item = _into_project(run, res, 0, {"label": "reel", "target": "reel", "record": 1, "expect": reel.get("title", "")})
    item["target"] = "reel"
    run.videos.append(item)
    run._record({"action": "video", "path": item["path"], "why": "🎞 the reel",
                 "result": {k: v for k, v in item.items() if k != "prompt"}, "usd": 0.0})
    if any(g.get("private") for g in pieces):
        return " · 🎞 one reel made (captures/) — it holds a keep-private word, so it can't go to the portfolio inbox."
    ch = makers.ask(run, "capture-reel-use", [{
        "q": "🎞 The reel is in captures/. Send it to your portfolio inbox? (Nothing is published — Website Studio "
             "only swaps it in after your OK.)",
        "choices": ["Keep it here for now", "✋ Send it to the portfolio inbox"], "best": 0,
        "why": "look at it first; you can send it later from 🧭 Capture recipes"}], always=True)
    if "send" in " ".join(ch.values()).lower():
        try:
            r = run.lab.mcp.call("capture_use", {"path": res["path"], "shot": "reel"})
            run._record({"action": "capture", "why": "✋ reel → portfolio inbox", "result": {"inbox": r.get("inbox", "")},
                         "usd": 0.0})
            return " · 🎞 one reel made and sent to the portfolio inbox (not published)."
        except (HermesRefused, HttpError) as e:
            return f" · 🎞 one reel made; the inbox copy failed ({getattr(e, 'message', '') or 'Hermes did not answer'})."
    return " · 🎞 one reel made (captures/)."
