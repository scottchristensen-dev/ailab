"""🛠 Lab upgrade U3.4 (2026-12-01): the builder's action as one forced tool call (Claude by default), plain JSON otherwise."""
from __future__ import annotations

import json

from ailab import agent
from ailab.mcp_client import HermesRefused
from ailab.providers.base import ChatResult
from ailab.providers.claude import Claude as ClaudeProvider
from ailab.providers.openai_compat import OpenAICompat as OpenAICompatProvider
from tests.test_agent import Base, Brain, act
from tests.test_server import Srv


class ToolBrain(Brain):
    """A model that answers through the tool when it gets one; `refuse` = Hermes before its restart."""
    def __init__(self, replies, refuse=False):
        super().__init__(replies)
        self.refuse, self.tools = refuse, []

    def chat(self, project, prov, model, msgs, max_tokens=1024, cap_usd=None, task="", tool=None):
        self.tools.append(tool)
        if tool and self.refuse:
            raise HermesRefused("bad_args", "unknown argument tool")
        r = super().chat(project, prov, model, msgs, max_tokens, cap_usd, task)
        if tool:
            return ChatResult(json.dumps(json.loads(r.text)), prov, model, 10, 5, r.usd, True, {"tool_used": True})
        return r


BUILD = [act(action="write", path="a.txt", content="x", why="w"), act(action="run", cmd="cat a.txt", why="c"),
         act(action="done", summary="ok")]


class InTheBuilder(Base):
    def run_claude(self, brain):
        from ailab import config
        brain.mcp = None
        r = agent.Run(brain, config.load({"mode": "standalone"}), self.project, "claude", "claude-x", "do it")
        r.loop()
        return r

    def test_claude_gets_the_tool(self):
        b = ToolBrain(BUILD)
        r = self.run_claude(b)
        self.assertEqual(r.state, "done", r.why)
        self.assertTrue(all(t and t["name"] == "act" for t in b.tools))
        self.assertEqual(r.native_used, 3)
        self.assertEqual(r.view()["native"], {"used": 3, "off": False, "on": True})

    def test_refused_tool_falls_back_to_plain_json(self):
        b = ToolBrain(BUILD, refuse=True)
        r = self.run_claude(b)
        self.assertEqual(r.state, "done", r.why)
        self.assertTrue(r.native_off)
        self.assertEqual(b.tools[0]["name"], "act")
        self.assertTrue(all(t is None for t in b.tools[1:]))                    # asked once, then plain for the rest

    def test_other_providers_unchanged(self):
        r = self.run_agent(Brain(BUILD))                                          # openrouter: no tool kw at all
        self.assertEqual(r.state, "done")
        self.assertFalse(r.view()["native"]["on"])



def test_claude_provider_forced_tool():
    sent = []
    def t(method, url, headers, body):
        sent.append(body)
        return {"model": "claude-x", "usage": {"input_tokens": 3, "output_tokens": 2},
                "content": [{"type": "tool_use", "name": "act", "input": {"action": "read", "path": "a.js"}}]}
    r = ClaudeProvider(t).chat("claude-x", [{"role": "user", "content": "hi"}], 100, "k", tool=agent.ACT_TOOL)
    assert sent[0]["tool_choice"] == {"type": "auto"} and sent[0]["system"][-1]["text"].startswith("Answer by calling the act tool") and sent[0]["tools"][0]["input_schema"]["required"] == ["action"]
    assert agent.parse_action(r.text) == {"action": "read", "path": "a.js"} and r.raw["tool_used"] is True
    r2 = ClaudeProvider(t).chat("claude-x", [{"role": "user", "content": "hi"}], 100, "k")
    assert "tools" not in sent[1] and "tool_used" not in r2.raw


def test_openai_provider_forced_tool():
    sent = []
    def t(method, url, headers, body):
        sent.append(body)
        return {"model": "m", "usage": {}, "choices": [{"message": {"content": None, "tool_calls": [
            {"type": "function", "function": {"name": "act", "arguments": '{"action": "done", "summary": "s"}'}}]}}]}
    r = OpenAICompatProvider("openrouter", t).chat("m", [{"role": "user", "content": "hi"}], 100, "k", tool=agent.ACT_TOOL)
    assert sent[0]["tool_choice"] == {"type": "function", "function": {"name": "act"}}
    assert agent.parse_action(r.text)["action"] == "done" and r.raw["tool_used"] is True


class Probe(Srv):
    flags = {"router": False, "agent": True}

    def test_probe_reports_without_breaking(self):
        code, d, _ = self.req("/api/agent/toolprobe?provider=openrouter&model=m1")
        self.assertEqual((code, d["ok"]), (200, True))
        self.assertFalse(d["works"])                                              # the fake lab takes no tool → a clear "no"
        code, d, _ = self.req("/api/agent/toolprobe?provider=openrouter")
        self.assertEqual(code, 400)


def test_per_model_switch():
    from ailab import config
    class R:                                                                  # just enough of a Run for _act_tool
        _act_tool = agent.Run._act_tool
        native_off = False
        cfg = config.load({})
    r = R()
    for prov, model, on in [("claude", "anything", True), ("openrouter", "deepseek/deepseek-v4.1-flash", True),
                            ("openrouter", "z-ai/glm-5.3", True), ("openrouter", "some/other-model", False), ("ollama", "qwen3.5:9b", False)]:
        r.provider, r.model = prov, model
        assert (r._act_tool() is not None) is on, (prov, model)
