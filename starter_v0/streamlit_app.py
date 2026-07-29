from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import streamlit as st

from chat import (
    ARTIFACTS_DIR,
    ROOT,
    now_iso,
    run_model_tool_loop,
    safe_slug,
    trim_history,
    write_transcript,
)
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version

PROVIDER_NAME = "openai"

st.set_page_config(page_title="Research Agent Chat (OpenAI)", page_icon="🤖", layout="wide")


def init_session_state() -> None:
    if "history" not in st.session_state:
        st.session_state.history = []  # list[{"role": "user"/"assistant", "content": str}]
    if "turns" not in st.session_state:
        st.session_state.turns = []  # rendered turn records for the UI + transcript
    if "turn_index" not in st.session_state:
        st.session_state.turn_index = 0
    if "transcript_id" not in st.session_state:
        timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
        st.session_state.transcript_id = "_".join(["streamlit", safe_slug(PROVIDER_NAME), timestamp])


def reset_conversation() -> None:
    st.session_state.history = []
    st.session_state.turns = []
    st.session_state.turn_index = 0
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    st.session_state.transcript_id = "_".join(["streamlit", safe_slug(PROVIDER_NAME), timestamp])


init_session_state()

system_prompt_path = ARTIFACTS_DIR / "system_prompt.md"
tools_path = ARTIFACTS_DIR / "tools.yaml"
system_prompt_text = system_prompt_path.read_text(encoding="utf-8")
tool_declarations = load_tool_declarations(tools_path)
openai_tools = to_openai_tools(tool_declarations)
provider = make_provider(PROVIDER_NAME)

with st.sidebar:
    st.header("Settings")
    st.text_input("Provider", value=PROVIDER_NAME, disabled=True)
    model = st.text_input("Model", value=getattr(provider, "default_model", ""))
    version_label = st.text_input("Version label", value="v4")
    history_window = st.number_input("History window (turn pairs)", min_value=0, max_value=50, value=5, step=1)
    max_tool_rounds = st.number_input("Max tool rounds", min_value=1, max_value=20, value=4, step=1)
    st.caption(f"transcript_id: `{st.session_state.transcript_id}`")
    if st.button("🔄 Reset conversation"):
        reset_conversation()
        st.rerun()

artifact_version = build_artifact_version(version_label, system_prompt_path, tools_path)

st.title("🤖 Research Agent Chat")
st.caption(f"provider=openai · model={model or '(default)'} · artifact_version={artifact_version.artifact_version}")

transcripts_dir = ROOT / "transcripts"
transcript_path = transcripts_dir / f"{st.session_state.transcript_id}.transcript.json"


def render_tool_events(rounds: list[dict[str, Any]]) -> None:
    for round_record in rounds:
        calls = round_record.get("tool_calls") or []
        if not calls:
            continue
        for call, event in zip(calls, round_record.get("tool_results", [])):
            with st.expander(f"🔧 {call['name']}({json.dumps(call['args'], ensure_ascii=False)})"):
                st.json(event.get("result", {}))


# Replay prior turns.
for turn in st.session_state.turns:
    with st.chat_message("user"):
        st.markdown(turn["user"])
    with st.chat_message("assistant"):
        render_tool_events(turn.get("rounds", []))
        st.markdown(turn.get("assistant_text") or "")
        if turn.get("status") == "provider_error":
            st.error(turn.get("error", "Unknown error"))

user_text = st.chat_input("Ask the research agent...")

if user_text:
    st.session_state.turn_index += 1
    messages = [
        {"role": "system", "content": system_prompt_text},
        *trim_history(st.session_state.history, history_window),
        {"role": "user", "content": user_text},
    ]

    turn_record: dict[str, Any] = {
        "turn_index": st.session_state.turn_index,
        "started_at": now_iso(),
        "user": user_text,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
    }

    with st.chat_message("user"):
        st.markdown(user_text)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                result = run_model_tool_loop(
                    provider=provider,
                    messages=messages,
                    tools=openai_tools,
                    model=model or None,
                    max_tool_rounds=int(max_tool_rounds),
                )
                turn_record.update(result)
                assistant_text = result["assistant_text"]
                st.session_state.history.append({"role": "user", "content": user_text})
                st.session_state.history.append({"role": "assistant", "content": assistant_text})
            except Exception as exc:
                turn_record.update({
                    "status": "provider_error",
                    "error": f"{type(exc).__name__}: {str(exc)}",
                })
                assistant_text = None

        render_tool_events(turn_record.get("rounds", []))
        if turn_record["status"] == "provider_error":
            st.error(turn_record["error"])
        else:
            st.markdown(assistant_text or "")

    turn_record["ended_at"] = now_iso()
    st.session_state.turns.append(turn_record)

    transcript = {
        "transcript_id": st.session_state.transcript_id,
        **artifact_version_dict(artifact_version),
        "provider": PROVIDER_NAME,
        "model": model or getattr(provider, "default_model", None),
        "system_prompt": str(system_prompt_path),
        "tools": str(tools_path),
        "history_window": int(history_window),
        "max_tool_rounds": int(max_tool_rounds),
        "created_at": st.session_state.turns[0]["started_at"],
        "turns": st.session_state.turns,
    }
    write_transcript(transcript_path, transcript)