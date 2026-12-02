"""Direct Claude API (Messages). Prices come from config — /v1/models carries none."""
from __future__ import annotations

import json

from .base import ChatResult, Provider


class Claude(Provider):
    name = "claude"
    key_name = "claude"

    def __init__(self, transport, base_url: str | None = None, **kw):
        super().__init__(transport, **kw)
        self.base_url = (base_url or "https://api.anthropic.com/v1").rstrip("/")

    def _headers(self, key: str | None) -> dict:
        return {"x-api-key": key or "", "anthropic-version": "2023-06-01"}

    def list_models(self, key):
        data = self.t("GET", f"{self.base_url}/models?limit=100", self._headers(key), None).get("data", [])
        return [{"id": m["id"], "name": m.get("display_name") or m["id"]} for m in data if m.get("id")]

    def chat(self, model, messages, max_tokens, key, listed=None, tool=None) -> ChatResult:
        system = "\n\n".join(str(m["content"]) for m in messages if m.get("role") == "system")
        body = {"model": model, "max_tokens": max_tokens,
                "messages": [m for m in messages if m.get("role") != "system"]}
        if system:
            # token standard §11.2 (2026-11-27): the system block is the stable prefix (rules + Mind always-block),
            # so mark it for the 5-minute cache. Below the model's minimum size the API simply doesn't cache it.
            body["system"] = [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
        if tool:                                                  # 🛠 U3.4 forced tool
            body["tools"] = [{"name": tool["name"], "description": tool.get("description", ""), "input_schema": tool["input_schema"]}]
            body["tool_choice"] = {"type": "auto"}              # 5.5 models 400 on a forced choice (2026-12-01 live)
            body.setdefault("system", []).append({"type": "text", "text": f"Answer by calling the {tool['name']} tool once."})
        r = self.t("POST", f"{self.base_url}/messages", self._headers(key), body)
        u = r.get("usage") or {}
        ti, to = int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
        cr, cw = int(u.get("cache_read_input_tokens") or 0), int(u.get("cache_creation_input_tokens") or 0)
        pin, pout, priced = self.price(model, listed)
        usd = ti * pin + to * pout + cw * pin * 1.25 + cr * pin * read_mult(model)
        text = "".join(b.get("text", "") for b in r.get("content") or [] if b.get("type") == "text")
        if tool:
            tu = next((b for b in r.get("content") or [] if b.get("type") == "tool_use"), None)
            r = {**r, "tool_used": tu is not None}
            if tu is not None:
                text = json.dumps(tu.get("input") or {})
        return ChatResult(text, self.name, r.get("model") or model, ti, to, round(usd, 6), priced, r, cr, cw)


def read_mult(model: str) -> float:
    """Cache-read price as a share of base input (platform.claude.com pricing, verified 2026-11-27)."""
    m = str(model or "")
    if "fable" in m or "mythos" in m:
        return 0.025
    if "opus-5-5" in m or "sonnet-5-5" in m:
        return 0.05
    return 0.1
