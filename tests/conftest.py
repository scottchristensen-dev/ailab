"""🔍 U3.3: the second look runs in its own thread and would take replies from the scripted fake models —
off for the suite; tests/test_codecheck.py turns it back on for itself."""
import os

os.environ.setdefault("AILAB_REVIEW_OFF", "1")
