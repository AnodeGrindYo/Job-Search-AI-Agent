# INIT-0163 - LLM cost audit harness

## Status

DONE

## Scope

Implement a synthetic LLM consumption audit harness for FastJobCrawler business-plan modelling.

The harness must:

- read `docs/audit_scenario/fastjob_llm_cost_audit_scenarios.json` as the source of scenarios and personas;
- keep real external actions disabled by default;
- support fake-tokenizer mode for CI and guarded real-LLM mode for local measurement;
- log per-call token metadata to JSONL and CSV;
- export aggregate JSON and Markdown reports;
- expose business-plan distributions by user segment, phase, endpoint/tool, batch size and unit economics.

## Files

- `src/app/cost_audit/`
- `src/app/cli/cost_audit.py`
- `src/app/cli/main.py`
- `src/app/cli/command_registry.py`
- `tests/test_cost_audit.py`

## Verification

- `python -m unittest tests.test_cost_audit -v` passed: 21 tests OK.
- `python -m unittest tests.test_cli -v` passed: 21 tests OK.
- `python -m compileall -q src\app\cost_audit src\app\cli\cost_audit.py` passed.
- `python dev.py validate` passed on the current repository state: tracking and branch governance passed, 3750 tests OK, skipped=9, UI bundle build succeeded, validation smoke check completed.

## Commits

Pending commit.

## Follow-up Notes

Real model runs intentionally require `FASTJOB_COST_AUDIT_ALLOW_EXTERNAL=1`. The default fake-tokenizer mode is the CI-safe business-plan estimator.
