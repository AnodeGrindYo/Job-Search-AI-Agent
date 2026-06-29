# INIT-0164 - Real token audit with MCP agent paths

## Status

DONE

## Scope

Replace the prior synthetic cost-estimate audit with a token-only audit that:

- creates synthetic users from `docs/audit_scenario/fastjob_llm_cost_audit_scenarios.json`;
- executes scenario/persona paths through existing FastJob prompt builders and safe app surfaces;
- includes the agent-facing MCP surface in call traces and coverage rows;
- logs one JSONL row per LLM call that would be made;
- exports `token_audit_llm_calls.jsonl`, `token_audit_runs.jsonl`,
  `token_audit_coverage_matrix.csv`, `token_audit_report.json`,
  `token_audit_report.md`, and `token_audit_business_plan_summary.md`;
- reports tokens only, not EUR/USD costs.

## Files

- `src/app/cost_audit/`
- `src/app/cli/cost_audit.py`
- `src/app/cli/main.py`
- `src/app/cli/command_registry.py`
- `tests/test_cost_audit.py`

## Verification

- `python -m compileall -q src\app\cost_audit src\app\cli\cost_audit.py src\app\cli\main.py` passed.
- `python -m app.cost_audit.run --scenarios fastjob_llm_cost_audit_scenarios.json --mode tokenizer_only --output .tmp\token-audit-smoke3` passed.
- `python -m unittest tests.test_cost_audit tests.test_server_mcp -v` passed: 27 tests OK.
- `python dev.py validate` passed: tracking and branch governance passed, 3752 tests OK, skipped=9, UI bundle build succeeded, validation smoke check completed.

## Commits

Pending.

## Follow-up Notes

`tokenizer_only` builds final prompts through product code and tokenizes them
with the repository audit tokenizer. `real_llm` remains guarded by
`FASTJOB_COST_AUDIT_ALLOW_EXTERNAL=1`.
