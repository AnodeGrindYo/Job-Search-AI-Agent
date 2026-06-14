"""LLM token-usage accounting for the FastJob business model.

This package records how many tokens each user consumes through the local
model layer, separating synthetic (automated test) traffic from real human
testers, so per-user cost can be studied for pricing.

Modules:
- context: request-scoped current user id (ContextVar).
- pricing: model -> estimated cost mapping.
- ledger: persistence + aggregation of llm_usage rows.
- recorder: wires the Ollama client's usage hook to the ledger.
"""
