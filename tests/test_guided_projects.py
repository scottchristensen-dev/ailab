"""🗂 Build #3 M1 — the Lab's door to Hermes projects: routes pass through, pictures are checked, page wired."""
from pathlib import Path

from ailab import guided as GD
from tests.test_guided import SEEN, iris  # noqa: F401


def test_project_routes_pass_through(iris):  # noqa: F811
    assert GD.call("GET", "projects")[0] == 200
    assert GD.call("GET", "projects/one", {"id": "erasmus"})[1]["path"] == "/iris/chat/projects/one?id=erasmus"
    for sub in ("projects/assign", "projects/sub", "projects/update", "projects/finish", "projects/place", "projects/picture", "projects/autopic"):
        assert GD.call("POST", sub, None, {"id": "x"})[0] == 200, sub
    assert GD.call("POST", "projects/delete", None, {})[0] == 404          # nothing removes a project from the Lab
    from ailab import server as S
    assert S.MAX_CAPTURE_BODY > 8 * 1024 * 1024 * 4 // 3                     # an 8 MB picture as base64 gets through


def test_project_pic_checked(monkeypatch):
    assert GD.project_pic("../etc")[0] == 404
    assert GD.project_pic("erasmus", "../x")[0] == 404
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
            seen["url"] = req.full_url; return R(self.data)
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"<svg xmlns='x'></svg>"))
    code, body, hd = GD.project_pic("erasmus", "options")
    assert code == 200 and hd["Content-Type"] == "image/svg+xml" and "default-src 'none'" in hd["Content-Security-Policy"]
    assert seen["url"].endswith("/iris/chat/projects/pic?id=erasmus&sub=options")
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"\x89PNG\r\n\x1a\nxx"))
    assert GD.project_pic("erasmus")[2]["Content-Type"] == "image/png"
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"<html><script>"))
    assert GD.project_pic("erasmus")[0] == 502


def test_page_and_door_wired():
    web = Path(GD.__file__).parent / "web"
    page = (web / "projects.html").read_text()
    for bit in ("'/api/guided/projects/pic?id='", "api('GET', 'projects')", "projects/one?id=", "projects/place", "projects/finish",
                "projects/picture", "projects/assign", "projects/sub", "↩ Resume here", "🏁 Finish line", "📥 Unsorted",
                "prefers-reduced-motion", "localStorage.setItem('ailab.theme'",
                "projects/autopic", "function watchPic(", "pic(p.id, '', p.pic_v)", "Icon made on gandalf"):
        assert bit in page, bit
    assert 'href="/projects"' in (web / "guided.html").read_text()
    src = (Path(GD.__file__).parent / "server.py").read_text()
    assert 'u.path == "/projects"' in src and "GD.project_pic(" in src


def test_find_route_and_thumbs(iris, monkeypatch):  # noqa: F811
    """🔎 M3: search passes through; thumbnails only for absolute paths and only real raster pictures come back."""
    assert GD.call("GET", "find", {"q": "teal sunset"})[1]["path"] == "/iris/chat/find?q=teal+sunset"
    for bad in ("", "relative/x.png", "/a\x00b", "/" + "x" * 1001):
        assert GD.find_thumb(bad)[0] == 404
    monkeypatch.setattr(GD, "_token", lambda: "tok")

    class R:
        def __init__(self, data): self.data = data
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n=-1): return self.data

    class Op:
        def __init__(self, data): self.data = data
        def open(self, req, timeout=0): return R(self.data)
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"\xff\xd8\xff\xe0jpeg"))
    assert GD.find_thumb("/home/gandalf/hermes-data/images/a.jpg")[2]["Content-Type"] == "image/jpeg"
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"<svg onload=x>"))
    assert GD.find_thumb("/home/gandalf/hermes-data/images/a.svg")[0] == 502          # no SVG through the media door
    page = (Path(GD.__file__).parent / "web" / "projects.html").read_text()
    for bit in ("'/api/guided/find/thumb?path='", "api('GET', 'find?q='", "location.hash = 'find='", "🖼 Pictures, clips & sound",
                "📄 Handoffs & plans", "🧩 Code", "id=\"bigpic\""):
        assert bit in page, bit
    assert '"/api/guided/find/thumb"' in (Path(GD.__file__).parent / "server.py").read_text()


