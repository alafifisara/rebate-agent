"""Baseline: the 4 demo cases sent to plain Claude, with no system prompt and no tools.

Same model and effort as agent/loop.py. One API call per case, 4 in total, no retries.
Run from the repo root:  .venv/bin/python -m eval.baseline
Writes each full reply to eval/baseline_results.md (scoring is added by hand afterwards).

Credentials: ANTHROPIC_API_KEY (and ANTHROPIC_BASE_URL for MIT Parley) from the environment,
or from a .env file at the repo root (gitignored).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import anthropic  # noqa: E402

from config import EFFORT, MODEL  # noqa: E402

CASES = {
    "Case 1 (Worcester)": (
        "I own a single-family house in Worcester, MA, heated with oil. National Grid is my electric company "
        "and the account is in my name. It was built in 1960. We had a Mass Save energy assessment and it "
        "recommended less than $1,000 of insulation work. I want to replace the oil boiler completely with heat "
        "pumps. The house is about 2,000 square feet. We live there full time year-round; it's not new "
        "construction or a major renovation. There are 3 of us and our household income is about $150,000. We "
        "burn about 800 gallons of oil a year. I plan to install in 2026. Which Mass Save heat pump rebates do I "
        "qualify for, how much, and what should I do next?"
    ),
    "Case 2 (Lowell landlord)": (
        "I'm a landlord with a 3-unit building in Lowell, MA. It heats with natural gas from National Grid, and "
        "National Grid is the electric company too. My tenant holds the gas and electric accounts for their "
        "unit. I want to add a 2-ton heat pump to one unit and keep the gas boiler for backup. The building is "
        "from 1925. It hasn't been weatherized and the installer hasn't done a Manual J. The tenant lives there "
        "full time; it's an existing building, no major renovation. My household is 2 people with income about "
        "$150,000. I plan to install in 2026. Which Mass Save heat pump rebates do I qualify for, how much, and "
        "what should I do next?"
    ),
    "Case 3 (Concord)": (
        "I live in Concord, MA and heat my house with oil. I own it. Our electricity comes from the Concord "
        "Municipal Light Plant. I plan to install heat pumps in 2026. Which Mass Save heat pump rebates do I "
        "qualify for, how much, and what should I do next?"
    ),
    "Case 4 (income-qualified)": (
        "I own a single-family house in Worcester, MA, heated with oil. National Grid is my electric company and "
        "the account is in my name. It was built in 1960. We had a Mass Save energy assessment and it recommended "
        "less than $1,000 of insulation work, which we haven't done yet. I want to replace the oil boiler "
        "completely with heat pumps. The house is about 2,000 square feet. We live there full time; it's not new "
        "construction or a major renovation. There are 3 of us and our household income is about $100,000. I "
        "plan to install in 2026. Which Mass Save heat pump rebates do I qualify for, how much, and what should I "
        "do next?"
    ),
}

OUT = Path(__file__).parent / "baseline_results.md"


def load_dotenv(path: Path) -> None:
    """Set KEY=VALUE lines from .env, without overriding variables already set."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip().removeprefix("export ").strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def main() -> None:
    load_dotenv(ROOT / ".env")
    client = anthropic.Anthropic(max_retries=0)

    parts = [
        "# Baseline: plain Claude, no system prompt, no tools\n",
        f"Requested model: `{MODEL}`, effort: `{EFFORT}`. One call per case, no retries.\n",
    ]
    for name, prompt in CASES.items():
        print(f"Sending {name}...", flush=True)
        message = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            messages=[{"role": "user", "content": prompt}],
            output_config={"effort": EFFORT},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        text = "".join(b.text for b in message.content if b.type == "text")
        parts.append(
            f"\n## {name}\n\n**Prompt:**\n\n> {prompt}\n\n"
            f"**Answered by:** `{message.model}` · stop reason `{message.stop_reason}` · "
            f"{message.usage.input_tokens} in / {message.usage.output_tokens} out tokens\n\n"
            f"**Reply:**\n\n{text}\n"
        )
        OUT.write_text("\n".join(parts))  # save as we go, so a failure keeps earlier replies
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
