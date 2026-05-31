# 22 - Commercial beta genericization masterplan

## Purpose

FastJobCrawler is pivoting from a local single-user proof-of-work to a commercial beta product. The immediate risk is not UI polish; it is that business logic still reflects the original user's personal search constraints. A commercial product must adapt to any user, role, geography, language, seniority, industry and working-mode preference.

## Priority order

1. Lock and audit all hardcoded personalization debt.
2. Introduce a generic `TargetProfile` layer with explicit compatibility defaults.
3. Make scoring profile-driven.
4. Make company intelligence and evidence harvesting profile-driven.
5. Make source packs and discovery profile-driven.
6. Make reporting/export profile-neutral.
7. Add secure user accounts and per-user workspaces.
8. Add onboarding, consent and beta-tester profile setup.
9. Add observability, telemetry, bug reports and Codex-ready diagnostics.
10. Only then optimize demo.html UX/API coverage and begin cloud/commercial planning.

## Known hardcoded personalization debt

The current code snapshot contains user-specific assumptions in these high-risk areas:

- `src/app/scoring/scorer.py`: hardcoded Toulouse area rejection for onsite/hybrid jobs outside Toulouse; role title patterns centered on software/AI/Data/DevOps.
- `src/app/scoring/normalizer.py`: limited city normalization that is not a general geography/profile model.
- `src/app/enrichment/company_evidence_harvest.py`: `toulouse_signals_found`, `france_signals_found`, `ai_signals_found`, `data_signals_found`, `software_signals_found` and similar fields encode fixed target dimensions.
- `src/app/enrichment/company_intelligence.py`: relevance scores for Toulouse/France/AI/Data/software are product-level dimensions instead of profile-driven dimensions.
- `src/app/sources/seed.py`: curated source seeds and queries are strongly France/Toulouse/tech-oriented.
- `src/app/sources/profile_query_builder.py`: profile queries are closer to generic than older code, but still include France/tech/default developer assumptions.
- `src/app/reporting/master_tracker.py` and export/report routes: report columns expose legacy dimensions that may be confusing or wrong for other customers.
- `demo/index.html`: demo/business flow must reflect the authenticated beta user's profile/workspace and must not use fallback data that hides missing backend capability.
- `src/app/db/schema.sql`: `user_profile` and `cv_profile` are singleton tables; this blocks shared beta access without ownership migration.

## Non-negotiable product rule

No code path may reject, score, crawl, enrich, export or display opportunities according to a location, role, skill, country, language or work-mode that is not derived from the active user's profile, a selected source pack, or an explicitly named compatibility/demo profile.

## Beta readiness rule

Before adding more testers on the dedicated server or any cloud deployment, the product needs:

- secure accounts or invitation-based sessions;
- per-user data isolation;
- profile/onboarding completion checks;
- explicit consent for automation, telemetry and stored CV data;
- structured logs and correlation ids;
- bug reports with sanitized diagnostics;
- admin/operator surfaces that do not leak private content;
- honest demo states: real data, empty, degraded, missing, forbidden or error.