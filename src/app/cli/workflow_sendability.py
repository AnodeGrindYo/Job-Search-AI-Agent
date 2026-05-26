"""CLI handlers for industrial sendability preparation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.applier.browser_agent import (
    SeleniumBrowserSession,
    run_browser_application_proof,
    run_browser_application_proof_batch,
)
from app.applier.browser_model_agent import build_browser_agent_model_plan
from app.applier.sendability import (
    acquire_missing_target_company_evidence,
    acquire_official_domains_from_source_candidates,
    build_sendability_audit,
    convert_qualified_openings_to_applications,
    fetch_html,
    fetch_html_with_crawl4ai,
    fetch_html_with_urllib_then_crawl4ai,
    harvest_direct_company_links,
    prepare_browser_proof_targets,
    prepare_sendability_targets,
    recover_apply_urls_from_source_candidates,
)
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.clarification_tasks import (
    answer_clarification_task,
    list_clarification_tasks,
    upsert_clarification_tasks_from_plan,
)


def _write_or_print(payload: dict[str, object], output: str | None) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if output:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


def handle_workflow_sendability_audit(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        payload = {
            "status": "sendability_audit",
            "audit": build_sendability_audit(
                connection,
                browser_proof_batch_path=args.browser_proof_batch,
            ).to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_prepare_sendability_targets(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    fetchers = {
        "urllib": fetch_html,
        "crawl4ai": fetch_html_with_crawl4ai,
        "auto": fetch_html_with_urllib_then_crawl4ai,
    }
    try:
        result = prepare_sendability_targets(
            connection,
            limit=args.limit,
            dry_run=args.dry_run,
            html_fetcher=fetchers[args.fetcher],
        )
        payload = {
            "status": "sendability_target_preparation",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_prepare_browser_proof_targets(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        result = prepare_browser_proof_targets(
            connection,
            limit=args.limit,
            dry_run=args.dry_run,
        )
        payload = {
            "status": "browser_proof_target_preparation",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_convert_qualified_openings(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        result = convert_qualified_openings_to_applications(
            connection,
            limit=args.limit,
            dry_run=args.dry_run,
        )
        payload = {
            "status": "qualified_openings_application_conversion",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_harvest_direct_company_links(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    fetchers = {
        "urllib": fetch_html,
        "crawl4ai": fetch_html_with_crawl4ai,
        "auto": fetch_html_with_urllib_then_crawl4ai,
    }
    try:
        result = harvest_direct_company_links(
            connection,
            limit=args.limit,
            dry_run=args.dry_run,
            html_fetcher=fetchers[args.fetcher],
        )
        payload = {
            "status": "direct_company_link_harvest",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_recover_apply_urls(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        result = recover_apply_urls_from_source_candidates(
            connection,
            limit=args.limit,
            dry_run=args.dry_run,
        )
        payload = {
            "status": "apply_url_recovery",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_acquire_company_apply_evidence(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    fetchers = {
        "urllib": fetch_html,
        "crawl4ai": fetch_html_with_crawl4ai,
        "auto": fetch_html_with_urllib_then_crawl4ai,
    }
    try:
        result = acquire_missing_target_company_evidence(
            connection,
            limit=args.limit,
            dry_run=args.dry_run,
            html_fetcher=fetchers[args.fetcher],
        )
        payload = {
            "status": "company_apply_evidence_acquisition",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_acquire_official_domains(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        result = acquire_official_domains_from_source_candidates(
            connection,
            limit=args.limit,
            dry_run=args.dry_run,
        )
        payload = {
            "status": "official_domain_acquisition",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_browser_application_proof(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        try:
            browser = SeleniumBrowserSession(headless=not args.visible)
        except Exception as exc:
            payload = {
                "status": "browser_application_proof_unavailable",
                "error": exc.__class__.__name__,
                "message": str(exc),
            }
            _write_or_print(payload, args.output)
            return 1
        result = run_browser_application_proof(
            connection,
            args.application_id,
            output_dir=args.output_dir,
            browser=browser,
            cv_file_path=args.cv_file,
            cover_letter_file_path=args.cover_letter_file,
            allow_submit=args.allow_submit,
        )
        payload = {
            "status": "browser_application_proof",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_browser_application_proof_batch(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    def browser_factory(_application_id: int) -> SeleniumBrowserSession:
        return SeleniumBrowserSession(headless=not args.visible)

    try:
        result = run_browser_application_proof_batch(
            connection,
            output_dir=args.output_dir,
            browser_factory=browser_factory,
            limit=args.limit,
            cv_file_path=args.cv_file,
            letter_dir=args.letter_dir,
        )
        payload = {
            "status": "browser_application_proof_batch",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_browser_agent_model_plan(args: argparse.Namespace) -> int:
    generate_fn = None
    if args.confirm_llm_usage:
        from app.llm.ollama_client import generate

        def generate_fn(prompt: str) -> str:
            return generate(prompt, model=args.model, timeout=args.timeout)

    result = build_browser_agent_model_plan(
        args.proof_batch,
        model=args.model,
        prompt_limit=args.prompt_limit,
        generate_fn=generate_fn,
    )
    payload = {
        "status": "browser_agent_model_plan",
        "llm_executed": bool(args.confirm_llm_usage),
        "result": result.to_dict(),
    }
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_import_clarification_tasks(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        plan_payload = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        result = upsert_clarification_tasks_from_plan(connection, plan_payload)
        payload = {
            "status": "clarification_tasks_import",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_list_clarification_tasks(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        tasks = list_clarification_tasks(connection, status=args.status)
        payload = {
            "status": "clarification_tasks",
            "result": {
                "count": len(tasks),
                "tasks": [task.to_dict() for task in tasks],
            },
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0


def handle_workflow_answer_clarification_task(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        result = answer_clarification_task(
            connection,
            clarification_key=args.key,
            answer_value=args.value,
            answer_source=args.source,
            apply_to_profile=args.apply_to_profile,
        )
        payload = {
            "status": "clarification_task_answered",
            "result": result.to_dict(),
        }
    finally:
        connection.close()
    _write_or_print(payload, args.output)
    return 0
