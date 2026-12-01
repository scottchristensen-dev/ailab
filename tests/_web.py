"""🧪 Lab upgrade U2 (2026-12-01): the workbench is index.html + workbench.css + wb-*.js. Tests that look for page text read it all here."""
from __future__ import annotations

from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
PARTS = ("index.html", "workbench.css", "wb-core.js", "wb-bench.js", "wb-agent.js", "wb-library.js")


def workbench() -> str:
    """The whole workbench as one text — markup, styles, then code in load order."""
    page = (WEB / "index.html").read_text(encoding="utf-8")
    return "\n".join([page] + [(WEB / p).read_text(encoding="utf-8") for p in PARTS[1:] if f'"/{p}"' in page])   # only the parts it links


def served(base: str, path: str = "/workbench") -> tuple[str, dict]:
    """The workbench as the Lab serves it: the page plus every /workbench.css and /wb-*.js it links (each must be 200)."""
    import re
    import urllib.request
    with urllib.request.urlopen(base + path, timeout=5) as r:
        html, hdrs = r.read().decode(), r.headers
    for part in re.findall(r'(?:src|href)="(/(?:wb-[a-z]+\.js|workbench\.css))"', html):
        with urllib.request.urlopen(base + part, timeout=5) as r:
            assert r.status == 200, part
            html += "\n" + r.read().decode()
    return html, hdrs
