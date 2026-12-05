"""The rebate plan as a branded, printable PDF: same content as the panel, plus form links and step details."""
from datetime import date

from fpdf import FPDF

from config import APP_NAME, ROOT
from engine.plan import RebateLine, RebatePlan
from engine.rules import Outcome
from ui.render import BADGE, MARK_SVG, format_amount, money

FONT_DIR = ROOT / "ui" / "assets" / "fonts"
DISCLAIMER = "Not affiliated with Mass Save. Amounts follow 2026 program terms; check each form before you apply."

# The app's palette, as RGB
BRAND, TEXT, WEAK, WEAKER = (192, 84, 58), (48, 46, 45), (83, 83, 83), (134, 134, 134)
SAND, CREAM, LINE, TINT = (226, 214, 207), (249, 244, 241), (236, 236, 236), (255, 240, 236)
TONE = {  # outcome -> (accent bar, badge text, badge fill)
    Outcome.ELIGIBLE: ((27, 122, 67), (27, 122, 67), (233, 247, 239)),
    Outcome.ELIGIBLE_IF: ((251, 189, 0), (155, 116, 0), (255, 248, 230)),
    Outcome.NOT_ELIGIBLE: ((211, 211, 211), WEAK, LINE),
}
# Helvetica (the fallback when DM Sans isn't bundled) only covers Latin-1
_PLAIN = str.maketrans({"–": "-", "—": "-", "…": "...", "→": "->", "’": "'", "‘": "'", "“": '"', "”": '"',
                        "≈": "~", "•": "-", "≤": "<=", "≥": ">=", " ": " "})


