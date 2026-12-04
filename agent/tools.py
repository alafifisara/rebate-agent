"""Tool schemas for the agent, and the dispatcher that runs them against local state."""
import json
from dataclasses import asdict, dataclass
from datetime import date
from typing import Callable

from engine.data import RuleData, load_rule_data
from engine.plan import RebatePlan, build_plan, plan_summary
from engine.profile import FIELD_SPECS, Profile, apply_updates
from engine.savings import Assumptions, estimate_savings
from engine.utilities import TownTable
from rag.search import Corpus

TOOLS: list[dict] = [
    {
        "name": "update_profile",
        "description": (
            "Record facts the user stated. Call as soon as you learn any. Use 'unknown' to clear. "
            "Returns the current rebate plan summary and the next most useful question."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "updates": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string", "enum": list(FIELD_SPECS)},
                            "value": {"type": "string"},
                        },
                        "required": ["field", "value"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["updates"],
            "additionalProperties": False,
        },
    },
    {
        "name": "lookup_utility",
        "description": "Suggest the likely electric/gas utility for a Massachusetts town. Always confirm with the user before recording.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"town": {"type": "string"}},
            "required": ["town"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_documents",
        "description": "Search the Mass Save documents for fine print. Cite each result by its cite_as, in parentheses.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
]


@dataclass
class AgentState:
    profile: Profile
    plan: RebatePlan
    data: RuleData
    towns: TownTable
    corpus: Corpus
    today: date
    savings_fn: Callable | None

    @classmethod
    def create(cls, today: date) -> "AgentState":
        data = load_rule_data()
        assumptions = Assumptions.load()

        def savings_fn(profile, rebate_high):
            return estimate_savings(profile, assumptions, rebate_high)

        profile = Profile()
        plan = build_plan(profile, data, today, savings_fn)
        return cls(profile, plan, data, TownTable.load(), Corpus.load(), today, savings_fn)

    def rebuild(self) -> None:
        self.plan = build_plan(self.profile, self.data, self.today, self.savings_fn)


def _known(profile: Profile) -> dict:
    return {k: v for k, v in asdict(profile).items() if v is not None}


def dispatch(name: str, tool_input: dict, state: AgentState) -> tuple[str, bool]:
    """Run one tool. Returns (json content, is_error). Never raises for bad input."""
    try:
        if name == "update_profile":
            old_profile = state.profile
            state.profile, errors = apply_updates(state.profile, tool_input.get("updates", []))
            try:
                state.rebuild()
            except Exception:
                state.profile = old_profile  # keep the last profile that produced a plan
                raise
            out = {"recorded": _known(state.profile), "plan": plan_summary(state.plan)}
            if errors:
                out["errors"] = errors
            return json.dumps(out), bool(errors)
        if name == "lookup_utility":
            return json.dumps(asdict(state.towns.lookup(tool_input.get("town", "")))), False
        if name == "search_documents":
            hits = state.corpus.search(tool_input.get("query", ""))
            return json.dumps([{"cite_as": h.cite_as, "title": h.title, "doc_id": h.doc_id, "page": h.page, "url": h.url, "text": h.text}
                               for h in hits]), False
        return json.dumps({"error": f"unknown tool {name}"}), True
    except Exception as e:  # a tool bug must reach the model as an error, not crash the turn
        return json.dumps({"error": f"{type(e).__name__}: {e}"}), True
