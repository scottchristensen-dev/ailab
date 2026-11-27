"""M2 check 2026-11-27: the code agent's image_make goes local first, labelled, paid only when allowed."""
from ailab import agent as A, picture_route as R


class _MCP:
    def __init__(self, rows): self.rows = rows
    def call(self, tool, args=None):
        assert tool == "image_models"
        return {"models": self.rows}


class _Lab:
    def __init__(self, rows): self.mcp = _MCP(rows)


class _Ag:
    def __init__(self, rows, paid=False):
        self.lab, self.cfg, self.project = _Lab(rows), {"agent_paid_pictures": paid}, {"id": "p1"}


def setup_function(_):
    R.forget()


def test_no_model_goes_local_and_labelled():
    a = A._agent_picture_args(_Ag([{"id": "local/flux2-klein-4b"}]), {"prompt": "a cat"})
    assert a["model"] == "local/flux2-klein-4b" and a["task"] == "lab-agent:p1"


def test_paid_model_swapped_to_local_when_paid_off():
    a = A._agent_picture_args(_Ag([{"id": "local/juggernaut-xl-v9"}]), {"prompt": "x", "model": "black-forest-labs/flux-3-image-klein"})
    assert a["model"] == "local/juggernaut-xl-v9"


def test_no_local_and_paid_off_refuses_plainly():
    a = A._agent_picture_args(_Ag([]), {"prompt": "x"})
    assert "Nothing was sent" in a["error"]


def test_paid_allowed_keeps_his_model():
    a = A._agent_picture_args(_Ag([{"id": "local/flux2-klein-4b"}], paid=True), {"prompt": "x", "model": "black-forest-labs/flux-3-image-klein"})
    assert a["model"] == "black-forest-labs/flux-3-image-klein" and a["task"] == "lab-agent:p1"


def test_paid_allowed_no_local_passes_through():
    a = A._agent_picture_args(_Ag([], paid=True), {"prompt": "x"})
    assert "error" not in a and "model" not in a


def test_local_model_kept():
    a = A._agent_picture_args(_Ag([]), {"prompt": "x", "model": "local/pony-v6-xl"})
    assert a["model"] == "local/pony-v6-xl"
