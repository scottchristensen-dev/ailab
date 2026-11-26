"""📸 Lab chat pictures (2026-11-26): one phone-size picture of a Lab page, before and after a chat message."""
from __future__ import annotations

import re
from pathlib import Path

from . import robotcheck

PHONE = {"width": 412, "height": 915}
TIMEOUT_MS = 15_000


def take(url: str, out: Path, cfg: dict | None = None) -> bool:
    if not re.match(r"^http://127\.0\.0\.1:\d+/", url):
        return False
    try:
        from playwright.sync_api import sync_playwright  # noqa: PLC0415
    except ImportError:
        return False
    out.parent.mkdir(parents=True, exist_ok=True)
    exe = robotcheck.browser_path(cfg)
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, **({"executable_path": exe} if exe else {}))
        try:
            ctx = b.new_context(viewport=PHONE, device_scale_factor=1, java_script_enabled=True)
            ctx.route("**/*", lambda r: r.continue_() if re.match(r"^https?://127\.0\.0\.1[:/]", r.request.url) else r.abort())
            page = ctx.new_page()
            page.goto(url, wait_until="load", timeout=TIMEOUT_MS)
            page.wait_for_timeout(1200)
            page.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": PHONE["width"], "height": 1400}, full_page=True)
        finally:
            b.close()
    return out.is_file()
