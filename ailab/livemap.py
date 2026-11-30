"""🪟 Hermes in the Lab (2026-11-30, OUTLINE_2026-11-30_hermes-in-lab) — the page map, its pictures, and a picture of one spot.

  * map(app)       — every page of a Show & change app, grouped the way the app groups them. Hermes: its own
                     web/tool_catalog.json (card, icon, name, what it does); pages the catalog doesn't list go in "Other pages".
  * Shots          — one background job that opens each page through the NOW look-through port in a headless browser and
                     keeps a small JPEG per page (config home/live/thumbs/<app>/). Looks only: GET, nothing clicked.
  * area_shot(...) — a picture of the one spot Scott pointed at (a little margin around it), for the Guided chat.
Nothing here writes the app's folder.
"""
from __future__ import annotations

import base64
import json
import re
import threading
import time
from pathlib import Path

from . import config, livepage

THUMB_W, THUMB_H = 1280, 800
SHOT_TIMEOUT_MS = 15_000
NAME_RX = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


def thumbs_dir(app: str) -> Path:
    return config.home() / "live" / "thumbs" / app


def _catalog(app: dict) -> dict:
    f = app["webdir"] / "tool_catalog.json"
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


CARD_NAMES = {"media": "🎬 Media", "documents": "📄 Documents", "drive": "🗂 Drive", "gaming": "🎮 Gaming",
              "harvest": "🌾 Web Harvest", "imagestudio": "🖼 Image Studio", "publishing": "📣 Publishing",
              "addon": "🧩 Add-ons", "apple": "🍎 Apple", "linux": "🐧 Linux", "windows": "🪟 Windows",
              "quickconvert": "🔁 Convert"}


def page_map(app: dict) -> dict:
    """{groups: [{id, name, pages: [{path, file, title, icon, name, what, thumb}]}]} — every .html page appears once."""
    pages = livepage.pages(app)
    by_file = {p["file"]: p for p in pages}
    cat = _catalog(app)
    seen, groups, order = set(), {}, []
    tdir = thumbs_dir(app["name"])

    def thumb(file: str) -> str:
        f = tdir / (Path(file).stem + ".jpg")
        return f"{int(f.stat().st_mtime)}" if f.is_file() else ""

    for t in cat.get("tools") or []:
        if not isinstance(t, dict):
            continue
        url = str(t.get("url") or "")
        stem = url.split("#", 1)[0].split("?", 1)[0].strip("/").split("/")[0]
        file = (stem or "index") + ".html"
        if file not in by_file or file in seen:
            continue
        seen.add(file)
        g = str(t.get("card") or "other")
        if g not in groups:
            groups[g] = {"id": g, "name": CARD_NAMES.get(g, g.title()), "pages": []}
            order.append(g)
        p = by_file[file]
        groups[g]["pages"].append({**p, "icon": str(t.get("ic") or ""), "name": str(t.get("nm") or p["title"]),
                                   "what": str(t.get("ds") or ""), "thumb": thumb(file)})
    rest = [p for p in pages if p["file"] not in seen]
    if rest:
        home = [p for p in rest if p["file"] == "index.html"]
        if home:
            groups["home"] = {"id": "home", "name": "🏠 Home", "pages": [{**home[0], "icon": "🏠", "name": "Home",
                                                                         "what": "The Hermes home screen", "thumb": thumb("index.html")}]}
            order.insert(0, "home")
        notes = cat.get("pages_not_tools") if isinstance(cat.get("pages_not_tools"), dict) else {}
        other = [{**p, "icon": "📄", "name": p["title"], "what": str(notes.get(Path(p["file"]).stem) or "")[:140],
                  "thumb": thumb(p["file"])} for p in rest if p["file"] != "index.html"]
        if other:
            groups["other"] = {"id": "other", "name": "📄 Other pages", "pages": other}
            order.append("other")
    return {"app": app["name"], "groups": [groups[g] for g in order], "count": len(pages)}


def thumb_file(app: str, file: str) -> Path | None:
    if not NAME_RX.fullmatch(app or "") or not re.fullmatch(r"[A-Za-z0-9_.-]{1,120}\.html", file or ""):
        return None
    f = thumbs_dir(app) / (Path(file).stem + ".jpg")
    return f if f.is_file() else None


