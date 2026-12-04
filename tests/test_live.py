"""Live check: each persona's script against the real Claude API. Run with RUN_LIVE=1 pytest -m live."""
import os

import anthropic
import pytest

from agent.cli import run_persona, unsourced_dollars
from engine.data import load_rule_data
from engine.personas import load_personas, persona_profile
from engine.plan import build_plan

pytestmark = [pytest.mark.live,
              pytest.mark.skipif(os.environ.get("RUN_LIVE") != "1", reason="set RUN_LIVE=1 to call the real API")]

PERSONAS = load_personas()


def outcomes(plan):
    return {l.rebate_id: l.outcome for l in plan.qualified + plan.eligible_if + plan.not_eligible}


@pytest.mark.parametrize("pid", sorted(PERSONAS))
def test_persona_live(pid):
    if PERSONAS[pid].get("skip_unless_enhanced") and load_rule_data().rebates["enhanced_whole"].status != "active":
        pytest.skip("enhanced terms not sourced")
    st, texts, tool_results = run_persona(pid, anthropic.Anthropic())
    expected = build_plan(persona_profile(pid), st.data, st.today)
    assert outcomes(st.plan) == outcomes(expected)               # same verdicts per rebate_id
    assert unsourced_dollars(texts, tool_results, PERSONAS[pid]["script"]) == set()      # anti-goal: no invented dollars
