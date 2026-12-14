"""🧭 Guided (G5b): the Lab passes only the Guided routes to Iris and adds the token itself."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from ailab import guided as GD

SEEN = []


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _go(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        SEEN.append((self.command, self.path, self.headers.get("X-Iris-Token"), body))
        if self.headers.get("X-Iris-Token") != "sekrit":
            code, out = 401, {"ok": False, "error": "bad or missing token"}
        elif self.path.startswith("/iris/chat/boom"):
            code, out = 400, {"ok": False, "error": "nope"}
        else:
            code, out = 200, {"ok": True, "path": self.path}
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = _go


@pytest.fixture()
def iris(tmp_path, monkeypatch):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    (tmp_path / ".iris_token").write_text("sekrit\n")
    monkeypatch.setattr(GD, "IRIS", f"http://127.0.0.1:{srv.server_address[1]}")
    monkeypatch.setattr(GD, "TOKEN_FILE", tmp_path / ".iris_token")
    SEEN.clear()
    yield srv
    srv.shutdown()


def test_get_adds_token_and_query(iris):
    code, d = GD.call("GET", "guide", {"id": "abc"})
    assert code == 200 and d["path"] == "/iris/chat/guide?id=abc"
    assert SEEN[-1][2] == "sekrit"


def test_post_passes_body(iris):
    code, d = GD.call("POST", "guide/answer", None, {"id": "abc", "key": "wide"})
    assert code == 200 and SEEN[-1][3] == {"id": "abc", "key": "wide"}


def test_only_guided_routes(iris):
    assert GD.call("POST", "push", None, {})[0] == 404          # stitch/push stay off the Lab screen
    assert GD.call("GET", "../../etc", None)[0] == 404
    assert not SEEN


def test_error_words_come_through(iris, monkeypatch):
    monkeypatch.setattr(GD, "GETS", GD.GETS | {"boom"})
    code, d = GD.call("GET", "boom")
    assert code == 400 and d["error"] == "nope"


def test_no_token_file(tmp_path, monkeypatch):
    monkeypatch.setattr(GD, "TOKEN_FILE", tmp_path / "missing")
    code, d = GD.call("GET", "tiers")
    assert code == 503 and "token" in d["error"]


def test_iris_down(tmp_path, monkeypatch):
    (tmp_path / "t").write_text("x")
    monkeypatch.setattr(GD, "TOKEN_FILE", tmp_path / "t")
    monkeypatch.setattr(GD, "IRIS", "http://127.0.0.1:9")
    code, d = GD.call("GET", "tiers")
    assert code == 502 and "iris-receiver" in d["error"]


def test_suggest():
    assert GD.suggest("make a reel of Epochron") == "portfolio_reel"
    assert GD.suggest("two pictures of a fox") == "picture_set"
    assert GD.suggest("how is my day") == ""
    assert GD.suggest("nsfw pictures, pony style") == "local_art"
    assert GD.suggest("a red fox sleeping in snow at dawn, three takes") == "picture_set"
    assert GD.call("GET", "suggest", {"text": "film the app"}) == (200, {"ok": True, "recipe": "portfolio_reel"})


def test_lab_server_routes(iris, tmp_path, monkeypatch):
    """The Lab's own server: /guided page, GET + POST /api/guided/* reach Iris with the token; the page never gets it."""
    import urllib.request
    from ailab import config, server
    monkeypatch.setenv("AILAB_HOME", str(tmp_path / "home"))
    app = server.App(config.load({}), lab=object())
    srv = server.make_server(app, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with op.open(base + "/guided", timeout=5) as r:
            page = r.read().decode()
        assert "🧭 Guided" in page and "sekrit" not in page
        with op.open(base + "/api/guided/tiers", timeout=5) as r:
            assert json.loads(r.read())["path"] == "/iris/chat/tiers"
        req = urllib.request.Request(base + "/api/guided/guide/approve", json.dumps({"id": "x", "ok": True}).encode(),
                                     {"Content-Type": "application/json"})
        with op.open(req, timeout=5) as r:
            assert json.loads(r.read())["path"] == "/iris/chat/guide/approve"
        assert SEEN[-1][2] == "sekrit" and SEEN[-1][3] == {"id": "x", "ok": True}
    finally:
        srv.shutdown()
        srv.server_close()


def test_media_only_hermes_videos(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_DATA", str(tmp_path))
    v = tmp_path / "captures" / "reel.mp4"
    v.parent.mkdir()
    v.write_bytes(b"0123456789")
    code, body, hd = GD.media(str(v), "bytes=2-5")
    assert (code, body, hd["Content-Range"]) == (206, b"2345", "bytes 2-5/10")
    assert GD.media(str(v))[:2] == (200, b"0123456789")
    other = tmp_path.parent / "x.mp4"
    other.write_bytes(b"x")
    assert GD.media(str(other))[0] == 404
    (tmp_path / "a.png").write_bytes(b"x")
    assert GD.media(str(tmp_path / "a.png"))[0] == 404


def test_focus_routes_pass_through(iris):
    """🎯 guided focus 2026-11-27: the new Focus routes reach Iris; nothing else opened up."""
    for sub in ("focus", "focus/areas", "pickup", "estimate"):
        assert GD.call("GET", sub, {"project": "ailab"})[0] == 200
    for sub in ("focus", "shot", "picture", "mark", "marks/clear", "park", "buildprompt", "hear"):
        assert GD.call("POST", sub, None, {"id": "abc"})[0] == 200
    assert GD.call("POST", "askall", None, {})[0] == 404


def test_media_serves_focus_shots_only(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_DATA", str(tmp_path))
    s = tmp_path / "chat" / "shots" / "c-1.png"
    s.parent.mkdir(parents=True)
    s.write_bytes(b"\x89PNG")
    code, body, hd = GD.media(str(s))
    assert code == 200 and hd["Content-Type"] == "image/png"
    (tmp_path / "captures").mkdir()
    (tmp_path / "captures" / "b.png").write_bytes(b"x")
    assert GD.media(str(tmp_path / "captures" / "b.png"))[0] == 404


def test_attach_routes_pass_through(iris):
    """📎 guided G6 2026-11-27: attach + attach/remove reach Iris; the Lab lets a 45 MB file's body through."""
    for sub in ("attach", "attach/remove"):
        assert GD.call("POST", sub, None, {"id": "abc", "name": "a.png", "data_b64": "eA=="})[0] == 200
    assert GD.SLOW["attach"] >= 60
    from ailab import server as S
    assert S.MAX_ATTACH_BODY > 45 * 1024 * 1024 * 4 // 3


def test_build_routes_pass_through(iris):
    """🚀 2026-11-28: 1-click build + its progress reach Iris."""
    assert GD.call("POST", "build", None, {"id": "abc"})[0] == 200
    assert GD.call("GET", "build", {"bid": "x-1"})[0] == 200


def test_term_routes_pass_through():
    """⌨️ Terminal Everywhere: the Guided/Improve pages reach Hermes's /iris/chat/term/* (token added on loopback)."""
    from ailab import guided as GD
    assert {"term/run", "term/keys"} <= GD.POSTS and {"term/peek", "term/screen", "term/log"} <= GD.GETS
    assert GD.call("POST", "term/nope")[0] == 404


def test_pages_load_term_mode():
    from pathlib import Path
    web = Path(__file__).resolve().parents[1] / "ailab" / "web"
    for page in ("guided.html", "improve.html"):
        t = (web / page).read_text()
        assert '<script src="/term-mode.js' in t and "HermesTerm.mount(" in t
    assert "window.HermesTerm" in (web / "term-mode.js").read_text()


def test_guided_show_me_pictures():
    """🖼 2026-11-28: each reply's picture is drawn inline + on the 🎬 Stage; mockups run with no scripts and no network."""
    from pathlib import Path
    h = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "guided.html").read_text()
    assert 'id="stage"' in h and "function drawStage()" in h and "drawStage();" in h
    assert h.index("if (pv) d.appendChild(visEl(m.visual") < h.index("foldWords(d, m.content")   # picture before words
    # 2026-11-30: the picture is a preview of the finished thing (mockups only), with ✏ / ↩ steering; auto-looks fold to a line
    assert "const isPreview = v => !!v && v.kind === 'mockup';" in h and "function steerRow(" in h and "↩ Wrong direction" in h
    assert "function lookEl(" in h and "m.role === 'term' && m.auto" in h
    assert "function loopCard(" in h and "Switch model for the next answer?" in h      # 🔁 2026-11-30: his tap, never automatic
    assert "function foldWords(" in h and "📖 More" in h
    assert "f.setAttribute('sandbox', '')" in h and "default-src \\'none\\'" in h and "img-src data:" in h
    assert "allow-scripts" not in h.split("function visEl")[1].split("function drawStage")[0]


def test_build_card_stage_times():
    """⏱ 2026-11-29: each stage dot shows how long it took (p.took), the live one counts up, the slowest is underlined."""
    from pathlib import Path
    h = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "guided.html").read_text()
    assert "function dur(sec)" in h and "p.took || {}" in h and "p.stage_times || {}" in h and ".stg .took.slow" in h


def test_sessions_s2_start_sheet():
    """🗂 2026-11-29: the first message waits for a name + project (+ tags, status); chip shows them; old ones get named."""
    from pathlib import Path
    from ailab import guided as GD
    h = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "guided.html").read_text()
    assert "function sessionSheet(" in h and "if (needsName()) {" in h and "!(await sessionSheet(text" in h
    assert "session/errand?text=" in h                       # 🗼 12-05: only a Barad-dûr errand skips the sheet
    assert "Pick the project it belongs to." in h and "Give the session a name first." in h
    assert "function sessionChip()" in h and "function backfillPanel()" in h
    assert {"session/suggest", "session/backfill"} <= GD.GETS and {"meta", "session/backfill"} <= GD.POSTS


