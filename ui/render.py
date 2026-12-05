"""Render the rebate plan: as Streamlit elements for the panel, and as Markdown for the download."""
from html import escape

from config import APP_NAME, QUESTION_ESTIMATE, ROOT

from engine.plan import RebateLine, RebatePlan
from engine.rules import Outcome

ASSETS = ROOT / "ui" / "assets"
MARK_SVG = ASSETS / "mark.svg"
LOGO_SVG = ASSETS / "logo.svg"

# Palette, font and shapes follow a warm terracotta-and-cream look: DM Sans, white cards on cream, soft shadows.
# The theme in .streamlit/config.toml sets the font and base colours; this CSS styles the custom pieces.
CSS = """
<style>
:root {
  --rr-brand: #C0543A; --rr-brand-hover: #9A432E; --rr-brand-tint: #FFF0EC; --rr-brand-soft: #FFD1C5;
  --rr-brown: #6D3311; --rr-cream: #F9F4F1; --rr-sand: #E2D6CF;
  --rr-text: #302E2D; --rr-weak: #535353; --rr-weaker: #868686;
  --rr-ok: #1B7A43; --rr-ok-tint: #E9F7EF; --rr-if: #9B7400; --rr-if-tint: #FFF8E6; --rr-if-accent: #FBBD00;
  --rr-neutral: #F9F9F9; --rr-line: #ECECEC;
  --rr-shadow: -1px 3px 5px 0 rgba(0,0,0,.09); --rr-shadow-hover: 0 3px 8px 0 rgba(0,0,0,.12);
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] { padding-top: 2.2rem; max-width: 1280px; }
.rr-hero + div, .stMarkdown:has(.rr-hero) { margin-bottom: 0.2rem; }

/* Hero header */
.rr-hero { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1rem 2rem;
  background: #fff; border-radius: 16px; box-shadow: var(--rr-shadow); padding: 1.4rem 1.8rem;
  border: 1px solid var(--rr-sand); position: relative; overflow: hidden; }
.rr-hero::after { content: ""; position: absolute; right: -60px; top: -60px; width: 200px; height: 200px;
  border-radius: 50%; background: var(--rr-brand-tint); z-index: 0; }
.rr-hero > * { position: relative; z-index: 1; }
.rr-brand { display: flex; align-items: center; gap: 0.9rem; }
.rr-brand svg { width: 52px; height: 52px; flex: none; }
.rr-wordmark { font-size: 2rem; font-weight: 700; letter-spacing: -0.03em; line-height: 1; color: var(--rr-text); }
.rr-wordmark span { color: var(--rr-brand); }
.rr-tagline { margin-top: 0.35rem; color: var(--rr-weak); font-size: 1rem; }
.rr-tagline strong { color: var(--rr-text); }
.rr-chips { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.rr-chip { display: inline-flex; align-items: center; gap: 0.4rem; background: var(--rr-cream); color: var(--rr-text);
  border: 1px solid var(--rr-sand); border-radius: 999px; padding: 0.35rem 0.8rem; font-size: 0.85rem; font-weight: 500; }
.rr-chip svg { width: 16px; height: 16px; color: var(--rr-brand); flex: none; }

/* Plan panel card */
.st-key-plan_panel { background: #fff; border-radius: 16px !important; box-shadow: var(--rr-shadow);
  border-color: var(--rr-sand) !important; }
.st-key-plan_panel h2 { font-size: 1.5rem; letter-spacing: -0.02em; padding-bottom: 0.2rem; }
.st-key-plan_panel h3 { font-size: 1.05rem; padding-top: 0.6rem; }
.st-key-plan_panel h3::before { content: ""; display: inline-block; width: 4px; height: 1em; margin-right: 0.55rem;
  vertical-align: -0.12em; border-radius: 2px; background: var(--rr-brand); }

/* Rebate lines */
.rr-line { background: #fff; border: 1px solid var(--rr-sand); border-left: 4px solid var(--rr-weaker);
  border-radius: 10px; box-shadow: var(--rr-shadow); padding: 0.75rem 0.95rem; margin: 0.45rem 0 0.75rem;
  transition: box-shadow .15s ease, transform .15s ease; }
.rr-line:hover { box-shadow: var(--rr-shadow-hover); transform: translateY(-1px); }
.rr-line.ok { border-left-color: var(--rr-ok); }
.rr-line.if { border-left-color: var(--rr-if-accent); }
.rr-line.no { border-left-color: #D3D3D3; background: var(--rr-neutral); box-shadow: none; color: var(--rr-weak); }
.rr-line strong { font-weight: 700; }
.rr-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.6rem; }
.rr-head .rr-badge { margin: 0.15rem 0 0; flex: none; }
.rr-amount { font-size: 1.6rem; font-weight: 700; letter-spacing: -0.02em; font-variant-numeric: tabular-nums;
  color: var(--rr-brand); margin: 0.15rem 0 0.1rem; }
.rr-badge { display: inline-block; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.02em; margin-left: 0.5rem;
  padding: 0.12rem 0.55rem; border-radius: 999px; vertical-align: 0.1em; white-space: nowrap; }
.rr-line.ok .rr-badge { color: var(--rr-ok); background: var(--rr-ok-tint); }
.rr-line.if .rr-badge { color: var(--rr-if); background: var(--rr-if-tint); }
.rr-line.no .rr-badge { color: var(--rr-weak); background: var(--rr-line); }
.rr-meta { font-size: 0.85rem; color: var(--rr-weak); margin-top: 0.15rem; }

/* About you */
.rr-about { display: grid; grid-template-columns: minmax(45%, 1fr) minmax(0, auto); margin: 0 0 0.8rem; font-size: 0.95rem; }
.rr-about dt, .rr-about dd { padding: 0.35rem 0; border-bottom: 1px solid var(--rr-line); }
.rr-about dt { color: var(--rr-weak); padding-right: 1.2rem; }
.rr-about dd { margin: 0; font-weight: 600; text-align: right; }
.rr-about dt, .rr-about dd { overflow-wrap: normal; word-break: normal; }
/* Stack label over value when the panel itself is narrow (not the window), so words never split mid-word */
.rr-about-wrap { container-type: inline-size; }
@container (max-width: 460px) {
  .rr-about { grid-template-columns: 1fr; }
  .rr-about dt { border-bottom: none; padding-bottom: 0; font-size: 0.85rem; }
  .rr-about dd { text-align: left; padding-top: 0.1rem; }
}

/* Progress */
.rr-progress { height: 6px; background: var(--rr-line); border-radius: 999px; overflow: hidden; margin: 0.3rem 0 0.2rem; }
.rr-progress > div { height: 100%; background: linear-gradient(90deg, var(--rr-brand), #E07A5F); border-radius: 999px;
  transition: width .4s ease; }

/* Chat */
[data-testid="stChatMessage"] { background: #fff; border: 1px solid var(--rr-sand); border-radius: 16px;
  box-shadow: var(--rr-shadow); padding: 0.9rem 1.1rem; margin-bottom: 0.7rem; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background: var(--rr-brand-tint);
  border-color: var(--rr-brand-soft); box-shadow: none; margin-left: 2.5rem; }
[data-testid="stChatMessageAvatarUser"] { background: var(--rr-brown); color: #fff; }
[data-testid="stChatMessage"] img { border-radius: 8px; }
[data-testid="stChatInput"] { border-radius: 999px !important; border-color: var(--rr-sand); box-shadow: var(--rr-shadow); }
[data-testid="stChatInput"]:focus-within { border-color: var(--rr-brand) !important; box-shadow: 0 0 0 3px var(--rr-brand-tint); }
[data-testid="stChatInput"] button { border-radius: 999px; }

/* Buttons */
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] { background: #fff; border: 1px solid var(--rr-sand);
  box-shadow: var(--rr-shadow); justify-content: flex-start; text-align: left; font-weight: 500;
  transition: border-color .15s ease, color .15s ease, transform .15s ease; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover { border-color: var(--rr-brand); color: var(--rr-brand);
  transform: translateY(-1px); }
[data-testid="stBaseButton-primary"] { font-weight: 700; box-shadow: var(--rr-shadow); }
[data-testid="stBaseButton-primary"]:hover { background: var(--rr-brand-hover); border-color: var(--rr-brand-hover); }

/* Expanders and alerts */
[data-testid="stExpander"] details { border-color: var(--rr-sand); border-radius: 10px; background: #fff; }
[data-testid="stAlert"] { border-radius: 10px; }
</style>
"""

