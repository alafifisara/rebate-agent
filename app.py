"""RebateRoute: chat on the left, the live rebate plan on the right. Run with `streamlit run app.py`."""
import json
import traceback
from dataclasses import asdict
from datetime import date

import anthropic
import streamlit as st

from agent.loop import run_turn
from agent.tools import AgentState
from config import APP_NAME
from engine.personas import load_personas, persona_profile
from ui.render import CSS, plan_to_markdown, render_plan

GREETING = ("Hi, I'm RebateRoute. I'll help you find the Mass Save heat pump rebates you qualify for, "
            "one question at a time. What town is the home in?")
API_ERROR = "Couldn't reach the assistant — try again."
NO_CREDENTIALS = "No Claude credentials found. Run `ant auth login` or set ANTHROPIC_API_KEY, then try again."

st.set_page_config(page_title=APP_NAME, layout="wide")
st.markdown(CSS, unsafe_allow_html=True)


def _reset() -> None:
    st.session_state.state = AgentState.create(date.today())
    st.session_state.history = []
    st.session_state.display = [("assistant", GREETING)]
    st.session_state.demo_note = None


def _load_persona(pid: str) -> None:
    _reset()
    state: AgentState = st.session_state.state
    state.profile = persona_profile(pid)
    state.rebuild()
    known = {k: v for k, v in asdict(state.profile).items() if v is not None}
    # The model has not seen these facts; prefix them to the next message so it doesn't re-ask.
    st.session_state.demo_note = ("[Demo profile already recorded in the plan: " + json.dumps(known)
                                  + ". Don't ask for these again.]")
    st.session_state.display.append(("assistant", "I've loaded a demo household into the plan. Ask me anything about it, "
                                                  "or tell me what to change."))


def _client():
    if "client" not in st.session_state:
        st.session_state.client = anthropic.Anthropic()
    return st.session_state.client


if "state" not in st.session_state:
    _reset()

with st.sidebar:
    st.subheader("Try a demo")
    for pid, persona in load_personas().items():
        st.button(persona["label"], key=f"demo_{pid}", on_click=_load_persona, args=(pid,), use_container_width=True)
    st.button("Reset", on_click=_reset, use_container_width=True)

st.title(APP_NAME)
st.caption("Not affiliated with Mass Save · 2026 program terms")

chat, panel = st.columns([3, 2], gap="large")
state: AgentState = st.session_state.state

with panel:
    st.header("Your rebate plan")
    panel_slot = st.empty()
render_plan(state.plan, panel_slot.container())


def _redraw_panel(plan) -> None:
    render_plan(plan, panel_slot.container())


with chat:
    messages = st.container()  # drawn above the input box, so new messages land above it too
    for role, text in st.session_state.display:
        messages.chat_message(role).markdown(text)
    prompt = st.chat_input("Type your answer")
    if prompt:
        messages.chat_message("user").markdown(prompt)
        bubble = messages.chat_message("assistant").empty()
        buf: list[str] = []

        def _on_text(chunk: str) -> None:
            buf.append(chunk)
            bubble.markdown("".join(buf))

        user_text = prompt
        if st.session_state.demo_note:
            user_text = f"{st.session_state.demo_note}\n\n{prompt}"
        try:
            run_turn(_client(), state, st.session_state.history, user_text, _on_text, _redraw_panel)
        except anthropic.APIError as e:
            bubble.empty()
            traceback.print_exc()
            status = getattr(e, "status_code", None)
            st.error(f"{API_ERROR}\n\nDetails: {type(e).__name__}{f' ({status})' if status else ''}: {e}")
        except anthropic.AnthropicError:  # raised before any request, e.g. no credentials
            bubble.empty()
            st.error(NO_CREDENTIALS)
        else:
            st.session_state.demo_note = None
            st.session_state.display += [("user", prompt), ("assistant", "".join(buf))]
            st.rerun()  # redraw the panel and the download from the final plan

st.sidebar.download_button("Download plan", plan_to_markdown(state.plan), "rebate-plan.md",
                           use_container_width=True)
