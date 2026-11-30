"""🎨 MASTER 2026-11-29 Phase 1 — Lab side: big-project workspaces, Content routes allowed, picker wired."""
from pathlib import Path

from ailab import guided, store


def test_ensure_keeps_project_id_and_runs_once(tmp_path, monkeypatch):
    monkeypatch.setenv("AILAB_HOME", str(tmp_path))
    a = store.ensure("hermes", "Hermes")
    b = store.ensure("hermes", "Other name")
    assert a["id"] == b["id"] == "hermes" and b["name"] == "Hermes"
    assert [p["id"] for p in store.projects()].count("hermes") == 1


def test_content_routes_are_allowed():
    assert "content" in guided.GETS
    assert {"content/file", "content/auto", "content/unlock", "content/password", "content/folder"} <= guided.POSTS


def test_picker_groups_projects_and_content():
    s = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "index.html").read_text()
    assert "function contentPicker(" in s and "🗂 Projects" in s and "🎨 Content" in s and "📥 Unsorted" in s
    assert "C.tree ? contentPicker(big, last)" in s           # standalone (no Hermes) keeps the flat list


def test_project_wall_has_content_and_p_link():
    root = Path(__file__).resolve().parents[1] / "ailab" / "web"
    w = (root / "projects.html").read_text()
    assert 'id="content"' in w and "function drawContent(" in w and "content/unlock" in w
    assert 'get("p")' in (root / "index.html").read_text()
