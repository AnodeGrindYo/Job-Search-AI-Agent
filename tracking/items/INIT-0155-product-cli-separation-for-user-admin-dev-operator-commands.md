# INIT-0155 - Product CLI separation for user, admin and dev/operator commands

## Metadata

- Status: HIGH-PRIORITY
- Phase: commercial agent hardening / CLI productization
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0153, INIT-0154
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that the CLI is powerful but shaped like an internal operator/developer tool. Commands such as stubs, crawl execution internals, autopilot internals, proof trackers, screenshots and experimental workflows are exposed next to user-facing operations.

A commercial CLI must help a normal job seeker safely complete core tasks without knowing implementation details, while keeping admin/dev tools available but clearly separated and guarded.

## Scope

- Define product CLI namespaces: user, admin/operator and dev/debug.
- Add or consolidate user-facing commands: doctor, login/session, onboard, import-cv, profile, search preview, run dry-run, review applications, approve/send with explicit live flags, export.
- Move or alias low-level internals under `dev` or `admin` namespaces.
- Standardize exit codes, JSON output, human-readable errors and dry-run/live affordances.
- Ensure CLI uses the same auth, profile-required, ownership and live-action gates as the API.

## Out of scope

- No removal of existing internal capabilities if they are still needed for development.
- No hidden live-send shortcut.
- No desktop/game UI implementation in this item.

## Acceptance criteria

- [ ] A non-technical user can discover the safe path from `doctor` to onboarding, CV import, preview search, dry-run and review.
- [ ] Dev/operator commands are not mixed into the default user help surface.
- [ ] CLI live actions require explicit flags and the same consent/audit checks as the API.
- [ ] CLI JSON output is deterministic and parseable where intended.
- [ ] Errors explain missing auth/profile/consent/config in plain language.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0155-A - reshape CLI into safe user/admin/dev surfaces
BRANCH: dev
Productize the CLI without removing needed internals. Create a safe default user-facing path: doctor, login/session or local-user selection, onboard, import-cv, profile inspect/update, search preview, run --dry-run, applications review, applications approve/send with explicit live flags, and export. Move or alias internal/stub/debug/proof/operator commands under dev or admin namespaces so they no longer dominate normal help. Enforce the same auth, owner scoping, profile-required and live-action consent gates as the API. Standardize exit codes, JSON output and plain-language errors. Add unittest coverage for help surfaces, dry-run defaults, blocked live actions, JSON output and dev/admin gating. Run targeted tests and python dev.py validate.
```
