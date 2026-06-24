"""Continuous worker for the proof-oriented pipeline.

Runs the existing pipeline steps in bounded cycles until explicitly stopped.
Uses file-based lock and stop mechanisms under the data directory (var/).

Lock file: ``<data_dir>/worker.lock``  — prevents concurrent workers.
Stop file: ``<data_dir>/worker.stop``  — checked between steps; triggers graceful exit.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

_WORKFLOW_NAME = "continuous-worker"

LOCK_FILENAME = "worker.lock"
STOP_FILENAME = "worker.stop"

_STEP_NAMES = [
    "seed_discovery",
    "source_expansion",
    "candidate_promotion",
    "crawl_openings",
    "qualification",
    "cv_generation",
    "company_evidence_harvest",
    "company_intelligence",
    "candidate_generation",
    "auto_apply",
    "followup_dispatch",
    "response_detection",
    "master_tracker_refresh",
    "sheets_sync",
]


@dataclass
class CycleBudget:
    """Per-cycle resource limits."""
    max_sources_to_expand: int | None = None
    max_candidate_promotions: int | None = None
    max_sources_to_crawl: int | None = None
    max_cv_generations: int | None = None
    max_companies_to_harvest: int | None = None
    max_companies_to_build_intelligence: int | None = None
    max_motivation_letters: int | None = None
    max_letters_per_cycle: int | None = None
    max_auto_applications: int | None = None
    max_followup_dispatches: int | None = None
    page_limit: int | None = None
    links_per_page_limit: int | None = None
    min_confidence: float = 0.0


@dataclass
class WorkerConfig:
    """Configuration for the continuous worker."""
    mode: str = "loop"  # "once" or "loop"
    max_cycles: int | None = None  # None = unlimited in loop mode
    sleep_seconds: int = 300
    continue_on_error: bool = False
    dry_run: bool = False
    user_id: int = 1
    workspace_id: str = "default"
    initial_run_id: int | None = None
    verbose: bool = False
    spreadsheet_id: str | None = None
    worksheet_name: str = "master_tracker"
    budget: CycleBudget = field(default_factory=CycleBudget)


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _pid() -> int:
    return os.getpid()


# ---------------------------------------------------------------------------
# Lock management
# ---------------------------------------------------------------------------

def _lock_path(data_dir: Path, *, user_id: int | None = None) -> Path:
    if user_id is None or user_id == 1:
        return data_dir / LOCK_FILENAME
    return data_dir / f"worker.user-{int(user_id)}.lock"


def _stop_path(data_dir: Path, *, user_id: int | None = None) -> Path:
    if user_id is None or user_id == 1:
        return data_dir / STOP_FILENAME
    return data_dir / f"worker.user-{int(user_id)}.stop"


def _user_scope_kwargs(user_id: int) -> dict[str, int]:
    return {} if user_id == 1 else {"user_id": user_id}


def acquire_lock(data_dir: Path, *, user_id: int | None = None, run_id: int | None = None) -> bool:
    """Try to acquire the worker lock.  Returns True on success."""
    lock = _lock_path(data_dir, user_id=user_id)
    if lock.exists():
        return False
    lock.parent.mkdir(parents=True, exist_ok=True)
    payload = {"pid": _pid(), "started_at": _now_iso()}
    if user_id is not None:
        payload["user_id"] = int(user_id)
    if run_id is not None:
        payload["run_id"] = int(run_id)
    lock.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
    return True


def release_lock(data_dir: Path, *, user_id: int | None = None) -> None:
    """Remove the lock file if it exists."""
    lock = _lock_path(data_dir, user_id=user_id)
    try:
        lock.unlink(missing_ok=True)
    except OSError:
        pass


def read_lock(data_dir: Path, *, user_id: int | None = None) -> dict | None:
    """Read current lock info or None if unlocked."""
    lock = _lock_path(data_dir, user_id=user_id)
    if not lock.exists():
        return None
    try:
        return json.loads(lock.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def is_stop_requested(data_dir: Path, *, user_id: int | None = None) -> bool:
    """Check if the stop file exists."""
    return _stop_path(data_dir, user_id=user_id).exists()


def request_stop(data_dir: Path, *, user_id: int | None = None) -> None:
    """Create the stop file."""
    stop = _stop_path(data_dir, user_id=user_id)
    stop.parent.mkdir(parents=True, exist_ok=True)
    payload = {"requested_at": _now_iso(), "pid": _pid()}
    if user_id is not None:
        payload["user_id"] = int(user_id)
    stop.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")


def clear_stop(data_dir: Path, *, user_id: int | None = None) -> None:
    """Remove the stop file if present."""
    try:
        _stop_path(data_dir, user_id=user_id).unlink(missing_ok=True)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Cycle step runners (delegate to existing pipeline pieces)
# ---------------------------------------------------------------------------


def _resolve_cycle_user_id() -> int:
    """Return the authenticated user_id bound to the running cycle.

    Reads ``_current_worker_config`` (set by ``run_single_cycle``/``run_worker``)
    so step functions can resolve the active user without changing their
    ``(connection, budget, dry_run)`` signature — same pattern already used by
    ``_run_step_auto_apply`` for consent checks. Defaults to 1 outside a bound
    worker context (e.g. ad hoc/operator-local invocations).
    """
    import app.workers.continuous as _mod

    worker_config = _mod._current_worker_config
    return worker_config.user_id if worker_config is not None else 1


def _resolve_active_target_profile(connection):
    """Load the active TargetProfile for the running cycle's authenticated user.

    Centralizes profile loading for step functions (INIT-0154-C) so scoring,
    qualification, and reporting reuse one lookup instead of scattering their
    own onboarding-state SQL. Reuses the non-HTTP loader from
    ``target_profile_guard`` (route code uses the HTTP-raising
    ``require_active_target_profile_for_user`` instead — workflow/start|step|
    resume already gate on profile completeness before the worker runs, so
    this read-only reuse never needs to raise).
    """
    from app.server.services.target_profile_guard import load_active_target_profile_for_user

    return load_active_target_profile_for_user(connection, user_id=_resolve_cycle_user_id())

def _make_urllib_fetch_fn(user_agent: str = "FastJobCrawler/0.1 Autopilot"):
    """Build a simple urllib-based fetch function."""
    import urllib.request

    def fetch_fn(url: str) -> str | None:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": user_agent})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception:
            return None

    return fetch_fn


def _run_step_seed_discovery(connection, budget: CycleBudget, dry_run: bool):
    """Step 0: discover new source candidates from curated seeds."""
    from app.sources.discovery import (
        DISCOVERY_SEEDS,
        ExtractedCandidate,
        run_discovery,
    )
    from app.db.persistence.source_candidates import upsert_source_candidate

    fetch_fn = _make_urllib_fetch_fn("FastJobCrawler/0.1 SeedDiscovery")

    def persist_fn(
        candidate: ExtractedCandidate,
        method: str,
        query: str,
    ) -> tuple[bool, bool]:
        record, created = upsert_source_candidate(
            connection,
            discovered_url=candidate.url,
            source_name=candidate.link_text[:200] if candidate.link_text else None,
            source_type_candidate=candidate.source_type,
            access_mode_candidate="html",
            discovery_method=method,
            discovery_query=query,
            discovered_from_url=candidate.discovered_from_url,
            domain=candidate.domain,
            title_hint=candidate.link_text[:500] if candidate.link_text else None,
            confidence_score=candidate.confidence_score,
            is_promotable=candidate.is_promotable,
        )
        return (created, record.is_promotable)

    if dry_run:
        return {"status": "skipped", "reason": "dry_run"}

    report = run_discovery(
        seeds=DISCOVERY_SEEDS,
        fetch_fn=fetch_fn,
        persist_fn=persist_fn,
    )
    connection.commit()

    from dataclasses import asdict
    return asdict(report)


def _run_step_source_expansion(connection, budget: CycleBudget, dry_run: bool):
    """Step 1: expand the source registry."""
    import argparse
    from app.cli.workflow_build_proof_tracker import _run_source_expansion

    args = argparse.Namespace(
        source_limit=budget.max_sources_to_expand,
        page_limit=budget.page_limit,
        links_per_page_limit=budget.links_per_page_limit,
        min_confidence=budget.min_confidence,
        include_external_domains=True,
        dry_run=dry_run,
    )
    return _run_source_expansion(connection, args)


def _run_step_candidate_promotion(connection, budget: CycleBudget, dry_run: bool):
    """Step 2: promote discovered candidates into the registry."""
    import argparse
    from app.cli.workflow_build_proof_tracker import _run_candidate_promotion

    args = argparse.Namespace(
        candidate_limit=budget.max_candidate_promotions,
        min_confidence=budget.min_confidence,
        dry_run=dry_run,
    )
    return _run_candidate_promotion(connection, args)


def _run_step_crawl_openings(connection, budget: CycleBudget, dry_run: bool):
    """Step 3: crawl registered sources with parsers to create job openings."""
    from app.crawlers.run_sources import run_crawl_sources
    from app.profile.target_profile import scoring_args_from_profile

    fetch_fn = _make_urllib_fetch_fn(
        "Mozilla/5.0 (compatible; FastJobCrawler/0.1; +https://github.com/user/fastjobcrawler)"
    )

    target_profile = _resolve_active_target_profile(connection)
    target_roles, target_locations = scoring_args_from_profile(target_profile)

    return run_crawl_sources(
        connection,
        fetch_fn=fetch_fn,
        max_sources=budget.max_sources_to_crawl,
        dry_run=dry_run,
        enable_llm_extraction=True,
        page_limit=budget.page_limit,
        links_per_page_limit=budget.links_per_page_limit,
        target_roles=target_roles,
        target_locations=target_locations,
    )


def _run_step_qualification(connection, budget: CycleBudget, dry_run: bool):
    """Step 4: qualify newly discovered openings against the stored profile."""
    from app.qualification.qualifier import qualify_openings

    return qualify_openings(
        connection,
        user_id=_resolve_cycle_user_id(),
        dry_run=dry_run,
        status_filter="discovered",
    )


def _run_step_cv_generation(connection, budget: CycleBudget, dry_run: bool):
    """Step 5: generate structured CV documents for qualified openings."""
    from app.cv_generation import run_cv_generation

    return run_cv_generation(
        connection,
        limit=budget.max_cv_generations,
        dry_run=dry_run,
        status_filter="qualified",
        user_id=_resolve_cycle_user_id(),
    )


def _run_step_company_evidence_harvest(connection, budget: CycleBudget, dry_run: bool):
    """Step 6: harvest evidence for companies."""
    from app.enrichment.company_evidence_harvest import run_evidence_harvest_pipeline

    fetcher = _make_urllib_fetch_fn("FastJobCrawler/0.1 EvidenceHarvest")

    return run_evidence_harvest_pipeline(
        connection,
        company_id=None,
        canonical_name=None,
        only_missing=True,
        limit=budget.max_companies_to_harvest,
        max_pages_per_company=10,
        include_opening_urls=True,
        include_source_urls=False,
        dry_run=dry_run,
        fetcher=fetcher,
    )


def _run_step_company_intelligence(connection, budget: CycleBudget, dry_run: bool):
    """Step 7: build company intelligence snapshots."""
    import argparse
    from app.cli.workflow_build_proof_tracker import _run_company_intelligence

    args = argparse.Namespace(
        company_limit=budget.max_companies_to_build_intelligence,
        only_missing_company_intelligence=True,
        dry_run=dry_run,
    )
    return _run_company_intelligence(connection, args)


def _run_step_candidate_generation(connection, budget: CycleBudget, dry_run: bool):
    """Step 8: generate and persist cover letters via DB-backed letter engine (EVO-0025/EVO-0083)."""
    import datetime as _dt

    from app.applier.letter_engine import (
        count_openings_eligible,
        generate_and_persist_letter,
        query_openings_pending_letters,
    )

    t0 = time.monotonic()

    # Total eligible (no cooldown, no budget) — used for metrics reporting
    user_id = _resolve_cycle_user_id()
    offers_eligible = count_openings_eligible(connection, user_id=user_id)

    # Candidates after 24h cooldown filter
    after_cooldown = query_openings_pending_letters(
        connection,
        cooldown_hours=24,
        user_id=user_id,
    )
    letters_skipped_cooldown = offers_eligible - len(after_cooldown)

    # Apply budget cap
    budget_limit = budget.max_letters_per_cycle
    if budget_limit is not None and budget_limit < len(after_cooldown):
        letters_skipped_budget = len(after_cooldown) - budget_limit
        to_process = after_cooldown[:budget_limit]
    else:
        letters_skipped_budget = 0
        to_process = after_cooldown

    if dry_run:
        return {
            "status": "dry_run",
            "offers_eligible": offers_eligible,
            "letters_generated": 0,
            "letters_failed": 0,
            "letters_skipped_cooldown": letters_skipped_cooldown,
            "letters_skipped_budget": letters_skipped_budget,
            "elapsed_seconds": round(time.monotonic() - t0, 3),
        }

    if not to_process:
        return {
            "status": "ok",
            "offers_eligible": offers_eligible,
            "letters_generated": 0,
            "letters_failed": 0,
            "letters_skipped_cooldown": letters_skipped_cooldown,
            "letters_skipped_budget": letters_skipped_budget,
            "elapsed_seconds": round(time.monotonic() - t0, 3),
        }

    reporter = _current_reporter
    if reporter and reporter._enabled:
        reporter.detail(f"Processing {len(to_process)} pending letter target(s)...")

    now_ts = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    letters_generated = 0
    letters_failed = 0

    for opening_id in to_process:
        try:
            generate_and_persist_letter(connection, opening_id=opening_id, user_id=user_id)
            letters_generated += 1
            if reporter and reporter._enabled:
                reporter.detail(f"[green]OK[/] opening #{opening_id}")
        except Exception as exc:  # noqa: BLE001
            letters_failed += 1
            if reporter and reporter._enabled:
                reporter.detail(f"[red]FAIL[/] opening #{opening_id}: {exc}")
            # Record attempt timestamp so cooldown prevents immediate retry
            connection.execute(
                "UPDATE job_openings SET letter_generation_attempted_at = ? WHERE id = ?;",
                (now_ts, opening_id),
            )
            connection.commit()

    return {
        "status": "ok",
        "offers_eligible": offers_eligible,
        "letters_generated": letters_generated,
        "letters_failed": letters_failed,
        "letters_skipped_cooldown": letters_skipped_cooldown,
        "letters_skipped_budget": letters_skipped_budget,
        "elapsed_seconds": round(time.monotonic() - t0, 3),
    }


def _run_step_motivation_letters(connection, budget: CycleBudget, dry_run: bool):
    """Legacy step — kept for reference; replaced by _run_step_candidate_generation."""
    from app.config.settings import load_config
    from app.llm.motivation_writer import run_motivation_pipeline

    config = load_config()
    user_data_dir = config.paths.root_dir / "user_data"
    output_dir = config.paths.data_dir / "letters"

    on_progress = None
    reporter = _current_reporter
    if reporter and reporter._enabled:
        def on_progress(current, total, name, status):
            if status == "start":
                reporter.detail(f"Processing {total} pending targets...")
            elif status == "ok":
                reporter.detail(f"[green]OK[/] {name}")
            elif status == "error":
                reporter.detail(f"[red]FAIL[/] {name}")

    return run_motivation_pipeline(
        connection,
        user_data_dir=user_data_dir,
        output_dir=output_dir,
        limit=budget.max_motivation_letters,
        dry_run=dry_run,
        on_progress=on_progress,
        user_id=_resolve_cycle_user_id(),
    )


def _build_smtp_transport_from_environment():
    """Return an SMTP transport only when explicitly configured."""
    host = os.environ.get("FASTJOBCRAWLER_SMTP_HOST")
    if not host:
        return None

    from app.applier.adapters.email import SmtpEmailTransport

    port = int(os.environ.get("FASTJOBCRAWLER_SMTP_PORT", "587"))
    return SmtpEmailTransport(
        host=host,
        port=port,
        username=os.environ.get("FASTJOBCRAWLER_SMTP_USERNAME"),
        password=os.environ.get("FASTJOBCRAWLER_SMTP_PASSWORD"),
        use_tls=os.environ.get("FASTJOBCRAWLER_SMTP_USE_TLS", "1") not in {"0", "false", "False"},
    )


def _run_step_auto_apply(connection, budget: CycleBudget, dry_run: bool):
    """Step 9: process the bounded auto-apply queue.

    Live (dry_run=False) requires automation_permission before any send.
    Email sends are additionally gated by send_permission — if missing,
    the SMTP transport is suppressed so email items are skipped without
    blocking non-email channels. Blocked attempts are recorded in
    live_action_audit_log. Dry-run is always allowed without consent.
    """
    from app.applier.queue import run_auto_apply_queue

    user_id = _resolve_cycle_user_id()

    if not dry_run:
        runtime_config = None
        try:
            from app.config.settings import load_config
            runtime_config = load_config()
        except Exception:  # noqa: BLE001
            pass

        email_transport = _build_smtp_transport_from_environment()

        if runtime_config is not None:
            from app.server.services.live_action_safety import (
                check_automation_consent_flag,
                check_send_consent_flag,
            )
            from app.db.persistence.live_action_audit import record_live_action_attempt

            if not check_automation_consent_flag(runtime_config, user_id=user_id):
                try:
                    record_live_action_attempt(
                        connection,
                        user_id=user_id,
                        action_type="continuous_worker_auto_apply",
                        dry_run=False,
                        allowed=False,
                        status="blocked",
                        target_type="worker",
                        target_id="auto_apply",
                        consent_key="automation_permission",
                        consent_value=False,
                        error_code="AUTOMATION_CONSENT_REQUIRED",
                        error_detail="AUTOMATION_CONSENT_REQUIRED",
                        metadata={"worker_step": "auto_apply"},
                    )
                    connection.commit()
                except Exception:  # noqa: BLE001
                    pass
                return {
                    "status": "blocked",
                    "reason": "AUTOMATION_CONSENT_REQUIRED",
                    "selected": 0,
                    "sent": 0,
                    "failed": 0,
                    "blocked": 1,
                }

            if email_transport is not None and not check_send_consent_flag(runtime_config, user_id=user_id):
                try:
                    record_live_action_attempt(
                        connection,
                        user_id=user_id,
                        action_type="continuous_worker_email_send",
                        dry_run=False,
                        allowed=False,
                        status="blocked",
                        target_type="worker",
                        target_id="auto_apply",
                        consent_key="send_permission",
                        consent_value=False,
                        error_code="SEND_CONSENT_REQUIRED",
                        error_detail="SEND_CONSENT_REQUIRED",
                        metadata={"worker_step": "auto_apply"},
                    )
                    connection.commit()
                except Exception:  # noqa: BLE001
                    pass
                email_transport = None

            if email_transport is not None:
                from app.server.services.live_action_safety import check_email_send_quota
                if not check_email_send_quota(connection, runtime_config, user_id=user_id):
                    try:
                        record_live_action_attempt(
                            connection,
                            user_id=user_id,
                            action_type="continuous_worker_email_send",
                            dry_run=False,
                            allowed=False,
                            status="blocked",
                            target_type="worker",
                            target_id="auto_apply",
                            consent_key="daily_email_send_quota",
                            consent_value=None,
                            error_code="EMAIL_QUOTA_EXCEEDED",
                            error_detail="EMAIL_QUOTA_EXCEEDED",
                            metadata={"worker_step": "auto_apply"},
                        )
                        connection.commit()
                    except Exception:  # noqa: BLE001
                        pass
                    email_transport = None

            try:
                record_live_action_attempt(
                    connection,
                    user_id=user_id,
                    action_type="continuous_worker_auto_apply",
                    dry_run=False,
                    allowed=True,
                    status="allowed",
                    target_type="worker",
                    target_id="auto_apply",
                    consent_key="automation_permission",
                    consent_value=True,
                    metadata={"worker_step": "auto_apply"},
                )
                connection.commit()
            except Exception:  # noqa: BLE001
                pass
    else:
        email_transport = None

    return run_auto_apply_queue(
        connection,
        limit=budget.max_auto_applications,
        dry_run=dry_run,
        email_transport=email_transport,
        webform_transport=None,
        api_transport=None,
    )


def _resolve_user_data_dir() -> Path:
    """Return the user_data directory for IMAP config lookup. Patchable in tests."""
    return Path(__file__).resolve().parents[3] / "user_data"


def _run_step_followup_dispatch(connection, budget: CycleBudget, dry_run: bool):
    """Step 11: generate and queue follow-up relances for due applications (EVO-0027-E)."""
    import datetime as _dt

    from app.followup.scheduler import (
        FOLLOWUP_INTERVALS_DAYS,
        MAX_FOLLOWUPS,
        list_applications_due_for_followup,
    )
    from app.followup.generator import generate_followup_message
    from app.db.persistence.followup_attempts import create_followup_attempt

    now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    candidates = list_applications_due_for_followup(connection, now=now)

    if budget.max_followup_dispatches is not None:
        candidates = candidates[: budget.max_followup_dispatches]

    if not candidates:
        return {"status": "ok", "dispatched": 0, "failed": 0, "dry_run": dry_run}

    if dry_run:
        return {
            "status": "ok",
            "dispatched": 0,
            "due": len(candidates),
            "dry_run": True,
        }

    dispatched = 0
    failed = 0

    for candidate in candidates:
        row = connection.execute(
            "SELECT name FROM companies WHERE id = ?;",
            (candidate.company_id,),
        ).fetchone()
        company_name = row[0] if row else "l'entreprise"

        app_row = connection.execute(
            "SELECT applied_at, cover_letter_body FROM applications WHERE id = ?;",
            (candidate.application_id,),
        ).fetchone()
        applied_at = app_row[0] if app_row else None
        original_snippet = (app_row[1] or "")[:500] if app_row else None

        try:
            msg = generate_followup_message(
                company_name=company_name,
                applied_at=applied_at,
                followup_count=candidate.followup_count,
                original_message_snippet=original_snippet,
            )
        except Exception:
            failed += 1
            continue

        followup_number = candidate.followup_count + 1
        create_followup_attempt(
            connection,
            application_id=candidate.application_id,
            followup_number=followup_number,
            channel="email",
            message_body=msg.body,
            status="pending",
        )

        now_ts = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        interval_idx = min(followup_number, len(FOLLOWUP_INTERVALS_DAYS)) - 1
        next_interval = (
            FOLLOWUP_INTERVALS_DAYS[interval_idx]
            if followup_number < MAX_FOLLOWUPS
            else None
        )
        next_followup_at: str | None = (
            (
                _dt.datetime.now(_dt.timezone.utc)
                + _dt.timedelta(days=next_interval)
            ).strftime("%Y-%m-%dT%H:%M:%S")
            if next_interval is not None
            else None
        )

        connection.execute(
            """
            UPDATE applications
            SET followup_count = ?,
                last_followup_at = ?,
                next_followup_at = ?
            WHERE id = ?;
            """,
            (followup_number, now_ts, next_followup_at, candidate.application_id),
        )
        connection.commit()
        dispatched += 1

    return {"status": "ok", "dispatched": dispatched, "failed": failed, "dry_run": False}


def _run_step_response_detection(connection, budget: CycleBudget, dry_run: bool):
    """Step 12: poll IMAP inbox for replies and mark applications responded (EVO-0027-D)."""
    from app.followup.response_detector import load_imap_config, detect_responses

    imap_config = load_imap_config(_resolve_user_data_dir())
    if imap_config is None:
        return {"status": "skipped", "reason": "imap not configured"}

    if dry_run:
        return {"status": "skipped", "reason": "dry_run"}

    matched = detect_responses(connection, imap_config)
    return {"status": "ok", "responded": len(matched), "application_ids": matched}


def _run_step_master_tracker_refresh(connection, budget: CycleBudget, dry_run: bool):
    """Step 10: rebuild the master tracker projection (local only, no Sheets)."""
    from app.reporting.master_tracker import (
        build_master_tracker_projection,
        count_row_types,
    )

    all_rows = build_master_tracker_projection(connection)
    row_type_counts = count_row_types(all_rows)
    return {
        "total_rows": len(all_rows),
        "row_type_counts": row_type_counts,
    }


def _sync_worksheet(spreadsheet, worksheet_name: str, fields: list[str], records: list[dict]):
    """Write header + data rows to a single worksheet."""
    try:
        worksheet = spreadsheet.worksheet(worksheet_name)
    except Exception:
        worksheet = spreadsheet.add_worksheet(
            title=worksheet_name,
            rows=max(len(records) + 1, 100),
            cols=len(fields),
        )

    header = list(fields)
    data_rows = [[_scalar(rec.get(f)) for f in fields] for rec in records]
    all_sheet_rows = [header] + data_rows
    worksheet.clear()
    if all_sheet_rows:
        worksheet.update(all_sheet_rows, value_input_option="RAW")
    return len(records)


def _run_step_sheets_sync(connection, config: WorkerConfig):
    """Step 6: sync all worksheets to Google Sheets (optional, tolerant)."""
    if not config.spreadsheet_id:
        return {"status": "skipped", "reason": "no spreadsheet_id configured"}

    try:
        from app.cli._google_sheets_auth import build_sheets_client
        client = build_sheets_client()
    except Exception as exc:
        return {"status": "skipped", "reason": f"sheets auth failed: {exc}"}

    if config.dry_run:
        return {"status": "skipped", "reason": "dry_run"}

    try:
        spreadsheet = client.open_by_key(config.spreadsheet_id)
    except Exception as exc:
        return {"status": "error", "reason": f"cannot open spreadsheet: {exc}"}

    results = {}

    # 1) Master tracker
    try:
        from app.reporting.master_tracker import (
            MASTER_TRACKER_COLUMNS,
            build_master_tracker_projection,
        )
        mt_rows = build_master_tracker_projection(connection)
        mt_records = [r.to_dict() for r in mt_rows]
        n = _sync_worksheet(spreadsheet, config.worksheet_name, list(MASTER_TRACKER_COLUMNS), mt_records)
        results["master_tracker"] = {"status": "ok", "synced_count": n}
    except Exception as exc:
        results["master_tracker"] = {"status": "error", "reason": str(exc)}

    # 2) Openings
    try:
        from app.cli._openings_export_common import (
            EXPORT_FIELDS as OPENINGS_FIELDS,
            query_openings,
            rows_to_records as openings_to_records,
        )
        from types import SimpleNamespace
        stub_args = SimpleNamespace(
            company=None, source_name=None, remote_type=None, min_score=None, limit=None,
        )
        op_rows = query_openings(connection, stub_args)
        op_records = openings_to_records(op_rows)
        n = _sync_worksheet(spreadsheet, "openings", list(OPENINGS_FIELDS), op_records)
        results["openings"] = {"status": "ok", "synced_count": n}
    except Exception as exc:
        results["openings"] = {"status": "error", "reason": str(exc)}

    # 3) Applications
    try:
        from app.cli.applications._export_common import (
            EXPORT_FIELDS as APPLICATIONS_FIELDS,
            query_applications,
            rows_to_records as applications_to_records,
        )
        from types import SimpleNamespace
        stub_args = SimpleNamespace(
            status=None, company_id=None, opening_id=None, limit=None,
        )
        app_rows = query_applications(connection, stub_args)
        app_records = applications_to_records(app_rows)
        n = _sync_worksheet(spreadsheet, "applications", list(APPLICATIONS_FIELDS), app_records)
        results["applications"] = {"status": "ok", "synced_count": n}
    except Exception as exc:
        results["applications"] = {"status": "error", "reason": str(exc)}

    # 4) Companies
    try:
        from app.cli.companies._export_common import (
            EXPORT_FIELDS as COMPANIES_FIELDS,
            query_companies,
            rows_to_records as companies_to_records,
        )
        from types import SimpleNamespace
        stub_args = SimpleNamespace(
            company_type=None, has_toulouse_presence=None, limit=None,
        )
        co_rows = query_companies(connection, stub_args)
        co_records = companies_to_records(co_rows)
        n = _sync_worksheet(spreadsheet, "companies", list(COMPANIES_FIELDS), co_records)
        results["companies"] = {"status": "ok", "synced_count": n}
    except Exception as exc:
        results["companies"] = {"status": "error", "reason": str(exc)}

    return {
        "status": "ok",
        "spreadsheet_id": config.spreadsheet_id,
        "worksheets": results,
    }


def _scalar(value):
    """Coerce a value to a plain JSON-safe scalar for Sheets."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return value
    return value


