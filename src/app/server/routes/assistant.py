from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Iterator
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict

from app.assistant.concierge import (
    build_bootstrap_reply,
    build_snapshot,
    build_streaming_prompt,
    reply_to_dict,
    route_user_message,
)
from app.auth.session import AuthUser, get_current_user
from app.llm.ollama_client import stream_generate
from app.server.dependencies import get_db, get_runtime_config


router = APIRouter(prefix="/assistant", tags=["assistant"], dependencies=[Depends(get_current_user)])


class AssistantUserMessagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str


@router.get("/bootstrap")
def get_assistant_bootstrap(
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, object]:
    snapshot = build_snapshot(connection, user=current_user)
    return reply_to_dict(build_bootstrap_reply(snapshot))


@router.post("/respond")
def post_assistant_respond(
    payload: AssistantUserMessagePayload,
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, object]:
    snapshot = build_snapshot(connection, user=current_user)
    return reply_to_dict(route_user_message(payload.message, snapshot))


def _sse(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _suffix_prefix_length(text: str, tag: str) -> int:
    limit = min(len(tag) - 1, len(text))
    for size in range(limit, 0, -1):
        if tag.startswith(text[-size:]):
            return size
    return 0


def _split_model_stream(chunks: Iterable[str]) -> Iterator[tuple[str, str]]:
    buffer = ""
    in_thought = False
    for chunk in chunks:
        buffer += chunk
        while buffer:
            tag = "</think>" if in_thought else "<think>"
            index = buffer.find(tag)
            if index >= 0:
                text = buffer[:index]
                if text:
                    yield ("thought_delta" if in_thought else "answer_delta", text)
                buffer = buffer[index + len(tag) :]
                in_thought = not in_thought
                continue

            keep = _suffix_prefix_length(buffer, tag)
            text = buffer[:-keep] if keep else buffer
            if text:
                yield ("thought_delta" if in_thought else "answer_delta", text)
            buffer = buffer[-keep:] if keep else ""
            break

    if buffer:
        yield ("thought_delta" if in_thought else "answer_delta", buffer)


@router.post("/respond-stream")
def post_assistant_respond_stream(
    payload: AssistantUserMessagePayload,
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
    runtime_config: Any = Depends(get_runtime_config),
) -> StreamingResponse:
    snapshot = build_snapshot(connection, user=current_user)
    routed_reply = route_user_message(payload.message, snapshot)
    prompt = build_streaming_prompt(
        message=payload.message,
        snapshot=snapshot,
        routed_reply=routed_reply,
    )
    model = runtime_config.llm.primary_model

    def events() -> Iterator[str]:
        accumulated_answer: list[str] = []
        yield _sse("metadata", {"model": model, "streaming": "ollama_generate"})
        try:
            chunks = stream_generate(prompt, model=model)
            for event, text in _split_model_stream(chunks):
                if event == "answer_delta":
                    accumulated_answer.append(text)
                yield _sse(event, {"text": text})
        except Exception as exc:
            yield _sse(
                "error",
                {
                    "code": "LLM_STREAM_UNAVAILABLE",
                    "message": "Le streaming du modele local est indisponible.",
                    "detail": str(exc),
                },
            )
            return

        final_reply = reply_to_dict(routed_reply)
        streamed_text = "".join(accumulated_answer).strip()
        final_reply["reply"] = streamed_text
        yield _sse("final", final_reply)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
