"""Latency measurement helpers for LLM calls."""

from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass
class LatencyTimer:
    """Monotonic timer with optional time-to-first-token capture."""

    started_ns: int
    first_token_ns: int | None = None

    @classmethod
    def start(cls) -> "LatencyTimer":
        return cls(started_ns=time.perf_counter_ns())

    def mark_first_token(self) -> None:
        if self.first_token_ns is None:
            self.first_token_ns = time.perf_counter_ns()

    def elapsed_ms(self) -> int:
        return max(0, round((time.perf_counter_ns() - self.started_ns) / 1_000_000))

    def time_to_first_token_ms(self) -> int | None:
        if self.first_token_ns is None:
            return None
        return max(0, round((self.first_token_ns - self.started_ns) / 1_000_000))
