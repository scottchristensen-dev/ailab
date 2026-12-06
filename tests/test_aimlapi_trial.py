"""2026-12-06 AI/ML API Qwen4 trial: settings found by real calls on gandalf."""
from unittest import mock

from ailab import picture, transport
from ailab.providers.openai_compat import OpenAICompat


def test_aimlapi_skips_thinking():
    p = OpenAICompat("aimlapi", transport=lambda *a, **k: {})
    assert p.extra_body() == {"reasoning_effort": "none"}


def test_aimlapi_writer_gets_4000_tokens_others_keep_300():
    assert picture.WRITER_MAX_TOKENS["aimlapi"] == 4000
    assert picture.WRITER_MAX_TOKENS.get("venice", 300) == 300


def test_aimlapi_host_waits_300s_other_hosts_120s():
    seen = []

    class R:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b"{}"

    def fake(req, timeout):
        seen.append(timeout)
        return R()

    with mock.patch.object(transport.urllib.request, "urlopen", fake):
        transport.http_json("GET", "https://api.aimlapi.com/v1/models")
        transport.http_json("GET", "https://api.venice.ai/api/v1/models")
    assert seen == [300, 120]
