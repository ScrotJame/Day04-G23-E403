from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

import chat as chat_lib
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version

ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
TRANSCRIPTS_DIR = ROOT / "transcripts"
PROVIDERS = ["openrouter", "openai", "anthropic", "gemini"]

# Any tool error can end up echoing raw exception text (e.g. Telegram's HTTPError
# includes the request URL, which embeds the bot token). Strip known secret values
# out of anything before it is rendered or written to the transcript file.
SECRET_ENV_VARS = [
    "OPENROUTER_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY",
    "TAVILY_API_KEY", "FIRECRAWL_API_KEY", "RAPIDAPI_KEY",
    "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID",
]


def redact(value: Any) -> Any:
    secrets = [os.getenv(name) for name in SECRET_ENV_VARS]
    secrets = [s for s in secrets if s]
    if isinstance(value, str):
        redacted = value
        for secret in secrets:
            redacted = redacted.replace(secret, "***REDACTED***")
        return redacted
    if isinstance(value, dict):
        return {k: redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


st.set_page_config(page_title="Research Agent — Demo UI", layout="wide")


def init_session(provider_name: str, model_override: str | None, version_label: str,
                  max_tool_rounds: int, history_window: int) -> None:
    system_prompt_path = ARTIFACTS_DIR / "system_prompt.md"
    tools_path = ARTIFACTS_DIR / "tools.yaml"
    system_prompt = system_prompt_path.read_text(encoding="utf-8")
    openai_tools = to_openai_tools(load_tool_declarations(tools_path))
    provider = make_provider(provider_name)
    selected_model = model_override or getattr(provider, "default_model", None)
    artifact_version = build_artifact_version(version_label, system_prompt_path, tools_path)

    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join([
        chat_lib.safe_slug(version_label),
        chat_lib.safe_slug(provider_name),
        timestamp,
    ])
    transcript_path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"
    transcript = {
        "transcript_id": transcript_id,
        **artifact_version_dict(artifact_version),
        "provider": provider_name,
        "model": selected_model,
        "system_prompt": str(system_prompt_path),
        "tools": str(tools_path),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
        "created_at": chat_lib.now_iso(),
        "updated_at": chat_lib.now_iso(),
        "turns": [],
    }

    st.session_state.provider = provider
    st.session_state.provider_name = provider_name
    st.session_state.model = model_override
    st.session_state.selected_model = selected_model
    st.session_state.system_prompt = system_prompt
    st.session_state.openai_tools = openai_tools
    st.session_state.artifact_version = artifact_version
    st.session_state.transcript = transcript
    st.session_state.transcript_path = transcript_path
    st.session_state.history = []
    st.session_state.turns = []
    st.session_state.max_tool_rounds = max_tool_rounds
    st.session_state.history_window = history_window
    st.session_state.version_label = version_label


def tool_result_ok(event: dict) -> bool:
    result = event.get("result")
    return not (isinstance(result, dict) and result.get("error"))


with st.sidebar:
    st.header("Session config")
    provider_name = st.selectbox(
        "Provider", PROVIDERS,
        index=PROVIDERS.index(st.session_state.get("provider_name", "openrouter")),
    )
    model_override = st.text_input("Model override (optional)", value=st.session_state.get("model") or "")
    version_label = st.text_input("Version label", value=st.session_state.get("version_label", "v0"))
    max_tool_rounds = st.number_input("Max tool rounds", min_value=1, max_value=10,
                                       value=st.session_state.get("max_tool_rounds", 4))
    history_window = st.number_input("History window (turns)", min_value=0, max_value=20,
                                      value=st.session_state.get("history_window", 5))

    if st.button("Start / Restart session", type="primary"):
        try:
            init_session(provider_name, model_override.strip() or None, version_label.strip() or "v0",
                         int(max_tool_rounds), int(history_window))
        except Exception as exc:
            st.error(f"Không khởi tạo được provider: {type(exc).__name__}: {exc}")
        else:
            st.rerun()

    if "transcript_path" in st.session_state:
        av = st.session_state.artifact_version
        st.divider()
        st.subheader("Artifact version")
        st.code(av.artifact_version, language="text")
        st.caption(f"prompt_hash={av.prompt_hash[:12]}  tools_hash={av.tools_hash[:12]}")
        st.caption(f"provider={st.session_state.provider_name}  model={st.session_state.selected_model}")
        st.caption(f"transcript: {st.session_state.transcript_path.name}")
        st.download_button(
            "⬇️ Tải transcript JSON",
            data=json.dumps(redact(st.session_state.transcript), ensure_ascii=False, indent=2),
            file_name=st.session_state.transcript_path.name,
            mime="application/json",
            use_container_width=True,
        )

    st.divider()
    st.caption("⚠️ Không nhập secrets/API key vào ô chat — nội dung chat có thể bị log vào transcript.")

st.title("Research Agent — Demo UI")
st.caption("Mỗi prompt hiển thị đầy đủ tool nào được gọi, args gì, và kết quả/lỗi ra sao — theo từng round.")

if "transcript_path" not in st.session_state:
    st.info("Chọn cấu hình ở sidebar rồi bấm **Start / Restart session** để bắt đầu.")
    st.stop()

for turn in st.session_state.turns:
    with st.chat_message("user"):
        st.write(turn["user"])
    with st.chat_message("assistant"):
        st.write(turn["assistant_text"])
        with st.expander(f"Tool trace — turn {turn['turn_index']} — status={turn['status']}"):
            if not turn["rounds"]:
                st.caption("(no rounds)")
            for round_record in turn["rounds"]:
                st.markdown(f"**Round {round_record['round']}**")
                if not round_record["tool_calls"]:
                    st.caption("(no tool call this round)")
                    continue
                for call, event in zip(round_record["tool_calls"], round_record["tool_results"]):
                    badge = "✅" if tool_result_ok(event) else "❌"
                    st.markdown(f"- `{call['name']}` args=`{json.dumps(call['args'], ensure_ascii=False)}` {badge}")
                    st.json(event.get("result"))

user_text = st.chat_input("Nhập yêu cầu...")
if user_text:
    turn_index = len(st.session_state.turns) + 1
    messages = [
        {"role": "system", "content": st.session_state.system_prompt},
        *chat_lib.trim_history(st.session_state.history, st.session_state.history_window),
        {"role": "user", "content": user_text},
    ]

    turn_record = {
        "turn_index": turn_index,
        "started_at": chat_lib.now_iso(),
        "user": user_text,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
    }

    with st.spinner("Agent đang xử lý..."):
        try:
            result = chat_lib.run_model_tool_loop(
                provider=st.session_state.provider,
                messages=messages,
                tools=st.session_state.openai_tools,
                model=st.session_state.model,
                max_tool_rounds=st.session_state.max_tool_rounds,
            )
            turn_record.update(result)
            assistant_text = result["assistant_text"]
            st.session_state.history.append({"role": "user", "content": user_text})
            st.session_state.history.append({"role": "assistant", "content": assistant_text})
        except Exception as exc:
            turn_record.update({
                "status": "provider_error",
                "error": f"{type(exc).__name__}: {exc}",
                "assistant_text": f"[provider_error] {exc}",
            })

    turn_record["ended_at"] = chat_lib.now_iso()
    turn_record = redact(turn_record)
    st.session_state.turns.append(turn_record)
    st.session_state.transcript["turns"].append(turn_record)
    chat_lib.write_transcript(st.session_state.transcript_path, st.session_state.transcript)

    st.rerun()
