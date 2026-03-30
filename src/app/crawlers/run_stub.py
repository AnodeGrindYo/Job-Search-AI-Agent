from __future__ import annotations

from dataclasses import dataclass

from app.sources.registry import RegisteredSource
from app.sources.run_input import (
    CrawlRunInput,
    CrawlRunSourceInput,
    serialize_crawl_run_source_input,
    serialize_crawl_target_selection,
)


_ALLOWED_RUNNER_KINDS = frozenset({"local_stub"})
_ALLOWED_EXECUTION_MODES = frozenset({"stub"})
_ALLOWED_RUN_STATUSES = frozenset({"planned"})
_ALLOWED_SOURCE_ACTIONS = frozenset({"crawl_source"})
_ALLOWED_SOURCE_STATUSES = frozenset({"planned"})


def _normalize_required_text(value: str, *, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a non-empty string")

    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be a non-empty string")

    return normalized


def _normalize_choice(
    value: str,
    *,
    field_name: str,
    allowed_values: frozenset[str],
) -> str:
    normalized = _normalize_required_text(value, field_name=field_name)
    if normalized not in allowed_values:
        allowed_list = ", ".join(sorted(allowed_values))
        raise ValueError(f"{field_name} must be one of: {allowed_list}")
    return normalized


@dataclass(frozen=True, slots=True)
class CrawlRunSourceIntent:
    run_source: CrawlRunSourceInput
    intended_action: str = "crawl_source"
    status: str = "planned"

    def __post_init__(self) -> None:
        if not isinstance(self.run_source, CrawlRunSourceInput):
            raise ValueError("run_source must be a CrawlRunSourceInput instance")

        object.__setattr__(
            self,
            "intended_action",
            _normalize_choice(
                self.intended_action,
                field_name="intended_action",
                allowed_values=_ALLOWED_SOURCE_ACTIONS,
            ),
        )
        object.__setattr__(
            self,
            "status",
            _normalize_choice(
                self.status,
                field_name="status",
                allowed_values=_ALLOWED_SOURCE_STATUSES,
            ),
        )

    @property
    def run_order(self) -> int:
        return self.run_source.run_order

    @property
    def source(self) -> RegisteredSource:
        return self.run_source.source


@dataclass(frozen=True, slots=True)
class CrawlRunIntent:
    run_input: CrawlRunInput
    source_intents: tuple[CrawlRunSourceIntent, ...]
    runner_kind: str = "local_stub"
    execution_mode: str = "stub"
    execution_enabled: bool = False
    status: str = "planned"

    def __post_init__(self) -> None:
        if not isinstance(self.run_input, CrawlRunInput):
            raise ValueError("run_input must be a CrawlRunInput instance")

        object.__setattr__(
            self,
            "runner_kind",
            _normalize_choice(
                self.runner_kind,
                field_name="runner_kind",
                allowed_values=_ALLOWED_RUNNER_KINDS,
            ),
        )
        object.__setattr__(
            self,
            "execution_mode",
            _normalize_choice(
                self.execution_mode,
                field_name="execution_mode",
                allowed_values=_ALLOWED_EXECUTION_MODES,
            ),
        )
        object.__setattr__(
            self,
            "status",
            _normalize_choice(
                self.status,
                field_name="status",
                allowed_values=_ALLOWED_RUN_STATUSES,
            ),
        )

        if self.execution_enabled:
            raise ValueError(
                "crawl run intent must keep execution_enabled set to False in stub mode"
            )

        if len(self.source_intents) != self.run_input.source_count:
            raise ValueError(
                "crawl run intent source_intents must match the prepared crawl run input"
            )

        if tuple(intent.run_source for intent in self.source_intents) != self.run_input.sources:
            raise ValueError(
                "crawl run intent source_intents must preserve the prepared run-input order"
            )

    @property
    def generated_at(self) -> str:
        return self.run_input.generated_at

    @property
    def selection(self):
        return self.run_input.selection

    @property
    def source_count(self) -> int:
        return len(self.source_intents)


def materialize_crawl_run_intent(run_input: CrawlRunInput) -> CrawlRunIntent:
    if not isinstance(run_input, CrawlRunInput):
        raise ValueError("run_input must be a CrawlRunInput instance")

    return CrawlRunIntent(
        run_input=run_input,
        source_intents=tuple(
            CrawlRunSourceIntent(run_source=run_source)
            for run_source in run_input.sources
        ),
    )


def serialize_crawl_run_source_intent(
    source_intent: CrawlRunSourceIntent,
) -> dict[str, object]:
    payload = serialize_crawl_run_source_input(source_intent.run_source)
    payload["intended_action"] = source_intent.intended_action
    payload["status"] = source_intent.status
    return payload


def serialize_crawl_run_intent(
    run_intent: CrawlRunIntent,
) -> dict[str, object]:
    return {
        "payload_kind": "crawl_run_intent",
        "generated_at": run_intent.generated_at,
        "selection": serialize_crawl_target_selection(run_intent.selection),
        "source_count": run_intent.source_count,
        "run_metadata": {
            "execution_enabled": run_intent.execution_enabled,
            "execution_mode": run_intent.execution_mode,
            "runner_kind": run_intent.runner_kind,
            "status": run_intent.status,
        },
        "sources": [
            serialize_crawl_run_source_intent(source_intent)
            for source_intent in run_intent.source_intents
        ],
    }
