"""FastJob token audit harness."""

from typing import Any

__all__ = ["run_cost_audit", "run_token_audit"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from app.cost_audit.runner import run_cost_audit, run_token_audit

        return {"run_cost_audit": run_cost_audit, "run_token_audit": run_token_audit}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
