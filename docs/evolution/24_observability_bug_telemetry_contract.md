# 24 - Observability, telemetry and bug diagnostic contract

## Why this matters

Beta testers will find failures that are impossible to debug from screenshots alone. The product must collect enough structured, sanitized context to reproduce and fix issues while protecting CVs, contact data, tokens and private application content.

## Required diagnostic primitives

- correlation id for each request/action/workflow run;
- structured logs with event type, level, timestamp, route/step, duration and sanitized error;
- per-user/workspace scoping without leaking raw content;
- redaction of names when configured, emails, phones, addresses, CV content, cover letters, tokens, cookies and session ids;
- visible UI correlation id on failed demo actions;
- bug report model with severity, title, user-visible error, action, route, reproduction steps and recent sanitized logs;
- downloadable local diagnostic bundle for Codex handoff;
- admin/operator bug list and run health dashboard.

## Telemetry rules

Telemetry must be local-first and opt-out/consent-aware. It may include product events such as onboarding progress, feature usage, workflow success/failure, timing, source yield, document-generation success and bug frequency. It must not include raw CVs, generated letters, tokens or private application text.

## Codex handoff format

A bug handoff should contain:

- failing user action;
- expected behavior;
- observed behavior;
- sanitized error and correlation id;
- relevant route/endpoint;
- relevant files likely involved;
- exact validation/test commands to run;
- recent sanitized logs;
- whether data is real, empty, missing, degraded, forbidden or error.