# ---------------------------------------------------------------------------
# Single cycle execution
# ---------------------------------------------------------------------------

_CYCLE_STEP_NAMES = [
    "seed_discovery",
    "source_expansion",
    "candidate_promotion",
    "crawl_openings",
    "qualification",
    "cv_generation",
    "company_evidence_harvest",
    "company_intelligence",
    "candidate_generation",
    "auto_apply",
    "followup_dispatch",
    "response_detection",
    "master_tracker_refresh",
]

def _get_step_fn(step_name: str):
    """Look up a cycle step function by name (late binding for testability)."""
    import app.workers.continuous as _mod
    return getattr(_mod, f"_run_step_{step_name}")


# Module-level reporter set during cycle execution so step functions
# (e.g. motivation_letters) can emit per-item progress.
_current_reporter = None

# Module-level WorkerConfig set during cycle execution so _run_step_auto_apply
# can read user_id for consent checks without changing the step function signature.
_current_worker_config: WorkerConfig | None = None


def _verbose_log(config: WorkerConfig, msg: str) -> None:
    """Print a timestamped progress line to stderr when verbose is enabled."""
    if config.verbose:
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] {msg}", file=sys.stderr, flush=True)


def run_single_cycle(
    connection,
    config: WorkerConfig,
    cycle_index: int,
    data_dir: Path,
    *,
    reporter=None,
) -> dict:
    """Execute one bounded pipeline cycle.

    Records all steps in the workflow run ledger.

    Returns a cycle summary dict with run_id, status, step results.
    """
    from app.db.persistence.workflow_runs import (
        claim_workflow_run,
        create_workflow_run,
        create_workflow_run_step,
        finish_workflow_run,
        finish_workflow_run_step,
    )
    from app.usage.context import (
        llm_usage_attribution,
        reset_current_user_id,
        set_current_user_id,
    )
    from app.workers.live_console import LiveReporter

    if reporter is None:
        reporter = LiveReporter(enabled=config.verbose)

    import app.workers.continuous as _self_mod
    _self_mod._current_reporter = reporter
    _self_mod._current_worker_config = config

    t_start = time.monotonic()
    started_at = _now_iso()

    if config.initial_run_id is not None and cycle_index == 0:
        run_record = claim_workflow_run(
            connection,
            config.initial_run_id,
            user_id=config.user_id,
            claimed_at=started_at,
        )
    else:
        run_record = create_workflow_run(
            connection,
            user_id=config.user_id,
            workspace_id=config.workspace_id,
            workflow_name=_WORKFLOW_NAME,
            triggered_by="continuous-worker",
            dry_run=config.dry_run,
            status="running",
            mode=config.mode,
            started_at=started_at,
        )
    connection.commit()
    set_current_user_id(config.user_id)

    step_results: dict[str, object] = {}
    step_failed: str | None = None
    step_error_msg: str | None = None
    stopped_early = False

    total_steps = len(_CYCLE_STEP_NAMES) + 1  # +1 for sheets_sync
    reporter.cycle_header(cycle_index, total_steps)

    # Steps 1-N: take (connection, budget, dry_run)
    for step_idx, step_name in enumerate(_CYCLE_STEP_NAMES, 1):
        # Check for stop request between steps
        if is_stop_requested(data_dir, **_user_scope_kwargs(config.user_id)):
            reporter.stop_requested(step_name)
            stopped_early = True
            break

        step_fn = _get_step_fn(step_name)

        step_started = _now_iso()
        step_t0 = time.monotonic()

        step_record = create_workflow_run_step(
            connection,
            workflow_run_id=run_record.id,
            step_name=step_name,
            started_at=step_started,
        )
        connection.commit()

        try:
            spinner_ctx = reporter.step_starting(step_idx, total_steps, step_name)
            with spinner_ctx, llm_usage_attribution(
                workflow_run_id=run_record.id,
                workflow_step_id=step_record.id,
                workflow_step_name=step_name,
                feature_name="workflow",
                operation=step_name,
            ):
                result = step_fn(connection, config.budget, config.dry_run)
            step_results[step_name] = result
            step_elapsed = time.monotonic() - step_t0
            reporter.step_ok(step_idx, total_steps, step_name, step_elapsed, result)
            finish_workflow_run_step(
                connection,
                step_record.id,
                status="ok",
                finished_at=_now_iso(),
                duration_seconds=round(step_elapsed, 3),
                summary_json=json.dumps(result, sort_keys=True) if result is not None else None,
            )
            connection.commit()
        except Exception as exc:
            step_failed = step_name
            step_error_msg = str(exc)
            step_elapsed = time.monotonic() - step_t0
            reporter.step_error(step_idx, total_steps, step_name, step_elapsed, step_error_msg)
            step_results[step_name] = {"error": step_error_msg}
            finish_workflow_run_step(
                connection,
                step_record.id,
                status="error",
                finished_at=_now_iso(),
                duration_seconds=round(step_elapsed, 3),
                error_message=step_error_msg,
            )
            connection.commit()
            break

    # Final step: sheets_sync (different signature, tolerant)
    if not step_failed and not stopped_early:
        if is_stop_requested(data_dir, **_user_scope_kwargs(config.user_id)):
            reporter.stop_requested("sheets_sync")
            stopped_early = True
        else:
            step_started = _now_iso()
            step_t0 = time.monotonic()

            step_record = create_workflow_run_step(
                connection,
                workflow_run_id=run_record.id,
                step_name="sheets_sync",
                started_at=step_started,
            )
            connection.commit()

            try:
                spinner_ctx = reporter.step_starting(total_steps, total_steps, "sheets_sync")
                with spinner_ctx, llm_usage_attribution(
                    workflow_run_id=run_record.id,
                    workflow_step_id=step_record.id,
                    workflow_step_name="sheets_sync",
                    feature_name="workflow",
                    operation="sheets_sync",
                ):
                    result = _run_step_sheets_sync(connection, config)
                step_results["sheets_sync"] = result
                step_elapsed = time.monotonic() - step_t0
                reporter.step_ok(total_steps, total_steps, "sheets_sync", step_elapsed, result)
                # Sheets sync returning status=error/skipped is not a step failure
                finish_workflow_run_step(
                    connection,
                    step_record.id,
                    status="ok",
                    finished_at=_now_iso(),
                    duration_seconds=round(step_elapsed, 3),
                    summary_json=json.dumps(result, sort_keys=True) if result is not None else None,
                )
                connection.commit()
            except Exception as exc:
                step_error_msg_sheets = str(exc)
                step_results["sheets_sync"] = {"status": "error", "reason": step_error_msg_sheets}
                step_elapsed = time.monotonic() - step_t0
                reporter.step_error(total_steps, total_steps, "sheets_sync", step_elapsed, step_error_msg_sheets)
                finish_workflow_run_step(
                    connection,
                    step_record.id,
                    status="error",
                    finished_at=_now_iso(),
                    duration_seconds=round(step_elapsed, 3),
                    error_message=step_error_msg_sheets,
                )
                connection.commit()
                # Sheets sync failure is NOT a cycle failure
                # unless the error propagates (it shouldn't here)

    # Fill None for unreached steps
    for sn in _STEP_NAMES:
        if sn not in step_results:
            step_results[sn] = None

    t_total = time.monotonic() - t_start
    if stopped_early:
        run_status = "stopped"
    elif step_failed:
        run_status = "error"
    else:
        run_status = "ok"

    reporter.cycle_footer(cycle_index, run_status, t_total)

    run_summary = {
        "cycle": cycle_index,
        "status": run_status,
        "step_failed": step_failed,
        "stopped_early": stopped_early,
        "steps": step_results,
    }

    finish_workflow_run(
        connection,
        run_record.id,
        status=run_status,
        finished_at=_now_iso(),
        duration_seconds=round(t_total, 3),
        summary_json=json.dumps(run_summary, sort_keys=True),
        error_message=step_error_msg,
    )
    connection.commit()

    reset_current_user_id()
    return {
        "run_id": run_record.id,
        "cycle": cycle_index,
        "status": run_status,
        "step_failed": step_failed,
        "stopped_early": stopped_early,
        "error_message": step_error_msg,
        "duration_seconds": round(t_total, 3),
        "steps": step_results,
    }