def test_build_card_draws_step_pictures(tmp_path, monkeypatch):
    """🖼 Show me M4: the build card draws M3's steps; pictures come through the Lab with the names checked twice."""
    from pathlib import Path
    page = (Path(GD.__file__).parent / "web" / "guided.html").read_text()
    for bit in ("function drawSteps(p)", "function baEl(", "function shotBig(", "'/api/guided/build/shot?bid='", "drawSteps(p);\n    drawAfter(p);",
                "visEl(s.visual, false, 'bs:'", "if (h) h.remove()", "What each change did", "' failed'", "' passed'", "if (sig === stepsSig) return", "im.alt = label"):
        assert bit in page, bit
    assert GD.build_shot("../etc", "abcdef1_after.png")[0] == 404          # names are checked before anything is fetched
    assert GD.build_shot("show-me-16b5", "../../x.png")[0] == 404
    assert GD.build_shot("show-me-16b5", "abcdef1_during.png")[0] == 404
    monkeypatch.setattr(GD, "_token", lambda: "tok")
    seen = {}

    class R:
        def __init__(self, data): self.data = data
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n=-1): return self.data

    class Op:
        def __init__(self, data): self.data = data
        def open(self, req, timeout=0):
            seen["url"], seen["tok"] = req.full_url, req.get_header("X-iris-token"); return R(self.data)
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"\x89PNG\r\n\x1a\nxx"))
    code, body, hd = GD.build_shot("show-me-16b5", "abcdef1_after.png")
    assert code == 200 and body.startswith(b"\x89PNG") and hd["Content-Type"] == "image/png"
    assert seen["url"].endswith("/iris/chat/build/shot?bid=show-me-16b5&name=abcdef1_after.png") and seen["tok"] == "tok"
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"<html>nope"))
    assert GD.build_shot("show-me-16b5", "abcdef1_after.png")[0] == 502     # only a real png goes to the page
    src = (Path(GD.__file__).parent / "server.py").read_text()
    assert '"/api/guided/build/shot"' in src and "GD.build_shot(" in src


