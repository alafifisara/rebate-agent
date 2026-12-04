import pytest
from engine.data import load_rule_data
from engine.personas import load_personas, persona_profile
from engine.plan import build_plan

DATA = load_rule_data()
PERSONAS = load_personas()

def all_lines(plan):
    return plan.qualified + plan.eligible_if + plan.not_eligible

@pytest.mark.parametrize("pid", sorted(PERSONAS))
def test_persona(pid):
    p = PERSONAS[pid]
    if p.get("skip_unless_enhanced") and DATA.rebates["enhanced_whole"].status != "active":
        pytest.skip("enhanced terms not sourced")
    plan = build_plan(persona_profile(pid), DATA, p["today"])
    exp = p["expect"]
    lines = {l.rebate_id: l for l in all_lines(plan)}
    for rid, want in exp.get("lines", {}).items():
        assert rid in lines, f"{rid} not shown"
        line = lines[rid]
        assert line.outcome == want["outcome"], (rid, line.outcome)
        if "amount" in want:
            assert list(line.amount) == want["amount"]
        if "failed" in want:
            assert sorted(want["failed"]) == sorted(c for c in line.failed_ids)
        if "form_name_contains" in want:
            assert want["form_name_contains"] in line.form_name
    for rid in exp.get("absent", []):
        assert rid not in lines
    if "unlock_amounts" in exp:
        assert sorted(u.amount for u in plan.unlocks) == sorted(exp["unlock_amounts"])
    if "warnings_contain" in exp:
        assert any(exp["warnings_contain"] in w for w in plan.warnings)
    if "steps_count" in exp:
        assert len(plan.next_steps) == exp["steps_count"]
    if "step_title_contains" in exp:
        assert any(exp["step_title_contains"] in s.title for s in plan.next_steps)
    if "unconfirmed_contains" in exp:
        assert any(exp["unconfirmed_contains"] in u for u in plan.unconfirmed)
    if "next_question" in exp:
        assert plan.next_question == exp["next_question"]
