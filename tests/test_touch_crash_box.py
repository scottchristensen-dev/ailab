"""📱 A crash / ANR box on the phone gets closed instead of killing the run (2026-12-09 M8).

The Iris menus touch run died on "Speech Services by Google keeps stopping": the box covered the WebView, so
webview_bottom() found no page and the whole test quit with ui-dump-no-webview.xml. Google's speech service had
died; Iris was fine underneath. These checks are pure — no phone, no adb, no emulator."""
import sys
import types
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
ARGUS_TITLE = "Speech Services by Google keeps stopping"


def node(**attrs) -> str:
    return "<node " + " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items()) + " />"


def dump(*nodes: str) -> str:
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?><hierarchy rotation="0">' + "".join(nodes) + "</hierarchy>"


def crash_box(title: str = ARGUS_TITLE, close: str = "Close app") -> str:
    """The shape Argus really produced: the title's text= comes BEFORE its resource-id=."""
    return dump(node(text=title, resource_id="android:id/alertTitle", **{"class": "android.widget.TextView"}),
                node(text="App info", resource_id="android:id/button2", bounds="[137,1200][500,1300]"),
                node(text=close, resource_id="android:id/button1", bounds="[600,1200][900,1300]"))


@pytest.fixture
def GF(monkeypatch):
    """guided_focus_touch with its phone helpers stubbed out, so the dump reading is testable off-phone."""
    taps: list[tuple] = []
    stub = types.ModuleType("guided_touch")
    stub.OUT = Path("/tmp/m8-not-used")
    stub.TG = types.SimpleNamespace(_adb=lambda *a, **k: taps.append(a))
    stub.ev = stub.check = stub.wait_for = stub.shot = lambda *a, **k: None
    monkeypatch.setitem(sys.modules, "guided_touch", stub)
    monkeypatch.syspath_prepend(str(TOOLS))
    sys.modules.pop("guided_focus_touch", None)
    import guided_focus_touch as mod
    mod.taps = taps
    yield mod
    sys.modules.pop("guided_focus_touch", None)


def test_the_argus_crash_box_is_recognised(GF):
    assert GF.crash_dialog(crash_box()) == ARGUS_TITLE


def test_an_ordinary_alert_is_not_a_crash_box(GF):
    permission = dump(node(text="Allow Iris to record audio?", resource_id="android:id/alertTitle"))
    assert GF.crash_dialog(permission) == ""
    assert GF.dismiss_crash(permission) is False


def test_page_text_saying_has_stopped_is_not_a_crash_box(GF):
    """Only android:id/alertTitle counts — a page inside the WebView may legitimately say it."""
    page = dump(node(text="Recording has stopped", resource_id="", **{"class": "android.view.View"}))
    assert GF.crash_dialog(page) == ""


def test_a_torn_dump_is_not_a_crash_box(GF):
    assert GF.crash_dialog("<hierarchy><node text=") == ""
    assert GF._text_bounds("<hierarchy><node text=", "Close app") is None


def test_close_app_is_found_whatever_the_attribute_order(GF):
    assert GF._text_bounds(crash_box(), "Close app") == (600, 1200, 900, 1300)
    reordered = dump(node(bounds="[600,1200][900,1300]", text="Close app"))
    assert GF._text_bounds(reordered, "Close app") == (600, 1200, 900, 1300)
    assert GF._text_bounds(crash_box(), "Nope") is None


def test_another_apps_crash_box_is_closed_in_the_middle_of_close_app(GF):
    assert GF.dismiss_crash(crash_box()) is True
    assert GF.taps == [("shell", "input", "tap", "750", "1250")]       # the button's centre, not its corner


def test_ok_is_tapped_when_there_is_no_close_app_button(GF):
    assert GF.dismiss_crash(crash_box(close="OK")) is True
    assert GF.taps == [("shell", "input", "tap", "750", "1250")]


def test_a_box_with_no_button_we_know_is_left_alone(GF):
    odd = dump(node(text=ARGUS_TITLE, resource_id="android:id/alertTitle"),
               node(text="Send feedback", bounds="[1,1][2,2]"))
    assert GF.dismiss_crash(odd) is False and GF.taps == []


def test_our_own_crash_box_is_never_closed(GF):
    """Closing Iris's own box would end the run — the caller has to say so instead, not tap it away."""
    GF.OURS = "Iris"
    assert GF.dismiss_crash(crash_box("Iris keeps stopping")) is None
    assert GF.taps == []                                              # nothing was tapped
    assert GF.dismiss_crash(crash_box()) is True                      # another app's box still gets closed


def test_ours_is_empty_by_default_so_the_focus_test_is_unchanged(GF):
    assert GF.OURS == ""
    assert GF.dismiss_crash(crash_box("Chrome keeps stopping")) is True


def test_every_crash_wording_android_uses(GF):
    for w in ("keeps stopping", "has stopped", "stopped working", "isn’t responding", "isn't responding"):
        assert GF.crash_dialog(crash_box(f"Some App {w}")) != "", w


ADB_TAIL = "UI hierchary dumped to: /dev/tty\n"       # adb's own closing line, typo and all


def test_the_line_adb_prints_after_the_dump_is_ignored(GF):
    """What the first cut of M8 got wrong: a strict XML read failed on adb's trailing line with "junk after
    document element", so the REAL box read as "no crash box" and the run would have died exactly as before."""
    noisy = crash_box() + ADB_TAIL
    assert GF.crash_dialog(noisy) == ARGUS_TITLE
    assert GF._text_bounds(noisy, "Close app") == (600, 1200, 900, 1300)
    assert GF.dismiss_crash(noisy) is True


def test_xml_only_keeps_just_the_hierarchy(GF):
    assert GF._xml_only(crash_box() + ADB_TAIL).endswith("</hierarchy>")
    assert GF._xml_only("nothing like a dump here") == ""


def test_a_dump_cut_off_mid_tag_is_not_a_crash_box(GF):
    half = crash_box()[: len(crash_box()) // 2]
    assert GF.crash_dialog(half) == "" and GF.dismiss_crash(half) is False
