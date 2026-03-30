from __future__ import annotations

from dataclasses import dataclass

from app.sources.inspection import serialize_registered_source
from app.sources.run_input import serialize_crawl_target_selection

from .run_stub import CrawlRunIntent, CrawlRunSourceIntent


_ALLOWED_TASK_STATUSES = frozenset({"pending"})
_ALLOWED_TASK_EXECUTION_MODES = frozenset({"crawl_executor_placeholder"})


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
class CrawlTaskRequest:
    run_intent: CrawlRunIntent
    source_intent: CrawlRunSourceIntent
    task_order: int
    task_status: str = "pending"
    intended_execution_mode: str = "crawl_executor_placeholder"

    def __post_init__(self) -> None:
        if not isinstance(self.run_intent, CrawlRunIntent):
            raise ValueError("run_intent must be a CrawlRunIntent instance")

        if not isinstance(self.source_intent, CrawlRunSourceIntent):
            raise ValueError("source_intent must be a CrawlRunSourceIntent instance")

        if not isinstance(self.task_order, int) or isinstance(self.task_order, bool):
            raise ValueError("task_order must be a positive integer")
        if self.task_order <= 0:
            raise ValueError("task_order must be a positive integer")

        object.__setattr__(
            self,
            "task_status",
            _normalize_choice(
                self.task_status,
                field_name="task_status",
                allowed_values=_ALLOWED_TASK_STATUSES,
            ),
        )
        object.__setattr__(
            self,
            "intended_execution_mode",
            _normalize_choice(
                self.intended_execution_mode,
                field_name="intended_execution_mode",
                allowed_values=_ALLOWED_TASK_EXECUTION_MODES,
            ),
        )

        if self.task_order > self.run_intent.source_count:
            raise ValueError("task_order must reference a selected run-intent source")

        expected_source_intent = self.run_intent.source_intents[self.task_order - 1]
        if self.source_intent != expected_source_intent:
            raise ValueError(
                "crawl task request source_intent must match the run-intent task order"
            )

    @property
    def generated_at(self) -> str:
        return self.run_intent.generated_at


def materialize_crawl_task_requests(
    run_intent: CrawlRunIntent,
) -> tuple[CrawlTaskRequest, ...]:
    if not isinstance(run_intent, CrawlRunIntent):
        raise ValueError("run_intent must be a CrawlRunIntent instance")

    return tuple(
        CrawlTaskRequest(
            run_intent=run_intent,
            source_intent=source_intent,
            task_order=index,
        )
        for index, source_intent in enumerate(run_intent.source_intents, start=1)
    )


def serialize_crawl_task_request(
    task_request: CrawlTaskRequest,
) -> dict[str, object]:
    return {
        "task_order": task_request.task_order,
        "task_status": task_request.task_status,
        "intended_execution_mode": task_request.intended_execution_mode,
        "run_identity": {
            "generated_at": task_request.generated_at,
            "runner_kind": task_request.run_intent.runner_kind,
        },
        "run_metadata": {
            "execution_enabled": task_request.run_intent.execution_enabled,
            "execution_mode": task_request.run_intent.execution_mode,
            "runner_kind": task_request.run_intent.runner_kind,
            "source_count": task_request.run_intent.source_count,
            "status": task_request.run_intent.status,
        },
        "source": serialize_registered_source(task_request.source_intent.source),
        "source_intent": {
            "intended_action": task_request.source_intent.intended_action,
            "run_order": task_request.source_intent.run_order,
            "status": task_request.source_intent.status,
        },
    }


def serialize_crawl_task_requests(
    run_intent: CrawlRunIntent,
) -> dict[str, object]:
    task_requests = materialize_crawl_task_requests(run_intent)
    return {
        "payload_kind": "crawl_task_requests",
        "generated_at": run_intent.generated_at,
        "selection": serialize_crawl_target_selection(run_intent.selection),
        "source_count": run_intent.source_count,
        "run_metadata": {
            "execution_enabled": run_intent.execution_enabled,
            "execution_mode": run_intent.execution_mode,
            "runner_kind": run_intent.runner_kind,
            "status": run_intent.status,
        },
        "task_count": len(task_requests),
        "tasks": [
            serialize_crawl_task_request(task_request)
            for task_request in task_requests
        ],
    }
