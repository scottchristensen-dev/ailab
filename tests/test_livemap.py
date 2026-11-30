"""🪟 Hermes in the Lab (2026-11-30): page map + pictures, WebSocket pass-through, the shared panel's routes."""
from __future__ import annotations

import json
import socket
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

from ailab import config, livemap, livepage, server
from tests.test_livepage import WEB, Base

CATALOG = {"tools": [{"id": "gaming", "nm": "Gaming Studio", "ic": "🎮", "card": "gaming", "url": "/gaming#x", "ds": "Make games."},
                     {"id": "gone", "nm": "Gone", "card": "media", "url": "/nope"}],
           "pages_not_tools": {"extra": "a page with no tool"}}


class Map(Base):
    def setUp(self):
        super().setUp()
        (self.webdir / "extra.html").write_text("<html><head><title>Extra</title></head></html>")
        (self.webdir / "tool_catalog.json").write_text(json.dumps(CATALOG))

    def test_groups_follow_the_catalog_and_every_page_appears_once(self):
        m = livemap.page_map(self.app)
        ids = [g["id"] for g in m["groups"]]
        self.assertEqual(ids, ["home", "gaming", "other"])
        files = [p["file"] for g in m["groups"] for p in g["pages"]]
        self.assertEqual(sorted(files), ["extra.html", "gaming.html", "index.html"])
        g = m["groups"][1]["pages"][0]
        self.assertEqual((g["name"], g["icon"], g["what"], g["thumb"]), ("Gaming Studio", "🎮", "Make games.", ""))
        self.assertEqual(m["groups"][2]["pages"][0]["what"], "a page with no tool")
        self.assertEqual(m["count"], 3)

    def test_no_catalog_still_lists_pages(self):
        (self.webdir / "tool_catalog.json").write_text("not json")
        m = livemap.page_map(self.app)
        self.assertEqual(sorted(p["file"] for g in m["groups"] for p in g["pages"]), ["extra.html", "gaming.html", "index.html"])

    def test_thumbs_named_safely(self):
        d = livemap.thumbs_dir("hermes"); d.mkdir(parents=True)
        (d / "gaming.jpg").write_bytes(b"\xff\xd8x")
        self.assertIsNotNone(livemap.thumb_file("hermes", "gaming.html"))
        for app, f in (("hermes", "../x.html"), ("../h", "gaming.html"), ("hermes", "gaming.jpg"), ("hermes", "nope.html")):
            self.assertIsNone(livemap.thumb_file(app, f))
        self.assertTrue(livemap.page_map(self.app)["groups"][1]["pages"][0]["thumb"])

    def test_shots_without_playwright_say_how(self):
        s = livemap.Shots(self.cfg)
        with mock.patch.object(livemap, "_browser", side_effect=ImportError("x")):
            s.state["running"] = True
            s._run(self.app, "http://127.0.0.1:1", livepage.pages(self.app))
        st = s.status()
        self.assertFalse(st["running"])
        self.assertIn("playwright", st["error"].lower())

    def test_area_shot_needs_a_spot(self):
        self.assertFalse(livemap.area_shot(self.cfg, "http://127.0.0.1:1/", "")["ok"])


class WsUpstream:
    """A tiny app that answers a WebSocket upgrade with 101 and then echoes bytes."""

    def __init__(self):
        self.sock = socket.socket(); self.sock.bind(("127.0.0.1", 0)); self.sock.listen(4)
        self.port, self.heads = self.sock.getsockname()[1], []
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            try:
                c, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._one, args=(c,), daemon=True).start()

    def _one(self, c):
        buf = b""
        while b"\r\n\r\n" not in buf:
            d = c.recv(4096)
            if not d:
                return
            buf += d
        self.heads.append(buf.decode("latin-1"))
        c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
        while True:
            d = c.recv(4096)
            if not d:
                break
            c.sendall(d)
        c.close()