def test_buildcard_touch_script_seeds_a_safe_fake_build():
    import ast
    from pathlib import Path
    src = (Path(GD.__file__).parents[1] / "tools" / "guided_buildcard_touch.py").read_text()
    ast.parse(src)
    assert '"slug": ""' in src and '"test": True' in src and 'c["test"] = True' in src      # no branch → Merge can't change code
    assert "goBuild" not in src and "#gobuild" not in src                                   # never starts a build


def test_session_sheet_keeps_what_scott_typed():
    """2026-11-29: a tag left in the box was dropped on Start; a late suggestion replaced tags already added."""
    from pathlib import Path
    page = (Path(GD.__file__).parent / "web" / "guided.html").read_text()
    for bit in ("const takeTag = () =>", "add.onblur = () => { if (!holdBlur) takeTag(); };",
                "row.addEventListener('pointerdown', () => { holdBlur = true;", "go.onclick = async () => {\n        takeTag();",
                "if (!touchedTags) tagv = (s.tags || []).slice(0, 8);", "if (!proj.value && s.project) proj.value = s.project;",
                "if (!name.value.trim() && (s.title || s.name)) name.value = s.title || s.name;"):
        assert bit in page, bit
    assert "if (!name.value) fill({ ...s" not in page


def test_sheet_touch_script_is_free_and_cleans_up():
    import ast
    from pathlib import Path
    src = (Path(GD.__file__).parents[1] / "tools" / "guided_sheet_touch.py").read_text()
    ast.parse(src)
    assert 'tier="underground"' in src and 'c["test"] = True' in src and "IX.set_meta(cid, archived=True)" in src
    assert "#gobuild" not in src and "'#send'" not in src                    # sends nothing, builds nothing
    assert '"input", "text"' in src and "no Enter pressed" in src            # real typing, Save without Enter