def test_live_view_wired(iris, monkeypatch):  # noqa: F811
    """🖥 M4: live view passes through; the live picture door only takes a png and checked names."""
    assert GD.call("GET", "projects/live", {"id": "hermes", "sub": "web-harvest"})[1]["path"] == "/iris/chat/projects/live?id=hermes&sub=web-harvest"
    assert GD.call("POST", "projects/live", None, {"id": "hermes"})[0] == 200
    assert GD.project_pic("hermes", "", "../etc")[0] == 404
    monkeypatch.setattr(GD, "_token", lambda: "tok")
    seen = {}

    class R:
        def __init__(self, data): self.data = data
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n=-1): return self.data

    class Op:
        def __init__(self, data): self.data = data
        def open(self, req, timeout=0): seen["url"] = req.full_url; return R(self.data)
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"\x89PNG\r\n\x1a\nxx"))
    assert GD.project_pic("hermes", "web-harvest", "live/pic")[0] == 200
    assert seen["url"].endswith("/iris/chat/projects/live/pic?id=hermes&sub=web-harvest")
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"<svg/>"))
    assert GD.project_pic("hermes", "", "live/pic")[0] == 502
    page = (Path(GD.__file__).parent / "web" / "projects.html").read_text()
    for bit in ("function loadLive(", "'/api/guided/projects/live/pic?id='", "'/api/guided/build/shot?bid='", "⬅ Before", "After ➡",
                "Pick the page…", "projects/update', { id: PAGE.project.id, sub: CUR.sid, page:"):
        assert bit in page, bit
    assert '"/api/guided/projects/live/pic"' in (Path(GD.__file__).parent / "server.py").read_text()


def test_decide_wired(iris):  # noqa: F811
    """🧾 M5: decision cards pass through; the page decides in one tap and downloads .md (card + weekly roll-up)."""
    assert GD.call("GET", "decide", {"project": "erasmus"})[1]["path"] == "/iris/chat/decide?project=erasmus"
    for sub in ("decide/md", "decide/week"):
        assert GD.call("GET", sub, {"id": "dc-1"})[0] == 200
    for sub in ("decide/act", "decide/collect"):
        assert GD.call("POST", sub, None, {"id": "dc-1", "act": "approve"})[0] == 200
    page = (Path(GD.__file__).parent / "web" / "projects.html").read_text()
    for bit in ("function runDecide(", "api('POST', 'decide/act'", "api('GET', 'decide/week')", "'decide/md?id='", "✅ Approve", "⏰ Not now",
                "✕ Decline", "✔ Mark built", "⬇ .md", "new Blob([text], { type: 'text/markdown' })", "h.has('decide')", "id=\"dbar\""):
        assert bit in page, bit


def test_panel_and_talk_wired(iris):  # noqa: F811
    """🧑‍⚖️ M6: panel estimate / start pass through; 💬 Talk about it hands the card to a new Guided chat."""
    assert GD.call("GET", "decide/panel", {"id": "dc-1"})[1]["path"] == "/iris/chat/decide/panel?id=dc-1"
    assert GD.call("GET", "decide/talk", {"id": "dc-1"})[0] == 200
    assert GD.call("POST", "decide/panel", None, {"id": "dc-1", "kind": "debate"})[0] == 200
    page = (Path(GD.__file__).parent / "web" / "projects.html").read_text()
    for bit in ("function panelDraw(", "api('POST', 'decide/panel', { id: c.id, kind })", "⚔️ Debate · about", "▶ Play verdicts",
                "new SpeechSynthesisUtterance(", "sessionStorage.setItem('guided.prefill'", "/guided?new=1&prefill=1", "💬 Talk about it"):
        assert bit in page, bit
    g = (Path(GD.__file__).parent / "web" / "guided.html").read_text()
    assert "sessionStorage.getItem('guided.prefill')" in g and "qp.get('prefill') === '1'" in g


