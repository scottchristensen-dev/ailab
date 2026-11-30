"""🗂 Sessions S3–S5 in the Guided sidebar: one list (chats + threads), filters, timeline, live status."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from ailab import guided as GD

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "ailab" / "web"
SIDE = (WEB / "chat-sidebar.js").read_text()
PAGE = (WEB / "guided.html").read_text()


def _ver(html):                      # cache-bust number only ever goes up — any bump is fine
    import re
    m = re.search(r"/chat-sidebar\.js\?v=(\d+)", html)
    return int(m.group(1)) if m else 0


def test_routes_pass_through():
    assert {"sessions", "session/timeline"} <= GD.GETS and "meta" in GD.POSTS


def test_page_wires_one_list():
    assert "sessions: { onUnnamed: () => backfillPanel() }" in PAGE and _ver(PAGE) >= 7
    assert "s.status_why" in PAGE                                    # the session chip says why the status changed
    assert 'o.get("session/timeline?' in SIDE and '"sessions?days=30' in SIDE and "load(true)" in SIDE
    assert _ver((WEB / "improve.html").read_text()) >= 7   # Improve keeps its plain chat list


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_sidebar_runs_one_list_filters_timeline_status():
    r = subprocess.run(["node", str(ROOT / "tests" / "sidebar_sessions_smoke.js")], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr[-2000:]
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["tabs"] == 0 and o["cards"] == 2 and o["first"].startswith("sessions?days=30")
    assert o["statusChip"] and o["noZero"] and o["pills"] == ["⏳ Waiting on you", "🔨 Building"]
    assert "status=Waiting%20on%20you" in o["statusCall"] and "kind=claude" in o["kindCall"] and "kind=lab" in o["first"]   # 🤖 2026-11-30: Lab work by default, Claude work behind its chip
    assert o["timelineCall"] == "session/timeline?id=20261129-aaaa" and o["events"] == 3 and o["phrase"]
    assert any("Status" in x for x in o["menu"]) and o["statusMenu"] == 6
    assert json.loads(o["metaCall"].split(" ", 2)[2]) == {"status": "Parked", "id": "20261129-aaaa"}
    assert o["log"] == ["continue show-me", "check Show me", "open 20261129-bbbb", "open 20261129-aaaa", "unnamed"] and o["unnamed"] and o["hiddenWhileFiltered"]
    assert o["testsLine"] and o["testsCall"].endswith("&tests=1")