_ICON = {  # small inline line icons for the hero chips (stroke = currentColor)
    "check": '<path d="M5 12.5l4.2 4.2L19 7"/>',
    "doc": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
    "calendar": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
}


def _icon(name: str) -> str:
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{_ICON[name]}</svg>')


def header_html() -> str:
    """The branded header band: logo, tagline and three facts about how the plan is built."""
    mark = MARK_SVG.read_text()
    word = escape(APP_NAME[:6]) + "<span>" + escape(APP_NAME[6:]) + "</span>"
    chips = [("check", "Eligibility checked by rules"), ("doc", "Cited from Mass Save documents"),
             ("calendar", "2026 program terms")]
    chip_html = "".join(f'<span class="rr-chip">{_icon(i)}{escape(t)}</span>' for i, t in chips)
    return (f'<div class="rr-hero"><div><div class="rr-brand">{mark}<div><div class="rr-wordmark" '
            f'aria-label="{escape(APP_NAME)}">{word}</div><div class="rr-tagline">Find every Mass Save heat pump rebate '
            f'you qualify for, in <strong>about {QUESTION_ESTIMATE} questions</strong>.</div></div></div></div>'
            f'<div class="rr-chips">{chip_html}</div></div>')


def progress_html(plan: RebatePlan) -> str:
    answered, total = plan.progress
    pct = 0 if not total else min(100, round(100 * answered / total))
    return f'<div class="rr-progress" role="progressbar" aria-valuenow="{pct}" aria-valuemin="0" aria-valuemax="100"><div style="width:{pct}%"></div></div>'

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
    parts = [f'<div class="rr-line {cls}"><div class="rr-head"><strong>{escape(l.name)}</strong><span class="rr-badge">{badge}</span></div>']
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
    return f'<div class="rr-about-wrap"><dl class="rr-about">{rows}</dl></div>'


def render_plan(plan: RebatePlan, container) -> None:
    """About you fills in as answers come; the results appear only once the required questions are done.
    Once they do, the results go first and About you folds away at the bottom, so the answer is the first thing seen."""
    c = container
    if not plan.results_ready:
        c.subheader("About you")
        if plan.profile_chips:
            c.markdown(about_html(plan), unsafe_allow_html=True)
        else:
            c.caption(EMPTY_ABOUT)
        c.markdown(progress_html(plan), unsafe_allow_html=True)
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

    c.subheader("About you")
    c.expander(f"Your answers ({len(plan.profile_chips)})").markdown(about_html(plan), unsafe_allow_html=True)
