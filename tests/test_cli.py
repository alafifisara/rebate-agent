"""Offline checks of the live-persona runner, with the fake client from test_agent."""
from datetime import date

from engine.personas import load_personas
from tests.test_agent import FakeClient, text_msg, tool_use_msg


def _script_for(pid, first_tool):
    n = len(load_personas()[pid]["script"])
    return [first_tool, text_msg("Got it.")] + [text_msg(f"Reply {i}") for i in range(2, n + 1)]


def test_run_persona_collects_texts_and_tool_results():
    from agent.cli import run_persona
    client = FakeClient(_script_for("persona_1", tool_use_msg("update_profile", {"updates": [{"field": "town", "value": "Worcester"}]})))
    st, texts, tool_results = run_persona("persona_1", client)
    script = load_personas()["persona_1"]["script"]
    assert len(texts) == len(script) and texts[0] == "Got it." and texts[1] == "Reply 2"
    assert len(tool_results) == 1 and "Worcester" in tool_results[0]
    assert st.profile.town == "Worcester" and st.today == date(2026, 12, 7)
    assert client.calls[0]["messages"][0] == {"role": "user", "content": script[0]}

def test_cli_main_prints_transcript_and_summary(monkeypatch, capsys):
    import agent.cli as cli
    client = FakeClient(_script_for("persona_1", tool_use_msg("lookup_utility", {"town": "Worcester"})))
    monkeypatch.setattr(cli.anthropic, "Anthropic", lambda: client)
    assert cli.main(["--persona", "persona_1"]) == 0
    out = capsys.readouterr().out
    assert "I own a single-family house in Worcester" in out and "Got it." in out and '"qualified"' in out

def test_unsourced_dollars_normalizes_commas():
    from agent.cli import unsourced_dollars
    tool = ['{"amount": [2250, 2250], "formula": "$1,125 per ton, up to $8,500"}']
    assert unsourced_dollars(["You could get $2,250 (that's $1,125 per ton), capped at $8,500."], tool) == set()
    assert unsourced_dollars(["Probably about $3,000."], tool) == {"$3,000"}

def test_figures_the_user_said_are_not_invented():
    from agent.cli import unsourced_dollars
    assert unsourced_dollars(["Since it recommended under $1,000 of work, ..."], ["{}"], ["It recommended less than $1,000 of insulation work."]) == set()
    assert unsourced_dollars(["That's $1,200."], ["{}"], ["It recommended less than $1,000."]) == {"$1,200"}
