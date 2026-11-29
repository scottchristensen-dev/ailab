"""🗺 Survey door in the Lab's Guided screen (2026-11-28): passthrough routes + the dialog on the page."""
from pathlib import Path

from ailab import guided as GD

PAGE = (Path(__file__).resolve().parents[1] / "ailab" / "web" / "guided.html").read_text()


def test_routes_pass_through():
    assert {"survey/scope", "survey/status", "survey/last"} <= GD.GETS
    assert "survey" in GD.POSTS
    assert GD.SLOW["survey/scope"] >= 30


def test_unknown_survey_route_refused():
    assert GD.call("POST", "survey/delete", None, {})[0] == 404


def test_page_has_button_and_native_modal():
    assert 'id="surveybtn"' in PAGE and '<dialog id="survey" aria-labelledby="svtitle"' in PAGE
    assert "showModal()" in PAGE and 'role="dialog"' not in PAGE           # native modal — no hand-made role
    assert "overscroll-behavior: contain" in PAGE                          # page behind doesn't scroll
    assert "survey/status?job=" in PAGE and "Let's do survey step" in PAGE
