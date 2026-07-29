from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import now_iso, run_model_tool_loop, safe_slug, trim_history, write_transcript
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version


ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
RUNS_DIR = ROOT / "runs"
TRANSCRIPTS_DIR = ROOT / "transcripts"
SYSTEM_PROMPT_PATH = ARTIFACTS_DIR / "system_prompt.md"
TOOLS_PATH = ARTIFACTS_DIR / "tools.yaml"


def new_transcript(
    *,
    version: str,
    provider: str,
    model: str | None,
    history_window: int,
    max_tool_rounds: int,
) -> tuple[Path, dict[str, Any]]:
    artifact = build_artifact_version(version, SYSTEM_PROMPT_PATH, TOOLS_PATH)
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join([safe_slug(version), safe_slug(provider), "ui", timestamp])
    path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"
    transcript = {
        "transcript_id": transcript_id,
        **artifact_version_dict(artifact),
        "provider": provider,
        "model": model,
        "interface": "streamlit",
        "system_prompt": str(SYSTEM_PROMPT_PATH.relative_to(ROOT)),
        "tools": str(TOOLS_PATH.relative_to(ROOT)),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "turns": [],
    }
    write_transcript(path, transcript)
    return path, transcript


def render_trace(turn: dict[str, Any]) -> None:
    rounds = turn.get("rounds") or []
    if not rounds:
        return
    with st.expander(f"Tool trace · {len(rounds)} round(s)", expanded=False):
        for round_record in rounds:
            st.markdown(f"**Round {round_record.get('round')}**")
            calls = round_record.get("tool_calls") or []
            if not calls:
                st.caption("No tool call; model returned the final response.")
            for index, call in enumerate(calls, start=1):
                st.code(
                    json.dumps(
                        {"name": call.get("name"), "args": call.get("args", {})},
                        ensure_ascii=False,
                        indent=2,
                    ),
                    language="json",
                )
                results = round_record.get("tool_results") or []
                if index <= len(results):
                    event = results[index - 1]
                    result = event.get("result")
                    error = result.get("error") if isinstance(result, dict) else None
                    st.caption(f"Status: {'ERROR · ' + str(error) if error else 'OK'}")
                    st.json(result, expanded=False)


def load_run_evidence() -> list[dict[str, Any]]:
    evidence: list[dict[str, Any]] = []
    for path in sorted(RUNS_DIR.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        evidence.append(
            {
                "file": path.name,
                "version": data.get("version"),
                "suite": data.get("suite"),
                "artifact_version": data.get("artifact_version"),
                **(data.get("summary") or {}),
            }
        )
    return evidence


st.set_page_config(page_title="G23 Research Agent", page_icon="🔎", layout="wide")
st.title("🔎 G23 Research Agent")
st.caption("Evidence-driven web and social research with visible tool traces.")

with st.sidebar:
    st.header("Run configuration")
    provider_name = st.selectbox("Provider", ["gemini", "openrouter", "openai", "anthropic"], index=0)
    version = st.text_input("Artifact version", value="v3")
    model_default = "gemini-3.1-flash-lite" if provider_name == "gemini" else ""
    model_text = st.text_input("Model override", value=model_default)
    selected_model = model_text.strip() or None
    history_window = st.slider("History window", 1, 10, 5)
    max_tool_rounds = st.slider("Max tool rounds", 1, 6, 4)

    artifact = build_artifact_version(version, SYSTEM_PROMPT_PATH, TOOLS_PATH)
    st.subheader("Artifact")
    st.code(artifact.artifact_version, language=None)
    st.caption(f"Prompt hash: `{artifact.prompt_hash}`")
    st.caption(f"Tools hash: `{artifact.tools_hash}`")

    if st.button("New transcript", width="stretch"):
        for key in ("ui_history", "ui_turns", "ui_transcript", "ui_transcript_path", "ui_config"):
            st.session_state.pop(key, None)
        st.rerun()

config = (version, provider_name, selected_model, history_window, max_tool_rounds)
if "ui_config" not in st.session_state:
    st.session_state.ui_config = config
if st.session_state.ui_config != config and st.session_state.get("ui_turns"):
    st.warning("Configuration changed. Click “New transcript” before continuing so evidence stays version-consistent.")

if "ui_history" not in st.session_state:
    st.session_state.ui_history = []
if "ui_turns" not in st.session_state:
    st.session_state.ui_turns = []
if "ui_transcript" not in st.session_state:
    transcript_path, transcript = new_transcript(
        version=version,
        provider=provider_name,
        model=selected_model or getattr(make_provider(provider_name), "default_model", None),
        history_window=history_window,
        max_tool_rounds=max_tool_rounds,
    )
    st.session_state.ui_transcript_path = transcript_path
    st.session_state.ui_transcript = transcript

chat_tab, evidence_tab = st.tabs(["Chat & trace", "Version evidence"])

with chat_tab:
    st.caption(
        f"Transcript: `{Path(st.session_state.ui_transcript_path).relative_to(ROOT)}` · "
        f"Artifact: `{st.session_state.ui_transcript.get('artifact_version')}`"
    )

    for turn in st.session_state.ui_turns:
        with st.chat_message("user"):
            st.markdown(turn["user"])
        with st.chat_message("assistant"):
            if turn.get("status") == "provider_error":
                st.error(turn.get("error", "Provider error"))
            else:
                st.markdown(turn.get("assistant_text") or "_No text response._")
            render_trace(turn)

    user_text = st.chat_input("Ask for web research, social posts, a URL summary, or a source audit…")
    if user_text:
        with st.chat_message("user"):
            st.markdown(user_text)

        turn_record: dict[str, Any] = {
            "turn_index": len(st.session_state.ui_turns) + 1,
            "started_at": now_iso(),
            "user": user_text,
            "status": "started",
            "assistant_text": None,
            "rounds": [],
            "tool_events": [],
        }

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")},
            *trim_history(st.session_state.ui_history, history_window),
            {"role": "user", "content": user_text},
        ]

        with st.chat_message("assistant"):
            try:
                with st.spinner("Researching…"):
                    declarations = load_tool_declarations(TOOLS_PATH)
                    result = run_model_tool_loop(
                        provider=make_provider(provider_name),
                        messages=messages,
                        tools=to_openai_tools(declarations),
                        model=selected_model,
                        max_tool_rounds=max_tool_rounds,
                    )
                turn_record.update(result)
                st.markdown(result.get("assistant_text") or "_No text response._")
                render_trace(turn_record)
                st.session_state.ui_history.extend(
                    [
                        {"role": "user", "content": user_text},
                        {"role": "assistant", "content": result.get("assistant_text") or ""},
                    ]
                )
            except Exception as exc:
                turn_record.update(
                    {
                        "status": "provider_error",
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
                st.error(turn_record["error"])

        turn_record["ended_at"] = now_iso()
        st.session_state.ui_turns.append(turn_record)
        st.session_state.ui_transcript["turns"].append(turn_record)
        write_transcript(
            Path(st.session_state.ui_transcript_path),
            st.session_state.ui_transcript,
        )

with evidence_tab:
    st.subheader("Saved eval runs")
    st.caption("Compare the same fixed base suite across artifact versions.")
    evidence = load_run_evidence()
    if evidence:
        st.dataframe(
            evidence,
            width="stretch",
            hide_index=True,
            column_order=[
                "version",
                "suite",
                "case_accuracy",
                "tool_routing_accuracy",
                "argument_accuracy",
                "multiturn_accuracy",
                "provider_error_cases",
                "artifact_version",
                "file",
            ],
        )
    else:
        st.info("No eval run JSON files found yet.")