def test_build_this_wired(iris):  # noqa: F811
    """🚀 M7: Build this passes through and opens the Guided chat where the plan is written first."""
    assert GD.call("POST", "decide/build", None, {"id": "dc-1"})[0] == 200
    page = (Path(GD.__file__).parent / "web" / "projects.html").read_text()
    for bit in ("api('POST', 'decide/build', { id: c.id })", "'/guided?chat=' + encodeURIComponent(id)", "🚀 Build this", "🚀 Open its build chat"):
        assert bit in page, bit


def test_make_box_wired(iris):  # noqa: F811
    """🎨 M9: Make box routes pass through; the page shows the ladder, steps, remake and send."""
    assert GD.call("GET", "make/start", {"project": "hermes", "prompt": "a lake"})[1]["path"].startswith("/iris/chat/make/start?")
    assert GD.call("POST", "make", None, {"prompt": "a lake"})[1]["path"] == "/iris/chat/make"
    for sub in ("make/remake", "make/send"):
        assert GD.call("POST", sub, None, {"path": "/x.png", "dest": "me"})[0] == 200
    for sub in ("make/job", "make/library"):
        assert GD.call("GET", sub, {"id": "mk1"})[0] == 200
    page = (Path(GD.__file__).parent / "web" / "projects.html").read_text()
    for bit in ("function makeBox(", "api('POST', 'make', {", "'make/job?id='", "'make/start?project='", "🔁 Remake", "📤 Send to…",
                "refused — next tier", "id=\"mkbox\"", "🎨 Made for this", "['video', '🎞 Video']", "kind: kind.value",
                "' skipped — '", "🎞 Making the clip"):
        assert bit in page, bit


def test_finish_push_wired(iris):  # noqa: F811
    """🏁 M10: close-to-done list, weekly .md, nudges on/off and check-now pass through and are on the wall."""
    assert GD.call("GET", "projects/finishline/week")[1]["path"] == "/iris/chat/projects/finishline/week"
    for sub in ("projects/finishline/tick", "projects/finishline/off"):
        assert GD.call("POST", sub, None, {"off": True})[0] == 200
    page = (Path(GD.__file__).parent / "web" / "projects.html").read_text()
    for bit in ("function finishStrip(", "🏁 Close to done (", "⬇ Weekly .md", "🔔 Phone nudges on", "projects/finishline/tick", "id=\"fin2\""):
        assert bit in page, bit


def test_make_file_sound(iris, monkeypatch):  # noqa: F811
    """🎵 M9 sound: the play door passes audio/video only, and the Make box offers 🎵 Sound."""
    monkeypatch.setattr(GD, "_token", lambda: "tok")
    class R:
        def __init__(self, d): self.d = d
        def read(self, n=-1): return self.d
        def __enter__(self): return self
        def __exit__(self, *a): return False
    class Op:
        def __init__(self, d): self.d = d
        def open(self, req, timeout=0): return R(self.d)
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"ID3\x04rest"))
    assert GD.make_file("/home/gandalf/hermes-data/media/ai-lab/a.mp3")[2]["Content-Type"] == "audio/mpeg"
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"RIFF\x00\x00\x00\x00WAVEfmt "))
    assert GD.make_file("/x/a.wav")[2]["Content-Type"] == "audio/wav"
    monkeypatch.setattr(GD.urllib.request, "build_opener", lambda *a: Op(b"<html>"))
    assert GD.make_file("/x/a.mp3")[0] == 502
    assert GD.make_file("relative.mp3")[0] == 404
    page = (Path(GD.__file__).parent / "web" / "projects.html").read_text()
    assert "🎵 Sound / music" in page and "if (v === 'sound') o.disabled" not in page and "/api/guided/make/file?path=" in page
    assert '"/api/guided/make/file"' in (Path(GD.__file__).parent / "server.py").read_text()
