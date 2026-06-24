"""LLM observability primitives for FastJobCrawler.

The package keeps critical metrics in the local SQLite database and treats
external observability tools as optional sinks.
"""

from app.llm_observability.gateway import LLMObservabilityGateway, record_observed_call
from app.llm_observability.schemas import (
    LLMCallRecord,
    ObservabilityIntegration,
    PromptEvaluationRecord,
    PromptVersionRecord,
)

__all__ = [
    "LLMCallRecord",
    "LLMObservabilityGateway",
    "ObservabilityIntegration",
    "PromptEvaluationRecord",
    "PromptVersionRecord",
    "record_observed_call",
]
