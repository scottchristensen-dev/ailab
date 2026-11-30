"""🔧 M6 (2026-11-30): the Lab knows the Decompiler when a chat names it."""
from ailab import toolknow


def test_decompiler_guide_found_by_words():
    for q in ("how do I decompile this APK?", "use the decompiler on my exe", "how does this program work inside"):
        t = toolknow.for_ask(q)
        assert "Start here" in t and "never runs" in t, q
    assert toolknow.for_ask("make me a picture of a cat") == ""
    assert {"tool": "Decompiler", "page": "/decompiler"} in toolknow.catalog()
