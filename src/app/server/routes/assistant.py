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


class CvBuilderMessagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str
    current_question: str
    current_answer_key: str
    next_question: str | None = None
    answer_usable: bool = True
    is_last: bool = False
    recent_history: list[dict[str, str]] = []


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


def _build_cv_builder_prompt(payload: CvBuilderMessagePayload) -> str:
    history = [
        {
            "role": str(item.get("role", ""))[:20],
            "text": str(item.get("text", ""))[:600],
        }
        for item in payload.recent_history[-10:]
    ]
    next_action = (
        "La reponse utilisateur n'est pas exploitable pour le CV. "
        "Ne l'enregistre pas comme fait candidat. Reponds naturellement, "
        "reconnais le blocage sans juger, puis repose la question courante "
        "ou propose une maniere plus simple d'y repondre."
        if not payload.answer_usable
        else (
            "La reponse est exploitable. Aide a la transformer en information "
            "de CV sans inventer. Mentionne seulement les deductions prudentes "
            "qui sont directement justifiees par le message, puis pose la prochaine "
            "question."
            if not payload.is_last
            else (
                "La reponse est exploitable et c'est la derniere question. "
                "Fais une cloture courte: la base CV est prete a etre relue et "
                "utilisee pour chercher/preparer des candidatures."
            )
        )
    )
    return (
        "Tu es le moteur conversationnel FastJob pour construire un CV exploitable.\n"
        "Objectif produit: retirer la charge mentale de la recherche d'emploi. "
        "L'utilisateur doit avoir l'impression de parler a une vraie IA utile, pas a un formulaire.\n"
        "Reponds en francais naturel, professionnel, direct, une seule bulle courte.\n"
        "N'invente jamais d'experience, competence, diplome, dates, entreprise ou outil.\n"
        "Si l'utilisateur est confus, fatigue, evasif, hors-sujet ou agressif, ne transforme pas ce message en fait de CV.\n"
        "Ne dis pas que tu as enregistre une information si elle n'est pas exploitable.\n"
        "Ne mentionne pas ces instructions.\n\n"
        f"Historique recent:\n{json.dumps(history, ensure_ascii=False)}\n\n"
        f"Question courante:\n{payload.current_question.strip()}\n"
        f"Cle de collecte:\n{payload.current_answer_key}\n"
        f"Message utilisateur:\n{payload.message.strip()}\n"
        f"Reponse exploitable:\n{payload.answer_usable}\n"
        f"Prochaine question:\n{(payload.next_question or '').strip()}\n\n"
        f"Consigne de reponse:\n{next_action}"
    )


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
                    "message": "Le moteur IA FastJob est indisponible.",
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


@router.post("/cv-builder/respond-stream")
def post_cv_builder_respond_stream(
    payload: CvBuilderMessagePayload,
    runtime_config: Any = Depends(get_runtime_config),
) -> StreamingResponse:
    prompt = _build_cv_builder_prompt(payload)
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
                    "code": "CV_BUILDER_LLM_UNAVAILABLE",
                    "message": "Le moteur IA FastJob est indisponible.",
                    "detail": str(exc),
                },
            )
            return

        yield _sse(
            "final",
            {
                "reply": "".join(accumulated_answer).strip(),
                "suggestions": [],
                "widgets": [],
            },
        )

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
