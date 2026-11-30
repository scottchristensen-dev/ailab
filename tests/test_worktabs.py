"""🗂 Work tabs W1+W2 (Scott 2026-11-30): the open-work strip at the top of 🧭 Guided / 🛠 Improve."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "ailab" / "web"


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_strip_groups_dots_close_move():
    r = subprocess.run(["node", str(ROOT / "tests" / "worktabs_smoke.js")], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr[-2000:]
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["mounted_top"] and o["one_tab_hidden"] and o["shown"]
    assert o["tab_order"] == "acbdfresh"                                    # newest first, one project's tabs together
    assert o["groups"] == ["● hermes", "■ erasmus", "🎨 Content", "○ No project"]
    assert o["active"] == "a" and set(o["dots"]) == {"b", "c"}             # changed while away · Waiting on you
    assert o["colour"] == "#3B5A44"
    assert o["gone_dropped"] and o["fresh_kept"]
    assert o["open_same"] == "open b" and o["open_cross"] == "/improve?chat=c"
    assert o["after_close"] == "abcfresh" and o["closed_no_post"]           # × closes the tab only
    assert o["menu_items"][1] == "● hermes"
    assert o["move_post"] == 'POST meta {"id":"b","project":"hermes"}'
    assert o["cap8"] == 8


@pytest.mark.parametrize("page", ["guided.html", "improve.html"])
def test_pages_load_and_feed_the_strip(page):
    s = (WEB / page).read_text()
    assert "/work-tabs.js" in s and "WorkTabs.mount(" in s and "WorkTabs.touch(" in s