class Tunnel(Base):
    def setUp(self):
        super().setUp()
        self.ws = WsUpstream()
        self.addCleanup(self.ws.sock.close)
        self.cfg["live_apps"]["ws"] = {"url": f"http://127.0.0.1:{self.ws.port}", "repo": "hermes", "web": WEB}
        self.live.open("scratch", "ws")

    def hello(self, side):
        c = socket.create_connection(("127.0.0.1", self.live.ports()[side]), timeout=5)
        host = f"127.0.0.1:{self.live.ports()[side]}"
        c.sendall((f"GET /iris/call HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                   f"Origin: http://{host}\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            d = c.recv(4096)
            if not d:
                break
            buf += d
        return c, buf

    def test_now_passes_a_websocket_both_ways(self):
        c, head = self.hello("now")
        self.assertTrue(head.startswith(b"HTTP/1.1 101"))
        c.sendall(b"ping")
        self.assertEqual(c.recv(16), b"ping")
        c.close()
        up = self.ws.heads[-1]
        self.assertIn(f"Host: 127.0.0.1:{self.ws.port}", up)
        self.assertIn(f"Origin: http://127.0.0.1:{self.ws.port}", up)       # pointed at the app, like normal requests
        self.assertIn("Upgrade: websocket", up)

    def test_new_is_look_only_until_saving_is_on(self):
        c, head = self.hello("new")
        self.assertIn(b" 403 ", head.split(b"\r\n")[0] + b" ")
        c.close()
        self.live.allow_writes = True
        c, head = self.hello("new")
        self.assertTrue(head.startswith(b"HTTP/1.1 101"))
        c.close()


class Routes(Base):
    def setUp(self):
        super().setUp()
        (self.webdir / "tool_catalog.json").write_text(json.dumps(CATALOG))
        self.sapp = server.App(self.cfg, lab=object())
        self.srv = server.make_server(self.sapp, port=0)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.addCleanup(lambda: self.sapp.live.close())

    def req(self, path, body=None):
        r = urllib.request.Request(self.base + path, json.dumps(body).encode() if body is not None else None,
                                   {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if "json" in resp.headers.get("Content-Type", "") else raw.decode()), resp.headers
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw), e.headers
            except ValueError:
                return e.code, raw.decode(), e.headers

    def test_home_map_thumb_pages(self):
        code, r, _ = self.req("/api/live/home", {"app": "hermes"})
        self.assertEqual((code, r["project"]), (200, "hermes"))          # the workspace keeps the app's own id
        code, r, _ = self.req("/api/live/map?app=hermes")
        self.assertEqual(code, 200)
        self.assertIn("gaming", [g["id"] for g in r["groups"]])
        self.assertIn("running", r["shots"])
        self.assertEqual(self.req("/api/live/thumb?app=hermes&file=gaming.html")[0], 404)
        self.assertEqual(self.req("/api/live/shots", {"status": 1})[1]["shots"]["running"], False)
        code, html, hdrs = self.req("/live")
        self.assertEqual(code, 200)
        self.assertIn("/live-panel.js", html)
        code, js, hdrs = self.req("/live-panel.js")
        self.assertIn("window.LivePanel", js)
        self.assertIn("frame-src", hdrs["Content-Security-Policy"])

    def test_area_opens_the_preview_first(self):
        with mock.patch.object(livemap, "area_shot", return_value={"ok": True, "b64": "eA=="}) as m:
            code, r, _ = self.req("/api/live/area", {"app": "hermes", "path": "/gaming.html", "selector": "#save"})
        self.assertEqual((code, r["b64"]), (200, "eA=="))
        self.assertEqual(self.sapp.live.target, {"pid": "hermes", "app": "hermes"})
        self.assertTrue(m.call_args[0][1].endswith("/gaming.html"))
        code, r, _ = self.req("/api/live/area", {"app": "hermes", "path": "bad path", "selector": "#save"})
        self.assertEqual(code, 200)


class RoutesOff(Routes):
    flags = {"live": False}

    def test_home_map_thumb_pages(self):
        for path, body in (("/api/live/home", {"app": "hermes"}), ("/api/live/map?app=hermes", None), ("/api/live/shots", {"app": "hermes"})):
            code, r, _ = self.req(path, body)
            self.assertEqual((code, r["code"]), (403, "not_switched_on"))

    def test_area_opens_the_preview_first(self):
        self.assertEqual(self.req("/api/live/area", {"app": "hermes", "selector": "#a"})[0], 403)


if __name__ == "__main__":
    unittest.main()
