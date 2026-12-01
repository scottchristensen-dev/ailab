import json

from ailab import roster as R


def test_scout_override_and_undo(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_DATA", str(tmp_path))
    R._SCOUT_SEEN[0] = None
    e = next(x for x in R.ROSTER if x["provider"] == "openrouter")
    orig = e.get("_orig_id", e["id"])
    f = tmp_path / "modelscout" / "overrides.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"ailab_roster": {orig: "vendor/brand-new-9"}}))
    R.scout_sync()
    assert e["id"] == "vendor/brand-new-9" and e["scout"]
    ids, picks = R.arrange("openrouter", ["vendor/brand-new-9", "x/y"], live=True)
    assert ids[0] == "vendor/brand-new-9" or "vendor/brand-new-9" in picks
    f.write_text("{}")
    R._SCOUT_SEEN[0] = None
    R.scout_sync()
    assert e["id"] == orig and "scout" not in e
