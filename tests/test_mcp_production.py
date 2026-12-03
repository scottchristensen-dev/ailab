"""🧭 Creator Studio P3 M5: every Lab make carries its Production + folder."""
from ailab import mcp_client as MC


def test_lab_makes_carry_their_production():
    a = MC.with_production({"task": "lab-video:p7", "prompt": "x"})
    assert a["production"] == "lab:p7" and a["prompt"] == "x"
    assert MC.with_production({"task": "lab-art:p7", "production": "mine"})["production"] == "mine"
    assert "production" not in MC.with_production({"task": "chat", "prompt": "x"})


def test_call_injects_only_for_make_tools():
    sent = []

    def t(method, url, headers, msg):
        sent.append(msg["params"])
        return {"result": {"structuredContent": {"ok": True}}}
    c = MC.HermesMCP("http://x", "/dev/null", t)
    c._token = lambda: "t"
    c.call("image_make", {"task": "lab-picture:p1"})
    c.call("job_get", {"task": "lab-picture:p1"})
    assert sent[0]["arguments"]["production"] == "lab:p1" and "production" not in sent[1]["arguments"]


def test_agent_never_passes_a_spend_approval():
    import inspect
    from ailab import agent
    src = inspect.getsource(agent)
    assert '"owner_tap", "spend_ok", "spend_quiet"' in src
