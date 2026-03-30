from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, Sequence

from .task_requests import CrawlTaskRequest

# Allowed dispatch statuses
_ALLOWED_DISPATCH_STATUSES = frozenset({"accepted", "skipped", "deferred"})

@dataclass(frozen=True, slots=True)
class DispatchDecision:
    task_request: CrawlTaskRequest
    dispatch_order: int
    dispatch_status: str = "accepted"
    intended_executor: str = "executor_placeholder"
    reason: Optional[str] = None
    dispatch_metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.task_request, CrawlTaskRequest):
            raise ValueError("task_request must be a CrawlTaskRequest instance")
        if not isinstance(self.dispatch_order, int) or self.dispatch_order <= 0:
            raise ValueError("dispatch_order must be a positive integer")
        if self.dispatch_status not in _ALLOWED_DISPATCH_STATUSES:
            raise ValueError(f"dispatch_status must be one of: {', '.join(sorted(_ALLOWED_DISPATCH_STATUSES))}")


def materialize_dispatch_decisions(
    task_requests: Sequence[CrawlTaskRequest],
) -> tuple[DispatchDecision, ...]:
    # Deterministic: accept all by default, ordered as input
    return tuple(
        DispatchDecision(
            task_request=task_request,
            dispatch_order=index,
            dispatch_status="accepted",
            intended_executor="executor_placeholder",
        )
        for index, task_request in enumerate(task_requests, start=1)
    )


def serialize_dispatch_decision(decision: DispatchDecision) -> dict[str, Any]:
    return {
        "dispatch_order": decision.dispatch_order,
        "dispatch_status": decision.dispatch_status,
        "intended_executor": decision.intended_executor,
        "reason": decision.reason,
        "task_request": {
            "task_order": decision.task_request.task_order,
            "task_status": decision.task_request.task_status,
            "intended_execution_mode": decision.task_request.intended_execution_mode,
        },
        "dispatch_metadata": decision.dispatch_metadata,
    }


def serialize_dispatch_decisions(decisions: Sequence[DispatchDecision]) -> list[dict[str, Any]]:
    return [serialize_dispatch_decision(d) for d in decisions]
