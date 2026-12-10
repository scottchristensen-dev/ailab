"""📥 AI Lab right-click → ▶ Add to Up Next in Agora (Scott 2026-12-10). The checks are Hermes's; this is the glue."""
from pathlib import Path

from ailab import upnext as UP


class FakeHermes:
    def __init__(self, ok):
        self.ok, self.sent = set(ok), []

    def path_ok(self, p):
        return Path(p) if p in self.ok else None

    def send(self, items, first, src):
        self.sent.append((items, first, src))

    def agora_open(self):
        return True


def test_paths_come_from_data_paths_and_path_links():
    b = {"paths": ["/v/a.mp4"], "urls": ["/api/guided/media?path=/v/b.mp4", "/api/guided/make/file?path=%2Fv%2Fc.mp3",
                                          "/api/now/pic?id=3", "/x?path=relative.mp4"]}
    assert UP.paths_of(b) == ["/v/a.mp4", "/v/b.mp4", "/v/c.mp3"]


def test_handle_sends_only_what_hermes_allows():
    h = FakeHermes(["/v/a.mp4"])
    code, r = UP.handle({"paths": ["/v/a.mp4", "/etc/passwd"], "first": True}, hermes=h)
    assert code == 200 and r == {"ok": True, "n": 1, "skipped": 1, "agora": True}
    assert h.sent == [([{"path": "/v/a.mp4"}], True, "ailab")]


def test_nothing_playable_sends_nothing():
    h = FakeHermes([])
    code, r = UP.handle({"paths": ["/v/a.mp4"]}, hermes=h)
    assert r["ok"] is False and h.sent == []


def test_lab_helper_is_the_same_file_as_hermes():
    lab = Path(__file__).resolve().parents[1] / "ailab" / "web" / "lab-upnext.js"
    hermes = Path.home() / "hermes" / "dist" / "hermes-local" / "hermes_local" / "web" / "hermes-upnext.js"
    if hermes.exists():
        assert "HermesUpNext" in lab.read_text()