# ---------------------------------------------------------------------------
# Main worker loop
# ---------------------------------------------------------------------------

# Allow tests to replace sleep and print
_sleep = time.sleep
_print = print


def run_worker(
    data_dir: Path,
    sqlite_path: Path,
    config: WorkerConfig,
) -> dict:
    """Run the continuous worker.

    In 'once' mode, runs a single cycle.
    In 'loop' mode, runs until max_cycles reached, stop requested, or error
    (unless continue_on_error is set).

    Returns a summary dict.
    """
    from app.db import connect_database

    lock_scope = _user_scope_kwargs(config.user_id)
    if not acquire_lock(data_dir, **lock_scope, run_id=config.initial_run_id):
        lock_info = read_lock(data_dir, **lock_scope)
        return {
            "status": "rejected",
            "reason": "another worker is already running",
            "lock_info": lock_info,
        }

    # Clear any stale stop file from previous run
    clear_stop(data_dir, **lock_scope)

    cycles_completed = 0
    cycles_failed = 0
    run_ids: list[int] = []
    final_status = "ok"
    stopped = False

    try:
        max_cycles = 1 if config.mode == "once" else config.max_cycles

        cycle_index = 0
        while True:
            if max_cycles is not None and cycle_index >= max_cycles:
                break

            if is_stop_requested(data_dir, **lock_scope):
                stopped = True
                _print(f"[worker] stop requested before cycle {cycle_index}, exiting")
                break

            _print(f"[worker] starting cycle {cycle_index}")

            connection = connect_database(sqlite_path)
            try:
                result = run_single_cycle(connection, config, cycle_index, data_dir)
            finally:
                connection.close()

            run_ids.append(result["run_id"])

            if result["stopped_early"]:
                stopped = True
                cycles_completed += 1
                _print(f"[worker] cycle {cycle_index} stopped early")
                break

            if result["status"] == "ok":
                cycles_completed += 1
                _print(f"[worker] cycle {cycle_index} completed ok ({result['duration_seconds']}s)")
            else:
                cycles_failed += 1
                _print(f"[worker] cycle {cycle_index} failed: {result.get('step_failed')}")
                if not config.continue_on_error:
                    final_status = "error"
                    break

            cycle_index += 1

            # Sleep between cycles in loop mode
            if config.mode == "loop" and (max_cycles is None or cycle_index < max_cycles):
                if is_stop_requested(data_dir, **lock_scope):
                    stopped = True
                    _print(f"[worker] stop requested during sleep interval, exiting")
                    break
                if config.sleep_seconds > 0:
                    _print(f"[worker] sleeping {config.sleep_seconds}s before next cycle")
                    _sleep(config.sleep_seconds)

        if stopped:
            final_status = "stopped"
        elif cycles_failed > 0 and final_status != "error":
            final_status = "partial"

    finally:
        release_lock(data_dir, **lock_scope)
        clear_stop(data_dir, **lock_scope)

    return {
        "status": final_status,
        "mode": config.mode,
        "cycles_completed": cycles_completed,
        "cycles_failed": cycles_failed,
        "max_cycles": max_cycles,
        "stopped": stopped,
        "run_ids": run_ids,
        "dry_run": config.dry_run,
    }
