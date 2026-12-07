"""One user turn: stream Claude's reply, run its tool calls, repeat until it stops."""
from typing import Callable

from agent.prompts import SYSTEM_PROMPT
from agent.tools import TOOLS, AgentState, dispatch
from config import EFFORT, MODEL
from engine.plan import RebatePlan

REFUSAL_TEXT = "Sorry — I can't help with that one. I can help with heat pump rebates."


def _via_proxy(client) -> bool:
    """True when the client talks to a gateway (ANTHROPIC_BASE_URL) rather than Anthropic's own API."""
    base = str(getattr(client, "base_url", "") or "")
    return bool(base) and "anthropic.com" not in base


def run_turn(
    client,
    state: AgentState,
    history: list,
    user_text: str,
    on_text: Callable[[str], None],
    on_plan: Callable[[RebatePlan], None],
    max_steps: int = 8,
) -> None:
    """Append this turn to `history` and update `state`. On any failure, both roll back and the error re-raises."""
    start_len, start_profile, start_plan = len(history), state.profile, state.plan
    emitted = False

    def emit(chunk: str) -> None:
        nonlocal emitted
        if chunk:
            emitted = True
            on_text(chunk)

    try:
        history.append({"role": "user", "content": user_text})
        for _ in range(max_steps):
            first_chunk = True
            params = dict(
                model=MODEL,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=list(history),
                output_config={"effort": EFFORT},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                cache_control={"type": "ephemeral"},
            )
            if _via_proxy(client):
                # Gateways such as MIT's Parley can drop stream events, which breaks the SDK's stream assembly.
                # Ask for the whole reply at once instead and show its text in one go.
                message = client.beta.messages.create(**params)
                text = "".join(b.text for b in message.content if b.type == "text")
                if text:
                    emit(("\n\n" if emitted else "") + text)
            else:
                with client.beta.messages.stream(**params) as stream:
                    for chunk in stream.text_stream:
                        if first_chunk and emitted and chunk:
                            emit("\n\n")  # separate text from different steps of the same turn
                        first_chunk = False if chunk else first_chunk
                        emit(chunk)
                    message = stream.get_final_message()

            history.append({"role": "assistant", "content": message.content})
            orphans = [b for b in message.content if b.type == "tool_use"]
            if message.stop_reason != "tool_use" and orphans:
                # A reply cut off (max_tokens) or refused mid tool call: every tool_use needs a tool_result,
                # or every later request in this chat is rejected.
                history.append({"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": b.id, "content": "Not run: the reply was cut off.", "is_error": True}
                    for b in orphans]})

            if message.stop_reason == "refusal":
                emit(("\n\n" if emitted else "") + REFUSAL_TEXT)
                return
            if message.stop_reason != "tool_use":
                return

            results, plan_changed = [], False
            for block in message.content:
                if block.type != "tool_use":
                    continue
                content, is_error = dispatch(block.name, block.input, state)
                plan_changed |= block.name == "update_profile"
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": content, "is_error": is_error})
            if plan_changed:
                on_plan(state.plan)
            history.append({"role": "user", "content": results})
    except BaseException:
        # API errors, and also a Streamlit rerun/stop mid-turn: leave no half turn and no orphan tool_use behind.
        del history[start_len:]
        state.profile, state.plan = start_profile, start_plan
        raise
