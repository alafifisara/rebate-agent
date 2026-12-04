from datetime import date
from streamlit.testing.v1 import AppTest
from engine.data import load_rule_data
from engine.personas import persona_profile
from engine.plan import build_plan
from ui.render import plan_to_markdown
from config import ROOT

D = date(2026, 12, 7)
APP = str(ROOT / "app.py")  # AppTest resolves relative paths against this file, not the cwd

def test_header_and_disclaimer():
    at = AppTest.from_file(APP).run()
    assert not at.exception and any("RebateRoute" in t.value for t in at.title)
    assert any("Not affiliated with Mass Save" in c.value for c in at.caption)
def test_demo_persona_fills_panel():
    at = AppTest.from_file(APP).run()
    at.sidebar.button[0].click().run()
    assert any("$8,500" in m.value for m in at.markdown)
def test_markdown_sections():
    md = plan_to_markdown(build_plan(persona_profile("persona_2"), load_rule_data(), D))
    for h in ("You qualify for", "You could unlock", "Next steps", "Couldn't confirm"): assert h in md

# Beyond the plan
def test_markdown_section_order_and_amounts():
    md = plan_to_markdown(build_plan(persona_profile("persona_2"), load_rule_data(), D))
    heads = ["You qualify for", "You could unlock", "Next steps", "Couldn't confirm", "What we know"]
    assert [md.index(h) for h in heads] == sorted(md.index(h) for h in heads)
    assert "$2,250" in md and "$500" in md
def test_reset_clears_panel():
    at = AppTest.from_file(APP).run()
    at.sidebar.button[0].click().run()
    assert any('class="rr-chip"' in m.value for m in at.markdown)  # the demo's facts are listed under What we know
    reset = next(b for b in at.sidebar.button if b.label == "Reset")
    reset.click().run()
    assert not at.exception
    assert not any('class="rr-chip"' in m.value for m in at.markdown)
    assert len(at.chat_message) == 1  # just the greeting
def test_chat_turn_updates_panel_and_transcript():
    from tests.test_agent import FakeClient, text_msg, tool_use_msg
    at = AppTest.from_file(APP).run()
    at.session_state["client"] = FakeClient([
        tool_use_msg("update_profile", {"updates": [{"field": "town", "value": "Worcester"}]}), text_msg("Thanks!")])
    at.chat_input[0].set_value("I'm in Worcester").run()
    assert not at.exception
    assert [m.markdown[0].value for m in at.chat_message][-2:] == ["I'm in Worcester", "Thanks!"]
    assert any('class="rr-chip"' in m.value and "Worcester" in m.value for m in at.markdown)
def test_chat_api_error_shows_message_and_keeps_nothing():
    from tests.test_agent import APIConnectionErrorStub, FakeClient
    at = AppTest.from_file(APP).run()
    at.session_state["client"] = FakeClient([APIConnectionErrorStub()])
    at.chat_input[0].set_value("hello").run()
    assert any("Couldn't reach the assistant" in e.value for e in at.error)
    assert at.session_state["history"] == []
def test_not_a_fit_line_gives_reason_not_needs():
    from ui.render import _line_html
    plan = build_plan(persona_profile("persona_3"), load_rule_data(), D)
    whole = next(l for l in plan.not_eligible if l.rebate_id == "whole_home")
    for out in (_line_html(whole), plan_to_markdown(plan)):
        assert "Mass Save sponsor" in out and "Needs:" not in out

# Final review fixes
def test_negative_savings_reads_as_costing_more():
    from engine.savings import Assumptions, estimate_savings
    from ui.render import savings_sentence
    from tests.helpers import full
    a = Assumptions.load()
    p = full(heating_fuel="natural_gas", gas_utility="National Grid", annual_use_amount=800, annual_use_unit="therms")
    s = estimate_savings(p, a, None)
    assert s.annual_savings < 0
    text = savings_sentence(s)
    assert "more" in text and "$-" not in text and f"${round(-s.annual_savings):,}" in text
    md = plan_to_markdown(build_plan(p, load_rule_data(), D, lambda prof, hi: estimate_savings(prof, a, hi)))
    assert "$-" not in md
def test_up_to_amount_says_up_to():
    from ui.render import format_amount
    plan = build_plan(persona_profile("persona_4"), load_rule_data(), D)
    enh = next(l for l in plan.qualified + plan.eligible_if if l.rebate_id == "enhanced_whole")
    assert format_amount(enh) == "Up to $16,000"
def test_step_dates_not_repeated():
    md = plan_to_markdown(build_plan(persona_profile("persona_1"), load_rule_data(), D))
    assert md.count("December 31, 2026") == 1 and "Dec 31, 2026" not in md
def test_css_leaves_icon_font_alone():
    from ui.render import CSS
    assert ':not([data-testid="stIconMaterial"])' in CSS or '[class*="st-"]' not in CSS
