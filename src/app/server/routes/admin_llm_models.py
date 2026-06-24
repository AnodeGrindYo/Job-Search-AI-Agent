"""Admin routes for local LLM model operations.

The routes are intentionally thin wrappers over Ollama's local HTTP API. They
never log prompts, responses, tokens or credentials, and they return degraded
status payloads when Ollama is unavailable.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from app.auth.session import AuthUser, require_admin
from app.config import load_config
from app.llm.ollama_client import generate

router = APIRouter(prefix="/admin/llm-models", tags=["admin", "llm-models"])

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_TIMEOUT_SECONDS = 5
OLLAMA_PULL_TIMEOUT_SECONDS = 1800


class ModelNamePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=180)


class ModelPullPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=180)
    insecure: bool = False


class ModelDeletePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=180)
    confirm: bool = False


class ModelTestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=180)
    prompt: str = Field(default="Reponds uniquement: OK", min_length=1, max_length=2000)
    timeout_seconds: int = Field(default=60, ge=1, le=300)


def _request_json(
    path: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: int = OLLAMA_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        f"{OLLAMA_BASE_URL}{path}",
        data=data,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        method=method,
    )
    with urlopen(request, timeout=timeout) as response:
        raw = response.read().decode("utf-8").strip()
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Ollama pull can stream newline-delimited JSON. Return the last event.
        last: dict[str, Any] = {}
        for line in raw.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                last = event
        return last


def _safe_ollama_call(path: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        return _request_json(path), None
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return None, str(exc)


def _configured_models() -> dict[str, str | None]:
    try:
        config = load_config()
    except Exception:
        return {"primary_model": None, "secondary_model": None}
    return {
        "primary_model": config.llm.primary_model,
        "secondary_model": config.llm.secondary_model,
    }


def _serialize_models(payload: dict[str, Any] | None) -> list[dict[str, Any]]:
    models = (payload or {}).get("models")
    if not isinstance(models, list):
        return []
    serialized: list[dict[str, Any]] = []
    for model in models:
        if not isinstance(model, dict):
            continue
        details = model.get("details")
        serialized.append(
            {
                "name": model.get("name") or model.get("model"),
                "model": model.get("model") or model.get("name"),
                "size": model.get("size"),
                "size_vram": model.get("size_vram"),
                "digest": model.get("digest"),
                "modified_at": model.get("modified_at"),
                "expires_at": model.get("expires_at"),
                "details": details if isinstance(details, dict) else {},
            }
        )
    return serialized


@router.get("/status")
def admin_llm_model_status(
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Return Ollama status, installed models and running models."""
    with ThreadPoolExecutor(max_workers=3) as executor:
        version_future = executor.submit(_safe_ollama_call, "/api/version")
        tags_future = executor.submit(_safe_ollama_call, "/api/tags")
        running_future = executor.submit(_safe_ollama_call, "/api/ps")
        version, version_error = version_future.result()
        tags, tags_error = tags_future.result()
        running, running_error = running_future.result()
    reachable = version_error is None and tags_error is None
    return {
        "data": {
            "base_url": OLLAMA_BASE_URL,
            "reachable": reachable,
            "version": (version or {}).get("version"),
            "configured_models": _configured_models(),
            "available_models": _serialize_models(tags),
            "running_models": _serialize_models(running),
            "available_model_count": len(_serialize_models(tags)),
            "running_model_count": len(_serialize_models(running)),
            "error": version_error or tags_error or running_error,
        }
    }


@router.get("/show")
def admin_show_llm_model(
    name: str = Query(min_length=1, max_length=180),
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Return Ollama model metadata for one local model."""
    try:
        data = _request_json("/api/show", method="POST", payload={"name": name})
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail=f"Ollama unavailable: {exc}") from exc
    return {"data": data}


@router.post("/pull")
def admin_pull_llm_model(
    payload: ModelPullPayload,
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Pull a model into the local Ollama store."""
    try:
        data = _request_json(
            "/api/pull",
            method="POST",
            payload={"name": payload.name, "stream": False, "insecure": payload.insecure},
            timeout=OLLAMA_PULL_TIMEOUT_SECONDS,
        )
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail=f"Ollama pull failed: {exc}") from exc
    return {"data": {"name": payload.name, "result": data}}


@router.post("/delete")
def admin_delete_llm_model(
    payload: ModelDeletePayload,
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Delete a local Ollama model after explicit confirmation."""
    if not payload.confirm:
        raise HTTPException(status_code=422, detail="confirm is required")
    try:
        data = _request_json(
            "/api/delete",
            method="DELETE",
            payload={"name": payload.name},
            timeout=OLLAMA_TIMEOUT_SECONDS,
        )
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail=f"Ollama delete failed: {exc}") from exc
    return {"data": {"name": payload.name, "deleted": True, "result": data}}


@router.post("/test")
def admin_test_llm_model(
    payload: ModelTestPayload,
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Run a short model smoke test without storing the prompt or response."""
    started = time.perf_counter()
    try:
        response = generate(
            payload.prompt,
            model=payload.name,
            timeout=payload.timeout_seconds,
            temperature=0.0,
        )
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {
            "data": {
                "name": payload.name,
                "ok": False,
                "latency_ms": latency_ms,
                "error": exc.__class__.__name__,
            }
        }
    latency_ms = int((time.perf_counter() - started) * 1000)
    return {
        "data": {
            "name": payload.name,
            "ok": True,
            "latency_ms": latency_ms,
            "response_chars": len(response),
        }
    }
