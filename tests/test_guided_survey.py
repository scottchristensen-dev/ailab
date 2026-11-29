"""🗺 Survey + 🧵 Threads in the Lab's Guided screen: passthrough routes, the dialog, the sidebar tab."""
from pathlib import Path

from ailab import guided as GD

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
PAGE = (WEB / "guided.html").read_text()
SIDE = (WEB / "chat-sidebar.js").read_text()


def test_routes_pass_through():
    assert {"survey/scope", "survey/status", "survey/last", "threads", "threads/one"} <= GD.GETS
    assert {"survey", "threads/continue"} <= GD.POSTS
    assert GD.SLOW["survey/scope"] >= 30


def test_unknown_routes_refused():
    assert GD.call("POST", "survey/delete", None, {})[0] == 404
    assert GD.call("POST", "threads/delete", None, {})[0] == 404


def test_survey_dialog_is_native_modal_and_fits_a_phone():
    assert '<dialog id="survey" aria-labelledby="svtitle"' in PAGE and "showModal()" in PAGE and 'role="dialog"' not in PAGE
    assert "overscroll-behavior: contain" in PAGE and "overflow-x: hidden" in PAGE and "#survey .row > * { min-width: 0; }" in PAGE
    assert "$('svsubj').oninput = svReset" in PAGE                         # new subject → old words gone
    assert "if ($('svadd').value.trim()) $('svaddbtn').click();" in PAGE  # typed word counts without ＋
    assert 'id="surveybtn"' not in PAGE                                    # 🗺 lives on each thread card now


def test_threads_tab_wired():
    assert "threads: {" in PAGE and "threads/continue" in PAGE and "onCheck: t => svOpen(t.name, true)" in PAGE
    assert '"🧵 Threads"' in SIDE and "▶ Continue" in SIDE and "Copy the continue phrase" in SIDE and "Check where this stands" in SIDE
    assert "#cs-q{min-width:0;width:0}" in SIDE and "min-width:44px" in SIDE   # every chip ≥ 44 px wide ("All") and "#cs-side .cs-top{padding-left:62px}" in SIDE and "line-clamp:2" in SIDE        # ☰ clear of ＋ New · 2-line waiting
    assert "m.role === 'context' && m.thread" in PAGE and "m.role === 'context')) return;" in PAGE
    assert "onReopen: t =>" in PAGE and "o.threads.onReopen(t)" in SIDE     # reopened thread chat → box filled too


def test_thread_link_from_hermes_home():
    assert "async function threadContinue(t)" in PAGE and "onContinue: threadContinue," in PAGE
    assert "const wantThread = qp.get('thread');" in PAGE and "await threadContinue({ key: wantThread" in PAGE
