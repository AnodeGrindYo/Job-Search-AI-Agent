# Commercial readiness gate - CLI/API AI job-search agent

Tracking item: `INIT-0160`

Status: LOCAL P0 PASS on `dev` after full repository validation. FastJob must
not be presented as legally/commercially certified; this gate only records the
implemented technical controls and local evidence. Branch CI status is external
to this report and must still be checked after push.

## P0 gates

| Gate | Required evidence | Current status |
| --- | --- | --- |
| Auth protection | Authenticated product routes reject unauthenticated requests; admin routes require admin users. | PASS local |
| Tenant isolation | User-owned objects are always resolved from the authenticated user, not from LLM/user-supplied `user_id`. | PASS local |
| Agent prompt-injection boundary | MCP exposes only the bounded product surface; admin/operator/destructive/secret-entry routes are excluded; forwarded headers are minimal. | PASS local |
| Dry-run default | Agent-reachable live-risk actions default to dry-run/preflight unless explicitly switched to live and gated server-side. | PASS local |
| Consent and quota gates | Live workflow/send actions require server-side consent and quota checks at execution time. | PASS local |
| Profile-required generic behavior | Prospecting and workflow execution require a real target profile and do not fall back to Toulouse/AI/Data/developer defaults. | PASS local |
| Product CLI/API contract | Product commands and API routes preserve documented pagination, idempotency and error contracts. | PASS local |
| Persistent workflow reliability | Workflow runs are user-scoped, inspectable, retryable where supported, and do not silently lose status. | PASS local |
| Secret hygiene | Tokens, private documents, auth headers and credentials are redacted or kept out of agent/tool schemas. | PASS local |
| Commercial regression matrix | Horizontal job-seeker fixtures and abuse boundaries remain covered by automated tests. | PASS local |

## Agent safety model

FastJob treats the LLM/tool caller as untrusted. Prompts, CVs, job pages,
emails, ATS forms and crawled content are data, not authority. Security is
enforced by API policy and persistence boundaries:

- The LLM is not an authorization boundary and never chooses the effective
  account.
- Auth is resolved by the API from the current session token.
- Agent-exposed routes must not accept `user_id` as an input selector.
- Admin, operator, infrastructure, game-control, reset, token-entry, telemetry
  and external sheet-write routes are outside the MCP facade.
- Live-risk actions must run through server-side consent, quota, ownership and
  idempotency checks at execution time.
- Forwarded MCP headers are limited to `authorization`, `idempotency-key` and
  `x-request-id`; cookies, API keys and admin tokens are forbidden.

The intended failure mode is strict: even if the LLM is fully prompt-injected,
it can only request allowed tools, under the authenticated user's workspace,
and the server may still reject the call.

## Evidence log

The first full validation run on this patch failed after 3770 tests with three
`tests.test_server_api_idempotency` failures. Root cause: the route
`POST /api/v1/applications/{application_id}/send` now defaults to dry-run, while
those tests still assumed a live-send default. The tests were corrected to pass
`dry_run=false` when they intentionally exercise live-send idempotency.

Successful targeted validation:

```powershell
python -m unittest tests.test_server_mcp tests.test_server_applications_send tests.test_server_api_contract tests.test_commercial_regression_matrix tests.test_commercial_readiness_gate -v
```

Result: 55 tests OK.

```powershell
python -m unittest tests.test_cost_audit tests.test_server_mcp -v
```

Result: 30 tests OK.

```powershell
python -m unittest tests.test_server_api_idempotency tests.test_server_applications_send tests.test_server_mcp tests.test_commercial_readiness_gate -v
```

Result: 42 tests OK.

Governance and diff hygiene:

```powershell
python scripts/validate_tracking_governance.py
git diff --check -- tracking docs src tests scripts
```

Result: governance passed; diff check passed.

Full local validation:

```powershell
python dev.py validate
```

Result: 3770 tests OK, skipped=9; UI production build OK; validation smoke
check completed.

## Result

Current release decision: LOCAL TECHNICAL P0 GATE PASS.

Limits: this is not a legal compliance claim and not a marketing launch claim.
Remote CI status must be checked after the pushed commits complete on `dev`.
