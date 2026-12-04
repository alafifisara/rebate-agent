"""Play a demo persona's script through the real agent. Usage: python -m agent.cli --persona persona_1"""
import argparse
import json
import re
import sys
from datetime import date

import anthropic

from agent.loop import run_turn
from agent.tools import AgentState
from engine.personas import load_personas
from engine.plan import plan_summary


def run_persona(persona_id: str, client) -> tuple[AgentState, list[str], list[str]]:
    """Send each script line as a user turn. Returns the final state, one reply per line, and every tool result."""
    persona = load_personas()[persona_id]
    today = persona["today"] if isinstance(persona.get("today"), date) else date.today()
    state, history, texts = AgentState.create(today), [], []
    for line in persona["script"]:
        buf: list[str] = []
        run_turn(client, state, history, line, buf.append, lambda plan: None)
        texts.append("".join(buf))
    tool_results = [block["content"] for msg in history
                    if msg["role"] == "user" and isinstance(msg["content"], list)
                    for block in msg["content"] if block.get("type") == "tool_result"]
    return state, texts, tool_results


def unsourced_dollars(texts: list[str], tool_results: list[str], user_lines: list[str] = ()) -> set[str]:
    """Dollar figures Claude stated that appear in no tool result and that the user never said
    (compared as plain digits, so $8,500 matches 8500)."""
    sourced = {re.sub(r"\D", "", n) for n in re.findall(r"\d[\d,]*", " ".join([*tool_results, *user_lines]))}
    return {s for s in re.findall(r"\$\d[\d,]*\d|\$\d", " ".join(texts)) if re.sub(r"\D", "", s) not in sourced}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--persona", required=True, choices=sorted(load_personas()))
    args = parser.parse_args(argv)
    state, texts, tool_results = run_persona(args.persona, anthropic.Anthropic())
    for user_line, reply in zip(load_personas()[args.persona]["script"], texts):
        print(f"USER: {user_line}\n\nRebateRoute: {reply}\n")
    print(json.dumps(plan_summary(state.plan), indent=2, default=str))
    if missing := unsourced_dollars(texts, tool_results, load_personas()[args.persona]["script"]):
        print(f"\nWARNING: figures not found in any tool result: {sorted(missing)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
