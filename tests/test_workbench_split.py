"""🧪 Lab upgrade U2 (2026-12-01): the workbench page links its own styles + code, served per load; order is the load order."""
from __future__ import annotations

import re
import urllib.request

from ailab import server
from tests._web import PARTS, WEB, served
from tests.test_server import Srv


def test_page_links_every_part_in_order():
    html = (WEB / "index.html").read_text()
    links = re.findall(r'(?:src|href)="/(wb-[a-z]+\.js|workbench\.css)"', html)
    assert links == list(PARTS[1:])
    assert "<style>" not in html and len(html) < 20_000                  # markup only — the 471 KB page is gone
    assert {"/" + p for p in PARTS[1:]} == set(server.WB_FILES)


def test_boot_runs_last():
    """Nothing at load time may call code from a later file — render()/boot live in the last part."""
    last = (WEB / "wb-library.js").read_text()
    assert re.search(r"^function render\(", last, re.M)


class Route(Srv):
    def test_parts_are_served_fresh(self):
        for p in PARTS[1:]:
            with urllib.request.urlopen(self.base + "/" + p, timeout=5) as r:
                assert r.status == 200 and r.headers["Cache-Control"] == "no-store"
                assert ("css" if p.endswith(".css") else "javascript") in r.headers["Content-Type"]
        html, _ = served(self.base)
        assert "function render(" in html and "--hdrh" in html


def test_top_bar_tiers():
    """U2.3: words beside the 13 top-bar icons need ~1870px — words from 1900px, icons only from 1300px, ⋯ menu below."""
    css = (WEB / "workbench.css").read_text()
    assert "@media (width >= 1900px) { header .ib[data-lb] {" in css
    assert "@media (width < 1300px) {" in css and "max-width: 1299px" not in css   # range form — a zoomed page can be 1299.4px wide
