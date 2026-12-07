import json
from datetime import date
from types import SimpleNamespace

import anthropic
import pytest

from agent.loop import run_turn
from agent.tools import TOOLS, AgentState, dispatch

D = date(2026, 12, 7)

try:
    import httpx2 as _http
except ImportError:  # pragma: no cover
    import httpx as _http


def text_block(t): return SimpleNamespace(type="text", text=t)
def text_msg(t): return SimpleNamespace(content=[text_block(t)], stop_reason="end_turn")
def tool_use_msg(name, inp, id="tu_1"):
    return SimpleNamespace(content=[SimpleNamespace(type="tool_use", id=id, name=name, input=inp)], stop_reason="tool_use")

class APIConnectionErrorStub: pass
class BoomStub: pass

class _Stream:
    def __init__(self, msg): self.msg = msg
    def __enter__(self): return self
    def __exit__(self, *a): return False
    @property
    def text_stream(self): return iter([b.text for b in self.msg.content if b.type == "text"])
    def get_final_message(self): return self.msg

class FakeClient:
    def __init__(self, script):
        self.script, self.calls = list(script), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))
    def _stream(self, **kw):
        self.calls.append(kw)
        item = self.script.pop(0)
        if isinstance(item, APIConnectionErrorStub):
            raise anthropic.APIConnectionError(request=_http.Request("POST", "https://api.anthropic.com/v1/messages"))
        if isinstance(item, BoomStub):
            raise KeyboardInterrupt  # stands in for a Streamlit rerun / stop mid-turn
        return _Stream(item)


def test_run_turn_tool_then_text():
    client = FakeClient([tool_use_msg("update_profile", {"updates": [{"field": "heating_fuel", "value": "oil"}]}), text_msg("Got it.")])
    st, hist, plans = AgentState.create(D), [], []
    run_turn(client, st, hist, "I heat with oil", on_text=lambda t: None, on_plan=plans.append)
    assert st.profile.heating_fuel == "oil" and len(plans) == 1
    assert [m["role"] for m in hist] == ["user", "assistant", "user", "assistant"]
    assert hist[2]["content"][0]["type"] == "tool_result"
def test_dispatch_update_profile_error_is_flagged():
    content, is_error = dispatch("update_profile", {"updates": [{"field": "heating_fuel", "value": "wood"}]}, AgentState.create(D))
    assert is_error and "heating_fuel" in json.loads(content)["errors"][0]
def test_dispatch_lookup_and_search():
    st = AgentState.create(D)
    assert json.loads(dispatch("lookup_utility", {"town": "Worcester"}, st)[0])["found"] is True
    assert json.loads(dispatch("search_documents", {"query": "tenant permission payee"}, st)[0])[0]["page"] == 4
def test_run_turn_rolls_back_on_api_error():
    client = FakeClient([tool_use_msg("update_profile", {"updates": [{"field": "town", "value": "Lowell"}]}), APIConnectionErrorStub()])
    st, hist = AgentState.create(D), [{"role": "user", "content": "hi"}, {"role": "assistant", "content": [text_block("Hello")]}]
    with pytest.raises(anthropic.APIError): run_turn(client, st, hist, "Lowell", lambda t: None, lambda p: None)
    assert len(hist) == 2 and st.profile.town is None
def test_request_params():
    client = FakeClient([text_msg("hi")]); run_turn(client, AgentState.create(D), [], "hi", lambda t: None, lambda p: None)
    kw = client.calls[0]
    assert kw["model"] == "claude-opus-5-5" and kw["fallbacks"] == "default" and kw["output_config"] == {"effort": "medium"} and "thinking" not in kw

# Beyond the plan
def test_run_turn_rolls_back_on_interrupt():
    client = FakeClient([tool_use_msg("update_profile", {"updates": [{"field": "town", "value": "Lowell"}]}), BoomStub()])
    st, hist = AgentState.create(D), []
    with pytest.raises(KeyboardInterrupt): run_turn(client, st, hist, "Lowell", lambda t: None, lambda p: None)
    assert hist == [] and st.profile.town is None
def test_refusal_message():
    out = []
    client = FakeClient([SimpleNamespace(content=[], stop_reason="refusal")])
    run_turn(client, AgentState.create(D), [], "x", out.append, lambda p: None)
    assert "heat pump rebates" in "".join(out)
def test_tools_strict_and_closed():
    assert {t["name"] for t in TOOLS} == {"update_profile", "lookup_utility", "search_documents"}
    assert all(t["strict"] is True and t["input_schema"]["additionalProperties"] is False for t in TOOLS)
def test_unknown_tool_is_error():
    assert dispatch("rm_rf", {}, AgentState.create(D))[1] is True
def test_search_result_carries_cite_as():
    hits = json.loads(dispatch("search_documents", {"query": "tenant permission rebate payee rental"}, AgentState.create(D))[0])
    assert hits[0]["cite_as"] == "Residential Air Source Heat Pump Rebate Form (2026), p.4"

# Final review fixes
def test_cut_off_reply_leaves_no_orphan_tool_use():
    msg = SimpleNamespace(content=[text_block("Let me check"), SimpleNamespace(type="tool_use", id="tu_9", name="lookup_utility", input={"town": "Lowell"})],
                          stop_reason="max_tokens")
    hist = []
    run_turn(FakeClient([msg]), AgentState.create(D), hist, "Lowell", lambda t: None, lambda p: None)
    ids = [b.id for m in hist if m["role"] == "assistant" for b in m["content"] if b.type == "tool_use"]
    answered = [b["tool_use_id"] for m in hist if m["role"] == "user" and isinstance(m["content"], list) for b in m["content"]]
    assert ids == ["tu_9"] and answered == ["tu_9"]
def test_dispatch_keeps_profile_when_rebuild_fails(monkeypatch):
    import agent.tools as tools
    st = AgentState.create(D)
    monkeypatch.setattr(tools, "build_plan", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    content, is_error = dispatch("update_profile", {"updates": [{"field": "town", "value": "Lowell"}]}, st)
    assert is_error and st.profile.town is None


class FakeProxyClient:
    """A client pointed at a gateway such as MIT's Parley: run_turn must not stream through it."""
    def __init__(self, script):
        self.script, self.calls, self.base_url = list(script), [], "https://parley.api.mit.edu"
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create, stream=self._no_stream))
    def _create(self, **kw):
        self.calls.append(kw)
        return self.script.pop(0)
    def _no_stream(self, **kw):
        raise AssertionError("streamed through a proxy")

def test_run_turn_through_proxy_asks_for_whole_reply():
    client = FakeProxyClient([tool_use_msg("update_profile", {"updates": [{"field": "town", "value": "Worcester"}]}),
                              text_msg("Thanks!")])
    st, hist, shown = AgentState.create(D), [], []
    run_turn(client, st, hist, "I'm in Worcester", on_text=shown.append, on_plan=lambda p: None)
    assert st.profile.town == "Worcester" and "".join(shown) == "Thanks!" and len(client.calls) == 2
