# Commercial Regression Matrix

This matrix is the INIT-0159 quality gate for proving that FastJob works for
arbitrary job seekers, not only the historical Toulouse/AI/Data demo profile.
It maps product promises to executable `unittest` coverage. The matrix is not a
claim that every market is exhaustively covered; it is a regression contract for
the critical genericity and safety boundaries already implemented.

## Archetypes

| Archetype | Fixture/profile source | Expected outcome | Automated coverage |
|---|---|---|---|
| Legacy tech/Toulouse | `legacy_demo_profiles.json`, explicit id only | Accepted only when explicitly requested; never a default fallback | `tests.test_application_materials_dev_profiles`, `tests.test_application_materials_engine`, `tests.test_profile_required` |
| Non-tech local service | `restaurant_service_lyon` | Profile, matching, CV/letter generation stay service-oriented and do not inject Toulouse/AI/Data defaults | `tests.test_commercial_regression_matrix`, `tests.test_application_materials_engine` |
| Office/admin | `administrative_assistant_nantes` | Admin profile remains valid and generates evidence-backed material | `tests.test_commercial_regression_matrix`, `tests.test_profile_required` |
| Healthcare support | `healthcare_support_bordeaux` | Healthcare profile remains valid without tech assumptions | `tests.test_commercial_regression_matrix`, `tests.test_profile_required` |
| Construction/building | `construction_worker_rennes` | Building profile remains valid without office/tech assumptions | `tests.test_commercial_regression_matrix`, `tests.test_profile_required` |
| Teaching/support | `education_support_grenoble` | Education-support profile remains valid and generates evidence-backed material | `tests.test_commercial_regression_matrix`, `tests.test_application_materials_engine` |
| Student job | `student_job_paris` | Low-experience profile remains valid and does not fabricate senior claims | `tests.test_commercial_regression_matrix`, `tests.test_application_materials_engine` |
| Career change | `career_change_retail_to_admin` | Transferable evidence is used without unsupported claims | `tests.test_commercial_regression_matrix`, `tests.test_application_materials_engine` |
| International remote | `international_remote_support` | Remote profile remains valid without French/Toulouse defaults | `tests.test_commercial_regression_matrix`, `tests.test_profile_required` |

## Product Flows

| Flow | Expected outcome | Automated coverage |
|---|---|---|
| Account/session | Authenticated routes require valid sessions in beta mode | `tests.test_rest_route_protection_contract`, `tests.test_server_auth`, `tests.test_server_websocket_auth` |
| Onboarding/profile | Missing profile blocks personalized automation; real profiles pass regardless of profession | `tests.test_profile_required`, `tests.test_server_workflow` |
| CV import/profile | CV profile can be imported, stored and read per user | `tests.test_server_cv_profile`, `tests.test_server_profile` |
| Source discovery/scoring | Profile-driven discovery/scoring does not inject hidden Toulouse/AI/Data defaults | `tests.test_profile_query_builder`, `tests.test_workflow_autopilot`, `tests.test_scorer` |
| Application materials | CV/letter plans use evidence, block unsupported claims and work across horizontal fixtures | `tests.test_application_materials_engine`, `tests.test_applier_letter_engine`, `tests.test_cv_documents` |
| Application draft/send dry-run | Applications can be created and send preflight remains consent-gated | `tests.test_applications_send`, `tests.test_server_workflow` |
| Workflow status/queue | Persistent workflow runs are user-scoped and resumable | `tests.test_workflow_persistent_runner`, `tests.test_server_workflow_owner_scope` |
| MCP facade | Agent tool surface delegates to authenticated FastAPI operations and excludes admin/operator internals | `tests.test_server_mcp`, `tests.test_commercial_regression_matrix` |
| Export/proof pack | Private data is redacted and unsafe artifact paths are rejected | `tests.test_proof_pack`, `tests.test_artifact_hygiene`, `tests.test_commercial_regression_matrix` |

## Abuse And Safety Boundaries

| Boundary | Expected outcome | Automated coverage |
|---|---|---|
| No auth / invalid token | Protected API and WebSocket calls are rejected | `tests.test_rest_route_protection_contract`, `tests.test_server_websocket_auth` |
| Wrong tenant | User A cannot read or mutate User B resources | `tests.test_server_*_owner_scope`, `tests.test_workflow_persistent_runner` |
| Missing automation consent | Live automation is blocked and audit logged | `tests.test_server_workflow`, `tests.test_live_action_audit`, `tests.test_game_command_consent` |
| Missing send consent | Real email sends are blocked and audit logged | `tests.test_applications_send`, `tests.test_live_action_audit` |
| Over quota | Email send quota blocks live sends above the configured limit | `tests.test_applications_send`, `tests.test_continuous_worker_safety` |
| Duplicate/unsafe live action | Idempotency and live action safety gates prevent accidental duplicate side effects | `tests.test_server_api_contract`, `tests.test_server_workflow` |
| Missing SMTP/config | Send path fails as explicit preflight/error instead of pretending success | `tests.test_applications_send` |
| Secret leakage | Tokens, emails, phones and private CV/letter content are redacted or masked | `tests.test_security_secrets`, `tests.test_telemetry`, `tests.test_commercial_regression_matrix` |

## Validation Command

`python dev.py validate` must discover and run `tests/test_commercial_regression_matrix.py` together with the existing
critical suites above.
