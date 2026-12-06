"""Front door: / = 🖥 Desk (Switchboard, 2026-12-05) · /home = the ✦ one box (Lab upgrade U1) · /workbench = the old page."""
from __future__ import annotations

import re
import urllib.request
from pathlib import Path

from tests.test_server import Srv
from tests._web import workbench

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
HOME = (WEB / "home.html").read_text()


class Routes(Srv):
    def page(self, path):
        with urllib.request.urlopen(self.base + path, timeout=5) as r:
            return r.read().decode()

    def test_root_is_the_desk_and_home_keeps_the_one_box(self):
        self.assertIn('src="/desk.js', self.page("/"))
        self.assertIn("What are we making?", self.page("/home"))

    def test_workbench_and_old_links(self):
        for path in ("/workbench", "/index.html", "/?p=hello"):
            self.assertIn('id="projsel"', self.page(path), path)

    def test_make_page_untouched(self):
        self.assertIn("One Box", self.page("/make"))


def test_six_chips_one_box():
    assert re.findall(r'class="chip" data-k="(\w+)"', HOME) == ["picture", "video", "app", "game", "story", "ask"]
    assert HOME.count("<textarea") == 1


def test_old_hash_links_go_to_the_workbench():
    assert "location.replace('/workbench' + location.search + location.hash)" in HOME
    assert 'history.replaceState(null, "", "/workbench")' in workbench()


def test_menu_reaches_every_lab_page():
    for href in ("/projects", "/guided", "/make", "/workbench", "/live", "/loop", "/improve", "/craft",
                 "/workbench#memory", "/workbench#settings"):
        assert f'href="{href}"' in HOME, href
    assert 'href="/"' in workbench()            # ✦ the way back from the workbench


def test_phone_rules():
    """17 px base, no text under 15 px, no tap target under 44 px, personal results folded, storage wrapped."""
    assert ":root { font-size: 17px;" in HOME
    css = HOME.split("<style>")[1].split("</style>")[0]
    assert all(int(n) >= 15 for n in re.findall(r"font-size:\s*(\d+)px", css))
    assert all(int(n) >= 44 for n in re.findall(r"min-height:\s*(\d+)px", css) if int(n) > 22)   # 22 = the kind line's reserved row
    assert '<details id="latest" class="hide">' in HOME and "open" not in HOME.split('<details id="latest"')[1].split(">")[0]
    assert len(re.findall(r"localStorage\.", HOME)) == 2 and "try { const v = localStorage.getItem" in HOME


class Headers(Srv):
    def test_front_door_is_not_cached_and_keeps_the_page_rules(self):
        with urllib.request.urlopen(self.base + "/", timeout=5) as r:
            assert r.headers["Cache-Control"] == "no-store"
            assert "Content-Security-Policy" in r.headers
            assert "img-src 'self' data:" in r.headers["Content-Security-Policy"]   # thumbs are same-origin, never blob:


def test_every_guided_call_on_the_door_is_allowed():
    """2026-12-01 live check: ✏️ Change said 'no such guided route' — make/op was missing from the Lab's allowlist."""
    from ailab import guided
    for m, sub in re.findall(r"api\('(GET|POST)', '([a-z/]+)", HOME):
        assert sub in (guided.GETS if m == "GET" else guided.POSTS), (m, sub)


def test_u1b_stars_keep_next_attach():
    """⭐ ✅ ✋ ＋ Lab upgrade U1b (2026-12-01): rate + keep go to the Make-box sidecar, a numbered next card, photos attach."""
    for s in ("api('POST', 'make/rate'", "api('POST', 'make/keep'", "api('POST', 'make/upload'", "'✋ Next: bring it to life?'",
              "'1 · 🎬 5 s clip from this'", 'id="attach"', 'accept="image/*"', "refs: rs", "'⋯ More'"):
        assert s in HOME, s
    from ailab import server
    assert "/api/guided/make/upload" in (Path(server.__file__)).read_text()     # photos ride the 12 MB capture limit, not 1 MB


def test_pictures_view_full_size_and_ops_carry_the_tier():
    """🖼 2026-12-01 phone check: the viewer showed a broken picture (make/file only let sounds/clips through), 🎬 ignored the
    tier pill (Grok refused), and 'Underground' pushed ↑ off the screen."""
    from ailab import guided
    for magic in (b"\x89PNG\r\n", b"\xff\xd8\xff\xe0", b"RIFF\0\0\0\0WEBPVP8 "):
        assert guided._make_ct(magic + b"x" * 40).startswith("image/"), magic
    assert HOME.count("api('POST', 'make/op', { tier, op:") == HOME.count("api('POST', 'make/op'")
    assert "function showBig(" in HOME and "function sharp(" in HOME
    assert "text-overflow:ellipsis" in HOME.split(".pill {")[1].split("}")[0]


def test_saved_clears_old_warning_and_tall_result_scrolls():
    """2026-12-01 live pass: a '⚠ Not saved' line stayed after a later save worked; a tall picture landed below the fold."""
    assert "if (!e) { if (n) n.remove(); return; }" in HOME
    assert "saveNote(card); }" in HOME and "saveNote(wrap.parentNode); } catch" in HOME
    assert "reveal(nx && nx.classList.contains('next') ? nx : card)" in HOME and "after.after(c); reveal(c);" in HOME   # ✋ Next card in view too
    assert "card.scrollIntoView" not in HOME.replace("card.scrollIntoView({ block: 'end', behavior: 'smooth' }); }", "", 1)   # all go through reveal()
    assert "card.style.scrollMarginBottom = ((d && d.offsetHeight)" in HOME


def test_door_follows_the_workbench_project():
    """2026-12-01: the door said 'No project' while the workbench said 'hermes' — no pick on the door → use the workbench's."""
    assert "JSON.parse(store.get('ailab.project'" in HOME
    assert "store.get('door.project', '') || wb" in HOME