def _browser(cfg: dict):
    from playwright.sync_api import sync_playwright  # noqa: PLC0415
    from . import robotcheck  # noqa: PLC0415
    exe = robotcheck.browser_path(cfg)
    pw = sync_playwright().start()
    b = pw.chromium.launch(headless=True, **({"executable_path": exe} if exe else {}))
    return pw, b


class Shots:
    """One picture job at a time. status() is what the map's 📸 button shows."""

    def __init__(self, cfg: dict):
        self.cfg, self.lock = cfg, threading.Lock()
        self.state = {"running": False, "done": 0, "total": 0, "app": "", "error": "", "signin": 0, "finished": 0}

    def status(self) -> dict:
        return dict(self.state)

    def start(self, app: dict, base: str) -> dict:
        with self.lock:
            if self.state["running"]:
                return self.status()
            pages = livepage.pages(app)
            self.state = {"running": True, "done": 0, "total": len(pages), "app": app["name"], "error": "", "signin": 0, "finished": 0}
        threading.Thread(target=self._run, args=(app, base, pages), daemon=True, name="live-shots").start()
        return self.status()

    def _run(self, app: dict, base: str, pages: list[dict]) -> None:
        out = thumbs_dir(app["name"])
        out.mkdir(parents=True, exist_ok=True)
        pw = b = None
        try:
            pw, b = _browser(self.cfg)
            ctx = b.new_context(viewport={"width": THUMB_W, "height": THUMB_H})
            for p in pages:
                page = ctx.new_page()
                try:
                    page.goto(base + p["path"], wait_until="load", timeout=SHOT_TIMEOUT_MS)
                    page.wait_for_timeout(900)
                    if page.query_selector("input[type=password]"):
                        self.state["signin"] += 1
                    tmp = out / (Path(p["file"]).stem + ".tmp.jpg")
                    page.screenshot(path=str(tmp), type="jpeg", quality=55, full_page=False)
                    tmp.replace(out / (Path(p["file"]).stem + ".jpg"))
                except Exception:                                   # noqa: BLE001 — one bad page never stops the rest
                    pass
                finally:
                    page.close()
                    self.state["done"] += 1
        except ImportError:
            self.state["error"] = "Pictures need Playwright. On gandalf: pip install --user playwright"
        except Exception as e:                                       # noqa: BLE001
            self.state["error"] = str(e).splitlines()[0][:200]
        finally:
            try:
                if b:
                    b.close()
                if pw:
                    pw.stop()
            except Exception:                                        # noqa: BLE001
                pass
            self.state["running"], self.state["finished"] = False, int(time.time())


def area_shot(cfg: dict, url: str, selector: str) -> dict:
    """PNG (base64) of the spot Scott pointed at, with a 24 px margin, from the NOW page. {ok, b64} or {ok: False, why}."""
    if not selector or len(selector) > 600:
        return {"ok": False, "why": "no spot picked"}
    pw = b = None
    try:
        pw, b = _browser(cfg)
        ctx = b.new_context(viewport={"width": THUMB_W, "height": 900})
        page = ctx.new_page()
        page.goto(url, wait_until="load", timeout=SHOT_TIMEOUT_MS)
        page.wait_for_timeout(900)
        el = page.query_selector(selector)
        if not el:
            return {"ok": False, "why": "the spot isn't on the page the robot opened (it may need a tap to show)"}
        el.scroll_into_view_if_needed(timeout=3000)
        box = el.bounding_box()
        if not box or not box["width"] or not box["height"]:
            return {"ok": False, "why": "the spot is hidden"}
        m = 24
        clip = {"x": max(0, box["x"] - m), "y": max(0, box["y"] - m),
                "width": min(THUMB_W, box["width"] + 2 * m), "height": min(1600, box["height"] + 2 * m)}
        png = page.screenshot(type="png", clip=clip)
        return {"ok": True, "b64": base64.b64encode(png).decode()}
    except ImportError:
        return {"ok": False, "why": "the picture needs Playwright (pip install --user playwright)"}
    except Exception as e:                                           # noqa: BLE001
        return {"ok": False, "why": str(e).splitlines()[0][:200]}
    finally:
        try:
            if b:
                b.close()
            if pw:
                pw.stop()
        except Exception:                                            # noqa: BLE001
            pass
