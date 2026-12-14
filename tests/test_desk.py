"""🖥 Desk (Switchboard M5, 2026-12-05, D7): the Claude-Desktop-style Lab screen — served, linked, every tool behind ☰."""
from __future__ import annotations

import re
import threading
import urllib.request
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
HTML = (WEB / "desk.html").read_text(encoding="utf-8")
JS = (WEB / "desk.js").read_text(encoding="utf-8")


def test_shell_parts():
    for part in ('id="tools"', 'id="drawer"', 'id="thread"', 'id="now"', 'id="side" hidden', 'id="box"', 'id="m-build"', 'id="m-make"',
                 'id="privacy"', 'id="spend"', 'id="theme"', "/chat-sidebar.js", "/desk.js", "/lab-look.css"):
        assert part in HTML, part


def test_17pt_floor_and_both_themes():
    assert "font-size: 17px" in HTML
    assert '[data-theme="dark"]' in HTML and '[data-theme="light"]' in HTML and "ailab.theme" in HTML + JS
    sizes = [float(x) for x in re.findall(r"font-size:\s*([\d.]+)rem", HTML)]
    assert sizes and min(sizes) >= 1.0                                   # nothing under the 17 px body floor


def test_no_new_colours():
    """Colours only from the Lab palette block (same vars as Guided) — no stray hex elsewhere in the page CSS."""
    css = HTML.split("<style>", 1)[1].split("</style>", 1)[0]
    rest = re.sub(r'\[data-theme="(dark|light)"\]\s*\{[^}]*\}', "", css)
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", rest)


def test_drawer_keeps_every_tool_and_override():
    for tool in ("Focus", "Survey", "Threads", "Work tabs", "Marks", "Terminal mode", "Show me", "Stage", "Workbench", "Make box",
                 "Loop", "Craft Book", "Improve", "Projects", "Show & change", "Attach files", "Build prompt"):
        assert tool in JS, tool
    for pin in ("Tier for this chat", "Personality card", "Privacy for this chat", "Lab roster", "Make box pickers", "Ladder pins"):
        assert pin in JS, pin
    for page in ("'/workbench'", "'/make'", "'/loop'", "'/craft'", "'/improve'", "'/projects'", "'/live'", "/guided?chat="):
        assert page in JS, page


def test_switchboard_bits_carried():
    for bit in ("'handoff'", "'handoff/back'", "'handoff/auto'", "✋ Send to uncensored", "↩ Back", "'privacy'", "sp.cap", "m.model"):
        assert bit in JS, bit
    assert "lane: 'open'" in JS                                        # button handoff only; auto stays the engine's job


def test_modes_and_questions():
    assert "build:" in JS and "make:" in JS and "mode() === 'build' && r" not in JS   # 2026-12-07: plan meter + 🚀 in both modes
    assert "async function goBuild" in JS and "api('POST', 'build'" in JS and "onTap = goBuild" in JS   # 🚀 starts it here
    assert "o.rec" in JS and "⭐" in JS and "String(o.n)" in JS                     # numbered, ⭐ recommended


def test_side_panel_only_when_open():
    assert 'id="side" hidden' in HTML and "function openSide" in JS and "function closeSide" in JS
    assert "sandbox', ''" in JS                                          # mockups: no scripts, no same-origin


def test_served(tmp_path, monkeypatch):
    from ailab import config, server
    monkeypatch.setenv("AILAB_HOME", str(tmp_path / "home"))
    app = server.App(config.load({}), lab=object())
    srv = server.make_server(app, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        for path, kind in (("/desk", "text/html"), ("/desk.js", "javascript"), ("/guided", "text/html"), ("/make", "text/html"),
                           ("/loop", "text/html"), ("/craft", "text/html"), ("/projects", "text/html"), ("/live", "text/html")):
            with op.open(base + path, timeout=5) as r:                   # old pages stay reachable (nothing retired)
                assert r.status == 200 and kind in r.headers["Content-Type"], path
    finally:
        srv.shutdown()
        srv.server_close()


def test_header_targets_44px_wide():
    """Argus 2026-12-05: 🔨/🎨 were 41 px wide at 393 px — every header control is at least 44 × 44."""
    css = (WEB / "desk.html").read_text()
    rule = re.search(r"\.modes button \{([^}]*)\}", css).group(1)
    assert "min-width: 44px" in rule and "min-height: 44px" in rule


def test_build_prompt_choice_card():
    """✅ 2026-12-07: a saved build prompt offers 🚀 Build with it or ✨ Rewrite it first; a ⛔ stop offers Try again."""
    assert "🚀 Build with this prompt" in JS and "✨ Rewrite it better first" in JS and "🚀 Try again" in JS
    assert "api('POST', 'buildprompt/better'" in JS and "m === lastBp && !chat.busy && !builtAfter" in JS


def test_builds_library_wired():
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1] / "ailab"
    from ailab import guided as GD
    assert "builds" in GD.GETS and {"build/next", "writer"} <= GD.POSTS
    assert '"/builds"' in (root / "server.py").read_text()
    page = (root / "web" / "builds.html").read_text()
    assert "/api/guided/" in page and "build/next" in page and "data-theme" in page
    assert "'/builds'" in (root / "web" / "desk.js").read_text()


def test_side_panel_tucks_away_and_comes_back():
    """🖼 2026-12-14: ▾ puts the preview away without losing it; a 🖼 tab brings it back; on a phone, tapping the message
    box tucks it; a live refresh (build progress, Owed) never pops a tucked panel back open."""
    assert 'id="sidetuck"' in HTML and 'id="sidetab" type="button" hidden' in HTML and "min-height: 44px" in HTML
    for part in ("function tuckSide()", "function showSide()", "$('sidetuck').onclick = tuckSide",
                 "$('box').addEventListener('focus', () => { if (innerWidth < 900) tuckSide(); })", "stayTucked"):
        assert part in JS, part


def test_reading_and_scrolling_2026_12_14():
    """📜 Scott: "the ability to read and scroll needs usability improvements" — bottom gap follows the real footer,
    ⬇ Newest when scrolled up, ⬆ Top of long replies, HTML in a reply opens as 👁 Preview, the ✨ card never squeezes the box."""
    assert 'id="jump"' in HTML and "var(--fh" in HTML and "padding: 0 12px 210px" not in HTML
    for part in ("function fitFooter()", "function jumpShow()", "⬆ Top of this reply", "HTML_RX", "👁 Preview", "🧩 Code"):
        assert part in JS, part
    imp = (WEB / "improve.js").read_text(encoding="utf-8")
    assert "row.before(c)" in imp and "max-height: 55vh" in imp and "text-decoration-color" in imp
