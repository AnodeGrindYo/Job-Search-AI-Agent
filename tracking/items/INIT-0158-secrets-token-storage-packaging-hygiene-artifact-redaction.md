# INIT-0158 - Secrets, token storage, packaging hygiene and artifact redaction

## Metadata

- Status: DONE
- Phase: commercial agent hardening / secrets and distribution hygiene
- Branch: dev
- Depends on: INIT-0151, INIT-0152
- Commits:
  - `feat(init-0158): harden secret storage and artifact hygiene` on `dev`
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit zip contained `.env` and `.git`, which must never be part of a commercial distribution or customer/demo bundle. The audit also found token-like behavior in GitHub skills routes/profile persistence that must be treated as per-user secrets, not normal profile data.

A job-search product handles CVs, identity data, generated letters, email credentials/tokens, GitHub tokens and logs. Packaging and diagnostics must redact secrets and private data by default.

## Scope

- Ensure generated/distributed bundles exclude `.env`, `.git`, local DBs, raw CVs, raw generated artifacts, logs with private data and secret-bearing files unless explicitly requested for a redacted diagnostic bundle.
- Replace direct token/profile storage with a per-user secret store abstraction.
- Encrypt or otherwise protect secrets at rest according to the current local-first constraints; document limitations honestly.
- Ensure secrets are never returned in API/CLI responses and are redacted in logs/bug reports.
- Add `.env.example` and configuration doctor checks.

## Out of scope

- No enterprise-grade KMS requirement for the local beta if not available.
- No fake encryption claim if only local obfuscation is implemented.
- No storing plaintext tokens in user profile rows.

## Acceptance criteria

- [x] Distribution/package scripts exclude `.env`, `.git`, DBs, raw CVs, raw artifacts and private logs by default.
- [x] GitHub/email/API tokens are stored per user in a secret abstraction, not normal profile data.
- [x] API/CLI never return secret values; they show only masked status metadata.
- [x] Logs, telemetry, bug reports and replay bundles redact secrets and private document content.
- [x] Tests cover packaging exclusions and secret redaction.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.

## Implementation notes

- Added `src/app/security/secrets.py` with a per-user secret abstraction backed by a local symmetric key stored under `var/secrets/local_secret_key` or overridden by `FASTJOBCRAWLER_SECRET_KEY`.
- Added `user_secrets` to the SQLite schema and bootstrap migration logic to move legacy plaintext `user_profile.github_token` values into the secret store, then clear the legacy profile column.
- Updated GitHub token API and CLI flows so they load/store tokens via the secret store and only expose masked metadata.
- Updated profile serialization so profile payloads no longer expose or infer plaintext token values from `user_profile`.
- Added `src/app/security/artifact_hygiene.py` and wired proof-pack exports to reject unsafe output directories, exclude sensitive distribution content, and redact secret/private values in exported rows.
- Added `.env.example` and a user-facing `fastjobcrawler config doctor` command to report local secret/distribution hygiene status.
- Added and updated `unittest` coverage for secret storage, masking, artifact exclusion, proof-pack redaction, CLI registry exposure, and GitHub token API behavior.

## Validation results

- Narrow impacted suite:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_security_secrets tests.test_artifact_hygiene tests.test_server_github_skills tests.test_cli_command_registry tests.test_proof_pack -v`
  - Result: `Ran 96 tests` => `OK`
- Tracking governance:
  - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`
  - Result: `Tracking and branch governance validation passed.`
- Repository diff check:
  - `git diff --check -- tracking docs src tests scripts .env.example`
  - Result: clean
- Full repository validation:
  - `.\.venv\Scripts\python.exe dev.py validate`
  - Result: `Ran 3250 tests in 1981.559s` => `OK (skipped=9)`, frontend production build succeeded, validation smoke check completed.

## Limitations

- Secret protection is intentionally local-first. The current implementation uses repository-local key material with authenticated local encryption semantics suitable for the beta, but it is not an enterprise KMS and is not presented as one.


## Prompt executable

```markdown
ITEM: INIT-0158-A - implement secrets and packaging hygiene baseline
BRANCH: dev
Harden secrets and distribution hygiene. Ensure zip/export/distribution helpers exclude .env, .git, local DBs, raw CVs, generated private artifacts and private logs by default. Add or update .env.example and doctor checks. Replace GitHub/email/API token storage in profile-like data with a per-user secret store abstraction; protect secrets at rest according to local-first constraints and document limitations honestly. Ensure API/CLI only show masked secret status, never raw values. Redact secrets and CV/private content in logs, telemetry, bug reports and replay bundles. Add unittest coverage for packaging exclusions, secret masking, secret redaction and per-user token isolation. Run targeted tests and python dev.py validate.
```