def test_session_sheet_tag_chips_are_touch_size():
    """Touch test 2026-11-29: the "#tag ✕" remove chips were 36 px tall."""
    from pathlib import Path
    page = (Path(GD.__file__).parent / "web" / "guided.html").read_text()
    assert ".stag { min-height: 44px; min-width: 44px;" in page


def test_guided_header_says_where_you_are():
    """📍 2026-11-30: project ▸ this chat's name · 🧵 thread in the sticky header; a name that doesn't fit the chat is flagged."""
    from pathlib import Path
    h = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "guided.html").read_text()
    assert 'id="herechip"' in h and "function drawHere()" in h and "function nameFits(" in h and "drawHere();" in h
    assert "name doesn\\u2019t match" in h and "📍 This chat " in h
    js = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "term-mode.js").read_text()
    assert "Started in another chat" in js and "HT_VER = 18" in js


def test_guided_preview_button_picture_and_resizable_sections():
    """2026-11-30: 👁 preview on demand · the (sub-)project picture in the header and on sidebar cards · draggable dividers."""
    from pathlib import Path
    web = Path(__file__).resolve().parents[1] / "ailab" / "web"
    h, side = (web / "guided.html").read_text(), (web / "chat-sidebar.js").read_text()
    assert "👁 Show preview" in h and "👁 Show me the preview of the finished screen." in h and "drawn from your plan" in h
    assert 'id="hereimg"' in h and "chat.place" in h and "cs-pic" in side and "r.pic" in side
    assert "ailab.guided.sizes" in h and "--w-side" in h and "--w-right" in h and "--h-term" in h and "pvwrap" in h
    assert "double-click to reset" in h


def test_guided_goals_strip_and_next_step():
    """🎯 2026-11-30: goals sit on the build strip; the steer row offers ➡ Next step + 🎯 Set goal (sends '🎯 Goal: …')."""
    from pathlib import Path
    h = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "guided.html").read_text()
    assert 'id="readygoals"' in h and "chat.goals" in h and "➡ Next step" in h and "'🎯 Goal: '" in h


def test_guided_tool_chip_s1():
    """🧹 S1: a reply with hidden "[used tools: …]" lines keeps a 🔧 n tools chip (names in its title)."""
    from pathlib import Path
    h = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "guided.html").read_text()
    assert "m.tools_hidden && m.tools_hidden.length" in h
    assert "el('span', 'toolchip'" in h and "tc.title = m.tools_hidden.join" in h
    assert ".toolchip {" in h


def test_switchboard_handoff_routes_and_buttons():
    """🔓 Switchboard M2: the handoff routes pass the Guided allow-list and the page draws ✋ / chip / ↩ Back / auto."""
    from pathlib import Path
    from ailab import guided as G
    assert {"handoff", "handoff/back", "handoff/auto"} <= G.POSTS
    html = (Path(G.__file__).parent / "web" / "guided.html").read_text()
    for s in ("✋ Send to uncensored", "answered instead", "↩ Back", "'handoff/auto'", "function handoffChip", "function handoffRow"):
        assert s in html, s


def test_switchboard_privacy_switch():
    """🔒 Switchboard M3: privacy route allowed; header icon cycles Open → Private → Local only → default."""
    from pathlib import Path
    from ailab import guided as G
    assert "privacy" in G.POSTS
    html = (Path(G.__file__).parent / "web" / "guided.html").read_text()
    for s in ('id="privacy"', "function drawPrivacy", "'privacy', { id: chat.id, scope: 'chat'", "Local only — never leaves gandalf"):
        assert s in html, s


def test_switchboard_spend_meter():
    """💵 Switchboard M4: Licensed spend meter in the Guided header."""
    from pathlib import Path
    from ailab import guided as G
    html = (Path(G.__file__).parent / "web" / "guided.html").read_text()
    for s in ('id="spendm"', "chat.spend", "until the 1st"):
        assert s in html, s


def test_owed_routes_go_to_iris_owed(monkeypatch):            # 🧰 Owed on the Desk (2026-12-07)
    from ailab import guided as G
    seen = []

    class R:
        status = 200
        def read(self): return b'{"ok": true, "items": []}'
        def __enter__(self): return self
        def __exit__(self, *a): pass

    class O:
        def open(self, req, timeout=0):
            seen.append(req.full_url)
            return R()
    monkeypatch.setattr(G, "_token", lambda: "t")
    monkeypatch.setattr(G.urllib.request, "build_opener", lambda *a: O())
    assert G.call("GET", "owed")[0] == 200 and G.call("POST", "owed/run", body={"ids": ["x"]})[0] == 200
    assert G.call("GET", "owed/script")[0] == 404                 # only list / log / run / mark — no script reads
    assert [u.split("/iris/")[1] for u in seen] == ["owed", "owed/run"]
