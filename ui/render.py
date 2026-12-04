"""Render the rebate plan: as Streamlit elements for the panel, and as Markdown for the download."""
from html import escape

from config import QUESTION_ESTIMATE

from engine.plan import RebateLine, RebatePlan
from engine.rules import Outcome

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;600;750&display=swap');
html, body, .stMarkdown, .stChatMessage, [class*="st-"]:not([data-testid="stIconMaterial"]) { font-family: 'Public Sans', system-ui, sans-serif; }
h1 { font-weight: 750; letter-spacing: -0.01em; }
.rr-line { border-left: 4px solid #6B7A8C; padding: 0.35rem 0 0.35rem 0.8rem; margin: 0.4rem 0 0.8rem; }
.rr-line.ok { border-color: #1F6B54; }
.rr-line.if { border-color: #B7791F; }
.rr-line.no { border-color: #9AA6B2; color: #4A5868; }
.rr-amount { font-size: 1.35rem; font-weight: 750; font-variant-numeric: tabular-nums; }
.rr-badge { font-size: 0.8rem; font-weight: 600; margin-left: 0.5rem; }
.rr-line.ok .rr-badge { color: #1F6B54; } .rr-line.if .rr-badge { color: #8A5A12; } .rr-line.no .rr-badge { color: #4A5868; }
.rr-meta { font-size: 0.85rem; color: #4A5868; }
.rr-about { display: grid; grid-template-columns: max-content 1fr; gap: 0.25rem 1rem; margin: 0 0 0.8rem; font-size: 0.95rem; }
.rr-about dt { color: #4A5868; } .rr-about dd { margin: 0; font-weight: 600; }
</style>
"""

BADGE = {Outcome.ELIGIBLE: ("ok", "Qualifies"), Outcome.ELIGIBLE_IF: ("if", "Qualifies if…"),
         Outcome.NOT_ELIGIBLE: ("no", "Doesn't qualify")}
EMPTY_ABOUT = "Nothing yet. Your answers will show up here."
NOTHING_QUALIFIES = "Nothing qualifies yet."


def progress_text(plan: RebatePlan) -> str:
    answered, _ = plan.progress
    done = (f"{answered} of around {QUESTION_ESTIMATE} questions answered." if answered < QUESTION_ESTIMATE
            else f"{answered} questions answered, almost done.")
    return f"{done} Your rebates appear here once we're done."


def money(n: int) -> str:
    return f"${n:,}"


def format_amount(line: RebateLine) -> str:
    if line.amount is None:
        return line.formula
    lo, hi = line.amount
    text = money(lo) if lo == hi else f"{money(lo)}–{money(hi)}"
    return f"Up to {text}" if line.formula.lower().startswith("up to") else text


def savings_sentence(s, with_payback: bool = True) -> str:
    """One plain sentence for the rough savings estimate; heat pumps can cost more than cheap gas."""
    fuel, elec = money(round(s.current_cost)), money(round(s.heat_pump_cost))
    if s.annual_savings > 0:
        out = f"About **{money(round(s.annual_savings))} a year** less than today's heating fuel ({fuel} fuel vs {elec} electricity)."
        return out + (f" Payback about {s.payback_years:.1f} years after the rebate."
                      if with_payback and s.payback_years is not None else "")
    return (f"About **{money(round(-s.annual_savings))} a year** more than today's heating fuel ({fuel} fuel vs {elec} "
            "electricity) at current prices.")


def _line_md(l: RebateLine) -> list[str]:
    out = [f"- **{l.name}**: {format_amount(l)}" + ("" if l.outcome is Outcome.ELIGIBLE else f" ({BADGE[l.outcome][1]})")]
    if l.outcome is not Outcome.NOT_ELIGIBLE and l.amount is not None:
        out.append(f"  - {l.formula}")
    if l.outcome is Outcome.NOT_ELIGIBLE:  # the reason it fails; open questions don't matter then
        out += [f"  - {w}" for w in l.why]
    else:
        out += [f"  - Needs: {n}" for n in l.needs]
    out.append(f"  - Form: {l.form_name} ({l.form_url}). Source: {'; '.join(l.sources)}")
    return out


def plan_to_markdown(plan: RebatePlan) -> str:
    md = ["# Your heat pump rebate plan", "", "Not affiliated with Mass Save. 2026 program terms.", ""]
    for w in plan.warnings:
        md += [f"> {w}", ""]
    md.append("## You qualify for")
    lines = plan.qualified + plan.eligible_if
    md += [x for l in lines for x in _line_md(l)] or ["- Nothing confirmed yet."]
    if plan.not_eligible:
        md += ["", "Not a fit:"] + [x for l in plan.not_eligible for x in _line_md(l)]
    md += ["", "## You could unlock"]
    md += [f"- {u.action}" + (f" (+{money(u.amount)})" if u.amount else "") + f" Source: {u.source}" for u in plan.unlocks] or ["- Nothing extra to unlock right now."]
    md += ["", "## Next steps"]
    md += [f"{i}. **{s.title}**  \n   {s.detail}"  # dated steps already carry the date in their title
           for i, s in enumerate(plan.next_steps, 1)]
    md += ["", "## Couldn't confirm"]
    md += [f"- {u}" for u in plan.unconfirmed] or ["- Nothing outstanding."]
    if plan.savings is not None:
        s = plan.savings
        md += ["", "## Rough savings", f"- {savings_sentence(s, with_payback=False).replace('**', '')}",
               f"- Today's heating fuel: about {money(round(s.current_cost))} a year",
               f"- Heat pump electricity: about {money(round(s.heat_pump_cost))} a year ({round(s.heat_pump_kwh):,} kWh)"]
        if s.payback_years is not None:
            md.append(f"- Net cost after rebate {money(round(s.net_cost))}, payback about {s.payback_years:.1f} years")
        md += [f"- {n}" for n in s.notes]
    md += ["", "## What we know"] + ([f"- {k}: {v}" for k, v in plan.profile_chips] or ["- Nothing yet."])
    return "\n".join(md) + "\n"


def _line_html(l: RebateLine) -> str:
    cls, badge = BADGE[l.outcome]
    parts = [f'<div class="rr-line {cls}"><div><strong>{escape(l.name)}</strong><span class="rr-badge">{badge}</span></div>']
    if l.outcome is not Outcome.NOT_ELIGIBLE:
        parts.append(f'<div class="rr-amount">{escape(format_amount(l))}</div>')
        if l.amount is not None:
            parts.append(f'<div class="rr-meta">{escape(l.formula)}</div>')
    if l.outcome is Outcome.NOT_ELIGIBLE:  # the reason it fails; open questions don't matter then
        parts += [f'<div class="rr-meta">{escape(w)}</div>' for w in l.why]
    else:
        parts += [f'<div class="rr-meta">Needs: {escape(n)}</div>' for n in l.needs]
    parts.append(f'<div class="rr-meta">{escape(l.form_name)} · source: {escape("; ".join(l.sources))}</div></div>')
    return "".join(parts)


def about_html(plan: RebatePlan) -> str:
    rows = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in plan.profile_chips)
    return f'<dl class="rr-about">{rows}</dl>'


def render_plan(plan: RebatePlan, container) -> None:
    """About you fills in as answers come; the results appear only once the required questions are done."""
    c = container
    c.subheader("About you")
    if plan.profile_chips:
        c.markdown(about_html(plan), unsafe_allow_html=True)
    else:
        c.caption(EMPTY_ABOUT)
    if not plan.results_ready:
        c.caption(progress_text(plan))
        return

    for w in plan.warnings:
        c.warning(w)
    c.subheader("You qualify for")
    lines = plan.qualified + plan.eligible_if
    if lines:
        c.markdown("".join(_line_html(l) for l in lines), unsafe_allow_html=True)
    else:
        c.caption(NOTHING_QUALIFIES)
    if plan.not_eligible:
        exp = c.expander(f"Not a fit ({len(plan.not_eligible)})", expanded=not lines)
        exp.markdown("".join(_line_html(l) for l in plan.not_eligible), unsafe_allow_html=True)

    c.subheader("You could unlock")
    if plan.unlocks:
        c.markdown("\n".join(f"- {u.action}" + (f" **+{money(u.amount)}**" if u.amount else "") for u in plan.unlocks))
    else:
        c.caption("Nothing extra to unlock right now.")

    c.subheader("Next steps")
    if plan.next_steps:
        c.markdown("\n".join(
            f"{i}. **{s.title}**"
            for i, s in enumerate(plan.next_steps, 1)))
        c.expander("Step details").markdown("\n\n".join(f"**{s.title}.** {s.detail}" for s in plan.next_steps))

    c.subheader("Couldn't confirm")
    if plan.unconfirmed:
        c.markdown("\n".join(f"- {u}" for u in plan.unconfirmed))
    else:
        c.caption("Nothing outstanding.")

    if plan.savings is not None:
        s = plan.savings
        c.subheader("Rough savings")
        c.markdown(savings_sentence(s))
        c.caption("Rough estimate. " + " ".join(s.notes[1:]))
