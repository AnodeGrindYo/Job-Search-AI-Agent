# 23 - Target profile and multi-user contract

## TargetProfile contract

A commercial profile should be able to represent at least:

- target roles and acceptable aliases;
- excluded roles and forbidden keywords;
- required and nice-to-have skills;
- target locations, countries and relocation/commute rules;
- remote policy: no remote, hybrid, full remote, remote preferred, remote only;
- contract types, seniority, salary bounds and currency;
- target industries and excluded sectors;
- preferred languages;
- company size/stage preferences;
- automation consent level and send/dry-run limits;
- scoring weights and source-pack preferences.

The default profile may preserve existing local behavior during migration, but it must be explicitly named as compatibility/demo behavior. It must not be confused with product defaults.

## Multi-user ownership contract

Every beta-facing object must have a clear owner or workspace boundary:

- user account;
- workspace/profile;
- CV profile and imported CV artifacts;
- target profile snapshots;
- sources selected/promoted for a workspace;
- job openings discovered for a workspace;
- applications, CV documents, letters, PDFs and send attempts;
- workflow runs and workflow steps;
- telemetry events, logs and bug reports;
- settings, secrets and consent state.

A route that reads or writes user-owned data must either enforce current-user/workspace scoping or be explicitly marked local-dev/admin-only with tests.

## Compatibility migration

Existing singleton rows should be migrated to a local owner/workspace rather than destroyed. The migration must be reversible by backup and must not silently merge data between testers.