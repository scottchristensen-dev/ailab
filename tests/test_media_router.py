"""🧭 Creator Studio P3 — one media router: content rules, plan, spend tiers (red then green)."""
from __future__ import annotations

import pytest

from ailab import media_router as R

ROWS = [
    {"id": "local/flux2-klein-4b", "provider": "local", "uncensored": True, "fits": True},
    {"id": "venice/lustify-v8", "provider": "venice", "uncensored": True, "usd_per_image": 0.01},
    {"id": "black-forest-labs/flux-3-image-klein", "usd_per_image": 0.014},
    {"id": "openai/gpt-image-2", "usd_per_image": None},
    {"id": "fal/fal-ai/stable-audio-25/text-to-audio", "kind": "sound"},
]


@pytest.fixture(autouse=True)
def data(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_DATA", str(tmp_path))


def test_row_shape_and_no_guessed_price():
    r = R.row(ROWS[3])
    assert r["provider"] == "openrouter" and r["usd"] is None and r["content"] == "sfw"
    assert R.row(ROWS[0])["usd"] == 0.0 and R.row(ROWS[0])["content"] == "any"
    assert R.row(ROWS[1])["content"] == "permissive" and R.row(ROWS[4])["provider"] == "fal"
    assert R.sfw_only(ROWS[4]) and not R.sfw_only(ROWS[1])


def test_kids_never_uncensored():
    ok, why = R.allowed(ROWS[1], "kids/drawings")
    assert not ok and "Kids" in why
    assert not R.allowed(ROWS[0], "kids")[0]
    assert R.allowed(ROWS[2], "kids")[0]
    p = R.plan("picture", ROWS[:4], folder="kids")
    assert p["pick"]["id"] == "black-forest-labs/flux-3-image-klein"
    assert {x["id"] for x in p["refused"]} == {"local/flux2-klein-4b", "venice/lustify-v8"}


def test_private_local_or_permissive_only():
    assert R.allowed(ROWS[0], "private")[0] and R.allowed(ROWS[1], "private/x")[0]
    ok, why = R.allowed(ROWS[2], "private")
    assert not ok and "Private" in why
    assert R.plan("picture", ROWS[2:4], folder="private")["pick"] is None


def test_plan_local_first_then_cheapest_and_recommends():
    p = R.plan("picture", ROWS[:4])
    assert p["pick"]["id"] == "local/flux2-klein-4b" and "free" in p["recommendation"]["why"]
    assert p["alternates"][-1]["id"] == "openai/gpt-image-2"            # unknown price goes last
    v = R.plan("picture", ROWS[:4], first="venice")
    assert v["pick"]["side"] == "cloud" and v["pick"]["id"] == "venice/lustify-v8"
    pin = R.plan("picture", ROWS[:4], pinned="openai/gpt-image-2")
    assert pin["pick"]["id"] == "openai/gpt-image-2" and "Your pick" in pin["recommendation"]["why"]
    assert R.plan("picture", ROWS[:4], folder="kids", pinned="venice/lustify-v8")["pick"] is None


def test_spend_job_and_production_tiers():
    assert R.check(0.5, "p1")["run"]
    c = R.check(1.20, "p1")
    assert c["ask"] and "$1" in c["why"]
    u = R.check(None, "p1")
    assert u["ask"] and "price" in u["why"]
    for i in range(5):
        R.record("p1", f"j{i}", 0.9, "queued" if i == 4 else "done")      # 4.50 counted, queue included
    assert R.check(0.4, "p1")["run"]
    over = R.check(0.6, "p1")
    assert over["ask"] and "queue counted" in over["why"]
    R.record("p1", "j4", 0.9, "failed")                                    # failed doesn't count
    assert R.check(0.6, "p1")["run"]


def test_only_scott_raises_and_approvals_are_single_use():
    with pytest.raises(R.RouterError):
        R.raise_limit("p2", 20, "partner")
    assert R.raise_limit("p2", 20, "owner")["limit"] == 20
    ap = {"id": "abc", "state": "approved", "page": "p2"}
    assert R.check(3.0, "p2", approval=ap)["run"]
    assert R.check(3.0, "p2", approval=ap)["ask"]                          # used once
    assert R.check(3.0, "p2", approval={"id": "zz", "state": "held", "page": "p2"})["ask"]
    assert R.check(3.0, "p2", approval={"id": "yy", "state": "approved", "page": "other"})["ask"]


def test_catalog_from_hermes_lists():
    calls = []
    def call(tool, args):
        calls.append(tool)
        return {"models": ROWS[:3]} if tool == "image_models" else {"models": [{"id": "venice/wan-2.7", "uncensored": True}]}
    pics = R.catalog(call, "picture")
    assert [r["id"] for r in pics] == [r["id"] for r in ROWS[:3]] and calls == ["image_models"]
    assert R.catalog(call, "video")[0]["provider"] == "venice"
    snd = R.catalog(call, "sound")
    assert {r["provider"] for r in snd} == {"fal", "localmusic"} and snd[0]["usd"] is None
    assert R.catalog(lambda *a: 1 / 0, "picture") == []
    with pytest.raises(R.RouterError):
        R.catalog(call, "3d")


def test_cloud_zero_price_is_unknown():
    assert R.row({"id": "google/gemini-2.5-flash-image", "usd_per_image": 0.0})["usd"] is None
    assert R.row({"id": "local/flux2-klein-4b"})["usd"] == 0.0