class _PlanPDF(FPDF):
    def __init__(self, prepared: date):
        super().__init__(format="letter", unit="mm")
        self.prepared = prepared
        self.set_margins(18, 16, 18)
        self.set_auto_page_break(True, margin=20)
        fonts = sorted(FONT_DIR.glob("DMSans*.ttf")) if FONT_DIR.exists() else []
        if fonts:  # the variable DM Sans font, at the app's two weights
            self.add_font("DMSans", "", fonts[0], variations={"wght": 400})
            self.add_font("DMSans", "B", fonts[0], variations={"wght": 700})
            self.family, self.unicode = "DMSans", True
        else:
            self.family, self.unicode = "helvetica", False
        self.set_title("Your heat pump rebate plan")
        self.set_author(APP_NAME)

    # text helpers
    def t(self, s: str) -> str:
        if self.unicode:
            return s
        return s.translate(_PLAIN).encode("latin-1", "replace").decode("latin-1")

    def font(self, size: float, bold: bool = False, color=TEXT) -> None:
        self.set_font(self.family, "B" if bold else "", size)
        self.set_text_color(*color)

    def para(self, text: str, size=9.5, color=WEAK, bold=False, w=0, h=None, link=None) -> None:
        self.font(size, bold, color)
        self.multi_cell(w, h or size * 0.5, self.t(text), align="L", link=link, new_x="LMARGIN" if not w else "LEFT", new_y="NEXT")

    # page furniture
    def header(self) -> None:
        self.image(str(MARK_SVG), x=self.l_margin, y=10, w=8, h=8)
        self.set_xy(self.l_margin + 10, 10.6)
        self.font(14, True)
        self.cell(self.get_string_width("Rebate"), 7, "Rebate")
        self.font(14, True, BRAND)
        self.cell(0, 7, "Route")
        self.font(8, False, WEAKER)
        self.set_xy(self.l_margin, 11.5)
        self.cell(0, 5, self.t(f"Rebate plan · prepared {self.prepared:%B} {self.prepared.day}, {self.prepared.year}"),
                  align="R")
        self.set_draw_color(*SAND)
        self.set_line_width(0.3)
        self.line(self.l_margin, 21, self.w - self.r_margin, 21)
        self.set_y(27)

    def footer(self) -> None:
        self.set_y(-14)
        self.font(7.5, False, WEAKER)
        self.cell(0, 4, self.t(DISCLAIMER))
        self.cell(0, 4, f"Page {self.page_no()} of {{nb}}", align="R")

    # building blocks
    def section(self, title: str) -> None:
        if self.get_y() > self.h - 45:  # don't strand a heading at the bottom of a page
            self.add_page()
        self.ln(4)
        y = self.get_y()
        self.set_fill_color(*BRAND)
        self.rect(self.l_margin, y + 0.8, 1.2, 5, "F", round_corners=True, corner_radius=0.6)
        self.set_x(self.l_margin + 3.5)
        self.font(13, True)
        self.cell(0, 6.5, self.t(title), new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

    def measure(self, text: str, size: float, bold: bool, w: float, h: float) -> float:
        self.font(size, bold)
        return self.multi_cell(w, h, self.t(text), dry_run=True, output="HEIGHT")

    def keep(self, height: float) -> None:
        """Start a new page unless the next block fits whole on this one."""
        if self.get_y() + height > self.page_break_trigger:
            self.add_page()

    def note_box(self, text: str, fill, color) -> None:
        w = self.epw
        h = self.measure(text, 9.5, False, w - 8, 4.8) + 6
        self.keep(h)
        y0 = self.get_y()
        self.set_fill_color(*fill)
        self.rect(self.l_margin, y0, w, h, "F", round_corners=True, corner_radius=2.5)
        self.set_xy(self.l_margin + 4, y0 + 3)
        self.para(text, 9.5, color, w=w - 8, h=4.8)
        self.set_y(y0 + h + 2.5)

    def rebate_card(self, line: RebateLine) -> None:
        accent, badge_color, badge_fill = TONE[line.outcome]
        badge = BADGE[line.outcome][1]
        x0, w = self.l_margin, self.epw
        inner_x, inner_w = x0 + 6, w - 11
        self.font(7.5, True)
        bw = self.get_string_width(self.t(badge)) + 5
        # (text, size, colour, bold, line height, gap before, link)
        rows = [(line.name, 11.5, TEXT, True, 5.5, 0, None)]
        if line.outcome is not Outcome.NOT_ELIGIBLE:
            rows.append((format_amount(line), 18, BRAND, True, 8.5, 0.5, None))
            if line.amount is not None:
                rows.append((line.formula, 9, WEAK, False, 4.6, 0, None))
            rows += [(f"Needs: {n}", 9, TEXT, False, 4.6, 0, None) for n in line.needs]
        else:
            rows += [(why, 9, WEAK, False, 4.6, 0, None) for why in line.why]
        rows.append((f"Form: {line.form_name}", 9, BRAND, True, 4.6, 1, line.form_url or None))
        rows.append((f"Source: {'; '.join(line.sources)}", 7.5, WEAKER, False, 3.8, 0, None))
        widths = [inner_w - bw - 4] + [inner_w] * (len(rows) - 1)  # the name leaves room for the badge
        height = 4 + sum(gap + self.measure(t, size, bold, wd, lh)
                         for (t, size, _, bold, lh, gap, _), wd in zip(rows, widths)) + 3.5
        self.keep(height)
        y0 = self.get_y()
        self.set_draw_color(*SAND)
        self.set_line_width(0.25)
        self.rect(x0, y0, w, height, "D", round_corners=True, corner_radius=2.5)
        self.set_fill_color(*accent)
        self.rect(x0, y0, 1.6, height, "F", round_corners=True, corner_radius=0.8)
        self.set_fill_color(*badge_fill)
        self.rect(x0 + w - 4 - bw, y0 + 4, bw, 5, "F", round_corners=True, corner_radius=2.5)
        self.set_xy(x0 + w - 4 - bw, y0 + 4)
        self.font(7.5, True, badge_color)
        self.cell(bw, 5, self.t(badge), align="C")
        self.set_y(y0 + 4)
        for (t, size, color, bold, lh, gap, link), wd in zip(rows, widths):
            self.set_y(self.get_y() + gap)
            self.set_x(inner_x)
            self.para(t, size, color, bold, w=wd, h=lh, link=link)
        self.set_y(y0 + height + 3)

    def bullet(self, text: str, extra: str | None = None) -> None:
        body = self.t(text) + (f"  **{self.t(extra)}**" if extra else "")
        self.font(10)
        self.keep(self.multi_cell(self.epw - 5, 5, body, markdown=True, dry_run=True, output="HEIGHT"))
        y = self.get_y()
        self.set_fill_color(*BRAND)
        self.circle(self.l_margin + 1.6, y + 2.5, 0.8, "F")
        self.set_x(self.l_margin + 5)
        self.font(10, False, TEXT)
        self.multi_cell(self.epw - 5, 5, body, align="L", markdown=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def step(self, i: int, title: str, detail: str) -> None:
        w = self.epw - 9
        self.keep(self.measure(title, 10.5, True, w, 5.4) + self.measure(detail, 9, False, w, 4.6) + 3)
        y = self.get_y()
        self.set_fill_color(*BRAND)
        self.circle(self.l_margin + 3, y + 3, 3, "F")
        self.set_xy(self.l_margin, y + 0.5)
        self.font(9, True, (255, 255, 255))
        self.cell(6, 5, str(i), align="C")
        self.set_xy(self.l_margin + 9, y + 0.3)
        self.para(title, 10.5, TEXT, True, w=w, h=5.4)
        self.set_x(self.l_margin + 9)
        self.para(detail, 9, WEAK, w=w, h=4.6)
        self.ln(2.5)

    def stat_tiles(self, tiles: list[tuple[str, str]]) -> None:
        gap = 4
        w = (self.epw - gap * (len(tiles) - 1)) / len(tiles)
        self.keep(22)
        y = self.get_y()
        for i, (label, value) in enumerate(tiles):
            x = self.l_margin + i * (w + gap)
            self.set_fill_color(*CREAM)
            self.rect(x, y, w, 18, "F", round_corners=True, corner_radius=2.5)
            self.set_xy(x + 4, y + 3)
            self.font(8, False, WEAK)
            self.cell(w - 8, 4, self.t(label))
            self.set_xy(x + 4, y + 8)
            self.font(14, True, TEXT)
            self.cell(w - 8, 7, self.t(value))
        self.set_y(y + 22)

    def facts(self, rows: list[tuple[str, str]]) -> None:
        label_w = self.epw * 0.45
        value_w = self.epw - label_w
        for k, v in rows:
            h = max(self.measure(k, 9.5, False, label_w, 5), self.measure(v, 9.5, True, value_w, 5))
            self.keep(h + 2.4)
            y = self.get_y()
            self.para(k, 9.5, WEAK, w=label_w, h=5)
            self.set_xy(self.l_margin + label_w, y)
            self.font(9.5, True, TEXT)
            self.multi_cell(value_w, 5, self.t(v), align="R")
            bottom = y + h + 1.2
            self.set_draw_color(*LINE)
            self.set_line_width(0.25)
            self.line(self.l_margin, bottom, self.l_margin + self.epw, bottom)
            self.set_y(bottom + 1.2)


def _home_summary(plan: RebatePlan) -> str:
    chips = dict(plan.profile_chips)
    home, town = chips.get("Home type"), chips.get("Town")
    if home and town:
        return f"Prepared for a {home.lower()} home in {town}."
    return f"Prepared for a home in {town}." if town else "Prepared from your answers so far."


def plan_to_pdf(plan: RebatePlan, prepared: date | None = None) -> bytes:
    """The same sections, in the same order, as the Markdown export and the panel."""
    pdf = _PlanPDF(prepared or date.today())
    pdf.add_page()

    pdf.font(24, True)
    pdf.cell(0, 11, pdf.t("Your heat pump rebate plan"), new_x="LMARGIN", new_y="NEXT")
    pdf.para(_home_summary(plan), 11, WEAK, h=6)
    pdf.ln(3)
    for w in plan.warnings:
        pdf.note_box(w, (255, 248, 230), (155, 116, 0))

    pdf.section("You qualify for")
    lines = plan.qualified + plan.eligible_if
    for line in lines:
        pdf.rebate_card(line)
    if not lines:
        pdf.para("Nothing confirmed yet.", 10, WEAK)
    if plan.not_eligible:
        pdf.section(f"Not a fit ({len(plan.not_eligible)})")
        for line in plan.not_eligible:
            pdf.rebate_card(line)

    pdf.section("You could unlock")
    for u in plan.unlocks:
        pdf.bullet(u.action, f"+{money(u.amount)}" if u.amount else None)
    if not plan.unlocks:
        pdf.para("Nothing extra to unlock right now.", 10, WEAK)

    pdf.section("Next steps")
    for i, s in enumerate(plan.next_steps, 1):
        pdf.step(i, s.title, s.detail)

    pdf.section("Couldn't confirm")
    for u in plan.unconfirmed:
        pdf.bullet(u)
    if not plan.unconfirmed:
        pdf.para("Nothing outstanding.", 10, WEAK)

    if plan.savings is not None:
        s = plan.savings
        pdf.section("Rough savings")
        tiles = [("Today's heating fuel", f"{money(round(s.current_cost))}/yr"),
                 ("Heat pump electricity", f"{money(round(s.heat_pump_cost))}/yr")]
        if s.payback_years is not None:
            tiles.append(("Payback after rebate", f"{s.payback_years:.1f} years"))
        pdf.stat_tiles(tiles)
        diff = round(abs(s.annual_savings))
        pdf.para(f"About {money(diff)} a year {'less' if s.annual_savings > 0 else 'more'} than today's heating fuel"
                 f" ({round(s.heat_pump_kwh):,} kWh of electricity a year).", 10, TEXT)
        for n in s.notes:
            pdf.para(n, 8, WEAKER, h=4)

    pdf.section("What we know")
    if plan.profile_chips:
        pdf.facts(plan.profile_chips)
    else:
        pdf.para("Nothing yet.", 10, WEAK)
    return bytes(pdf.output())
