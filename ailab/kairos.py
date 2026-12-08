"""🧭 Kairos slot for the Lab's own long jobs (character-project clips, M4 2026-12-08).

Kairos (~/hermes/forge/broker) is Scott's job broker on gandalf: submit → claim until granted → heartbeat → release.
Hermes imports it directly; the Lab reaches it the same way when ~/hermes is on disk (HERMES_ROOT overrides). When it
isn't importable (tests, another machine) the job runs straight and says so — Kairos never blocks a job that can't see it.
"""
from __future__ import annotations

import contextlib
import os
import sys
import threading
import time
from pathlib import Path

HEARTBEAT_S = 30
CLAIM_POLL_S = 10
NEED_LOCAL_VIDEO = {"vram_gb": 5, "ram_gb": 6, "threads": 4}      # gandalf's 6 GB card: a local clip is the heavy slot
NEED_BATCH_MARK = {"ram_gb": 1, "threads": 1}                  # a batch of local clips: Hermes books the card per clip itself
NEED_CLOUD_VIDEO = {"net": 1, "ram_gb": 1, "threads": 1}
NEED_FFMPEG = {"ram_gb": 1, "threads": 2}


def _broker():
    root = Path(os.environ.get("HERMES_ROOT") or Path.home() / "hermes")
    if not (root / "forge" / "broker" / "__init__.py").is_file():
        return None
    if str(root) not in sys.path:
        sys.path.append(str(root))
    try:
        from forge import broker                                 # noqa: PLC0415
        return broker
    except Exception:                                            # noqa: BLE001 — Kairos away = run straight
        return None


@contextlib.contextmanager
def slot(kind: str, title: str, need: dict, note=None, lane: int = 3, wait_s: int = 6 * 3600):
    """Hold a Kairos slot around a long job. Yields {'kairos': bool, 'id': str, 'waited': s}. note(text) tells the page why it waits."""
    B = _broker()
    info = {"kairos": False, "id": "", "waited": 0.0}
    if B is None:
        if note:
            note("🧭 Kairos not reachable from here — running straight")
        yield info
        return
    try:
        jid = B.submit(kind, lane=lane, need=need, owner="ailab", studio="character-projects", pausable=False, title=title[:80])
    except Exception as e:                                       # noqa: BLE001
        if note:
            note(f"🧭 Kairos refused the job ({str(e)[:80]}) — running straight")
        yield info
        return
    info["id"] = jid
    t0, last_why = time.time(), ""
    while True:
        got = None
        try:
            got = B.claim(jid)
        except Exception as e:                                   # noqa: BLE001
            if note:
                note(f"🧭 Kairos error ({str(e)[:80]}) — running straight")
            yield info
            return
        if got:
            break
        why = ""
        try:
            why = next((j.get("why", "") for j in B.status().get("jobs", []) if j.get("id") == jid), "")
        except Exception:                                        # noqa: BLE001
            pass
        if why != last_why and note:
            note(f"🧭 Waiting in Kairos: {why or 'queued'}")
            last_why = why
        if time.time() - t0 > wait_s:
            if note:
                note("🧭 Waited too long in Kairos — running anyway")
            break
        time.sleep(CLAIM_POLL_S)
    info.update(kairos=True, waited=round(time.time() - t0, 1))
    stop = threading.Event()

    def beat() -> None:
        while not stop.wait(HEARTBEAT_S):
            try:
                B.heartbeat(jid)
            except Exception:                                    # noqa: BLE001
                return
    threading.Thread(target=beat, daemon=True).start()
    state = "done"
    try:
        yield info
    except BaseException:
        state = "failed"
        raise
    finally:
        stop.set()
        try:
            B.release(jid, state)
        except Exception:                                        # noqa: BLE001
            pass
