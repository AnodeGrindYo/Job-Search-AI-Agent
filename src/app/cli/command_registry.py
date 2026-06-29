from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, dataclass
from typing import Literal


CliCommandRole = Literal["user", "admin", "operator", "dev", "legacy"]
CliRiskLevel = Literal[
    "read_only",
    "local_write",
    "external_read",
    "external_write",
    "live_action",
    "migration_destructive",
    "secret_sensitive",
]

VALID_ROLES: tuple[CliCommandRole, ...] = (
    "user",
    "admin",
    "operator",
    "dev",
    "legacy",
)
VALID_RISK_LEVELS: tuple[CliRiskLevel, ...] = (
    "read_only",
    "local_write",
    "external_read",
    "external_write",
    "live_action",
    "migration_destructive",
    "secret_sensitive",
)

ROLE_HEADINGS: dict[CliCommandRole, str] = {
    "user": "USER / PRODUCT",
    "admin": "ADMIN",
    "operator": "OPERATOR",
    "dev": "DEV / TEST",
    "legacy": "LEGACY",
}

DEV_CLI_ENV_VAR = "FASTJOBCRAWLER_ENABLE_DEV_CLI"
HIGH_RISK_LEVELS: tuple[CliRiskLevel, ...] = (
    "external_write",
    "live_action",
    "migration_destructive",
    "secret_sensitive",
)
CONFIRMATION_FLAGS: dict[CliRiskLevel | Literal["legacy"], str] = {
    "external_write": "--confirm-external-write",
    "live_action": "--confirm-live-action",
    "migration_destructive": "--confirm-destructive",
    "secret_sensitive": "--confirm-secret-sensitive",
    "legacy": "--confirm-legacy",
}
CONFIRMATION_DESTS: dict[CliRiskLevel | Literal["legacy"], str] = {
    key: value.removeprefix("--").replace("-", "_")
    for key, value in CONFIRMATION_FLAGS.items()
}


@dataclass(frozen=True)
class CliCommandSpec:
    name: str
    module: str
    role: CliCommandRole
    risk_level: CliRiskLevel
    product_visible: bool
    requires_confirmation: bool = False
    requires_dev_mode: bool = False
    description: str = ""
    replacement: str | None = None


def _spec(
    name: str,
    module: str,
    role: CliCommandRole,
    risk_level: CliRiskLevel,
    product_visible: bool,
    description: str,
    *,
    requires_confirmation: bool = False,
    requires_dev_mode: bool = False,
    replacement: str | None = None,
) -> CliCommandSpec:
    return CliCommandSpec(
        name=name,
        module=module,
        role=role,
        risk_level=risk_level,
        product_visible=product_visible,
        requires_confirmation=requires_confirmation,
        requires_dev_mode=requires_dev_mode,
        description=description,
        replacement=replacement,
    )


COMMAND_SPECS: tuple[CliCommandSpec, ...] = (
    _spec("commands", "app.cli.main", "user", "read_only", True, "List classified CLI commands."),
    _spec("applications", "app.cli.applications", "user", "read_only", True, "Application tracking command group."),
    _spec("applications create-from-company", "app.cli.applications.create_from_company", "user", "local_write", True, "Create a spontaneous application from a company."),
    _spec("applications create-from-opening", "app.cli.applications.create_from_opening", "user", "local_write", True, "Create an application from an opening."),
    _spec("applications export", "app.cli.applications.export", "user", "local_write", True, "Export applications to a local file."),
    _spec("applications export-sheets", "app.cli.applications.export_sheets", "operator", "external_write", False, "Export applications to Google Sheets.", requires_confirmation=True),
    _spec("applications inspect", "app.cli.applications.inspect", "user", "read_only", True, "Inspect one application."),
    _spec("applications list", "app.cli.applications.list", "user", "read_only", True, "List applications."),
    _spec("applications mark-status-and-sync", "app.cli.applications.mark_status_and_sync", "operator", "external_write", False, "Update application state and sync to Google Sheets.", requires_confirmation=True),
    _spec("applications shortlist-export", "app.cli.applications.shortlist_export", "user", "local_write", True, "Export an actionable application shortlist."),
    _spec("applications sync-sheet", "app.cli.applications.sync_sheet", "operator", "external_write", False, "Synchronize applications to Google Sheets.", requires_confirmation=True),
    _spec("applications update", "app.cli.applications.update", "user", "local_write", True, "Update an application."),
    _spec("applications upsert", "app.cli.applications.upsert", "user", "local_write", True, "Create or update an application."),
    _spec("companies", "app.cli.companies", "admin", "read_only", False, "Company catalog command group."),
    _spec("companies build-intelligence", "app.cli.companies.build_intelligence", "admin", "local_write", False, "Build persisted company intelligence."),
    _spec("companies harvest-intelligence", "app.cli.companies.harvest_intelligence", "operator", "external_read", False, "Fetch company evidence from known URLs."),
    _spec("companies import-csv", "app.cli.companies.import_csv", "admin", "local_write", False, "Bulk import companies and sources from CSV."),
    _spec("companies inspect", "app.cli.companies.inspect", "admin", "read_only", False, "Inspect one company."),
    _spec("companies list", "app.cli.companies.list", "admin", "read_only", False, "List companies."),
    _spec("companies shortlist-export", "app.cli.companies.shortlist_export", "admin", "local_write", False, "Export company shortlist."),
    _spec("companies sync-from-openings", "app.cli.companies.sync_from_openings", "admin", "local_write", False, "Backfill companies from openings."),
    _spec("companies sync-sheet", "app.cli.companies.sync_sheet", "operator", "external_write", False, "Sync companies to Google Sheets.", requires_confirmation=True),
    _spec("companies update", "app.cli.companies.update", "admin", "local_write", False, "Update company catalog data."),
    _spec("companies upsert", "app.cli.companies.upsert", "admin", "local_write", False, "Create or update company catalog data."),
    _spec("config", "app.cli.main", "user", "read_only", True, "Configuration command group."),
    _spec("config doctor", "app.cli.main", "user", "read_only", True, "Check local secret and distribution hygiene."),
    _spec("config show", "app.cli.main", "user", "read_only", True, "Show resolved local configuration."),
    _spec("cost-audit", "app.cli.cost_audit", "dev", "local_write", False, "Token audit command group.", requires_dev_mode=True),
    _spec("cost-audit run", "app.cli.cost_audit", "dev", "local_write", False, "Run token audit scenarios through real prompt paths.", requires_dev_mode=True),
    _spec("crawl", "app.cli", "operator", "live_action", False, "Crawl command group.", requires_confirmation=True),
    _spec("crawl dispatch-stub", "app.cli.main", "dev", "read_only", False, "Materialize dispatch decisions for crawl-task tests.", requires_dev_mode=True, replacement="sources prepare-run"),
    _spec("crawl execute-crawl4ai", "app.cli.execute_crawl4ai", "operator", "live_action", False, "Execute a real Crawl4AI crawl.", requires_confirmation=True),
    _spec("crawl run", "app.cli.crawl_run", "operator", "live_action", False, "Execute a multi-source crawl.", requires_confirmation=True),
    _spec("crawl run-stub", "app.cli.main", "dev", "read_only", False, "Materialize local crawl-run fixture output.", requires_dev_mode=True, replacement="sources prepare-run"),
    _spec("crawl task-requests", "app.cli.main", "dev", "read_only", False, "Materialize crawl task request fixtures.", requires_dev_mode=True, replacement="sources prepare-run"),
    _spec("db", "app.cli.main", "admin", "local_write", False, "Database maintenance command group."),
    _spec("db init", "app.cli.main", "user", "local_write", True, "Initialize the local SQLite database."),
    _spec("github-skills", "app.cli.github_skills", "user", "external_read", True, "GitHub portfolio skill commands."),
    _spec("github-skills extract", "app.cli.github_skills", "user", "external_read", True, "Extract skills from GitHub portfolio data."),
    _spec("github-skills show", "app.cli.github_skills", "user", "read_only", True, "Show stored GitHub skills."),
    _spec("github-skills sync-profile", "app.cli.github_skills", "user", "local_write", True, "Save GitHub username to the local profile."),
    _spec("openings", "app.cli.openings", "user", "read_only", True, "Job opening command group."),
    _spec("openings export", "app.cli.openings_export", "user", "local_write", True, "Export openings to a local file."),
    _spec("openings export-sheets", "app.cli.openings_export_sheets", "operator", "external_write", False, "Export openings to Google Sheets.", requires_confirmation=True),
    _spec("openings inspect", "app.cli.openings", "user", "read_only", True, "Inspect one opening."),
    _spec("openings list", "app.cli.openings", "user", "read_only", True, "List openings."),
    _spec("openings sync-sheet", "app.cli.openings_sync_sheet", "operator", "external_write", False, "Synchronize openings to Google Sheets.", requires_confirmation=True),
    _spec("profile", "app.cli", "user", "local_write", True, "Local profile command group."),
    _spec("profile enrich-skills", "app.cli.profile_enrich", "user", "local_write", True, "Enrich local skills with an interactive local-model flow."),
    _spec("profile import-cv", "app.cli.profile_import", "user", "local_write", True, "Import a local CV into the profile."),
    _spec("profile research-diplomas", "app.cli.profile_research_diplomas", "operator", "external_read", False, "Research diploma evidence on the web."),
    _spec("reporting", "app.cli", "operator", "local_write", False, "Reporting command group."),
    _spec("reporting build-proof-pack", "app.cli.proof_pack_export", "operator", "local_write", False, "Export a local proof pack."),
    _spec("reporting init-sheet", "app.cli.init_sheet", "legacy", "external_write", False, "Legacy Google Sheets bootstrap command.", requires_confirmation=True, replacement="applications sync-sheet"),
    _spec("reporting master-tracker-export", "app.cli.master_tracker_export", "legacy", "local_write", False, "Legacy master tracker export.", replacement="reporting build-proof-pack"),
    _spec("reporting master-tracker-sync-sheet", "app.cli.master_tracker_sync_sheet", "legacy", "external_write", False, "Legacy master tracker Google Sheets sync.", requires_confirmation=True, replacement="reporting build-proof-pack"),
    _spec("serve", "app.cli.serve", "operator", "live_action", False, "Run the local API/UI host.", requires_confirmation=True),
    _spec("sources", "app.cli", "admin", "read_only", False, "Source catalog command group."),
    _spec("sources catalog-summary", "app.cli.main", "admin", "read_only", False, "Show source catalog summary."),
    _spec("sources coverage-report", "app.cli.main", "admin", "read_only", False, "Show source crawl coverage."),
    _spec("sources discover-active", "app.cli.main", "operator", "external_write", False, "Run web/LLM active source discovery.", requires_confirmation=True),
    _spec("sources discover-candidates", "app.cli.main", "dev", "local_write", False, "Seed discovery candidates from development fixtures.", requires_dev_mode=True),
    _spec("sources expand-registry", "app.cli.sources_expand_registry", "operator", "external_write", False, "Harvest and persist source candidates.", requires_confirmation=True),
    _spec("sources harvest-discovery", "app.cli.main", "operator", "external_write", False, "Harvest source candidates from URLs.", requires_confirmation=True),
    _spec("sources inspect", "app.cli.main", "admin", "read_only", False, "Inspect registered source metadata."),
    _spec("sources inspect-candidate", "app.cli.main", "admin", "read_only", False, "Inspect one source candidate."),
    _spec("sources list", "app.cli.main", "admin", "read_only", False, "List registered sources."),
    _spec("sources list-candidates", "app.cli.main", "admin", "read_only", False, "List source candidates."),
    _spec("sources planning-override", "app.cli.main", "admin", "local_write", False, "Source planning override command group."),
    _spec("sources planning-override clear", "app.cli.main", "admin", "local_write", False, "Clear a source planning override."),
    _spec("sources planning-override set", "app.cli.main", "admin", "local_write", False, "Set a source planning override."),
    _spec("sources prepare-run", "app.cli.main", "operator", "read_only", False, "Prepare metadata-only crawl run payload."),
    _spec("sources promote-candidate", "app.cli.main", "admin", "local_write", False, "Promote one source candidate."),
    _spec("sources promote-candidates", "app.cli.main", "admin", "local_write", False, "Bulk promote source candidates."),
    _spec("sources readiness", "app.cli.main", "admin", "read_only", False, "Show parser readiness."),
    _spec("sources seed", "app.cli.main", "admin", "local_write", False, "Seed curated sources."),
    _spec("sources select", "app.cli.main", "operator", "read_only", False, "Preview source selection."),
    _spec("workflow", "app.cli", "operator", "live_action", False, "Workflow automation command group.", requires_confirmation=True),
    _spec("workflow acquire-company-apply-evidence", "app.cli.workflow_sendability", "operator", "external_read", False, "Acquire company apply evidence."),
    _spec("workflow acquire-official-domains", "app.cli.workflow_sendability", "operator", "external_read", False, "Acquire official domains."),
    _spec("workflow answer-clarification-task", "app.cli.workflow_sendability", "operator", "local_write", False, "Answer a clarification task."),
    _spec("workflow autopilot", "app.cli.workflow_autopilot", "operator", "live_action", False, "Run the full automation pipeline.", requires_confirmation=True),
    _spec("workflow browser-agent-model-plan", "app.cli.workflow_sendability", "dev", "read_only", False, "Print browser-agent model planning output.", requires_dev_mode=True),
    _spec("workflow browser-application-proof", "app.cli.workflow_sendability", "operator", "live_action", False, "Run browser proof for one application.", requires_confirmation=True),
    _spec("workflow browser-application-proof-batch", "app.cli.workflow_sendability", "operator", "live_action", False, "Run browser proof batch.", requires_confirmation=True),
    _spec("workflow build-proof-tracker", "app.cli.workflow_build_proof_tracker", "operator", "external_write", False, "Run proof tracker pipeline.", requires_confirmation=True),
    _spec("workflow company-to-sheet", "app.cli.workflow_company_to_sheet", "operator", "external_write", False, "Create company application and sync Sheets.", requires_confirmation=True),
    _spec("workflow convert-letters-pdf", "app.cli.workflow_convert_letters_pdf", "operator", "local_write", False, "Convert generated letters to PDF."),
    _spec("workflow convert-qualified-openings", "app.cli.workflow_sendability", "operator", "local_write", False, "Convert qualified openings."),
    _spec("workflow generate-letters", "app.cli.workflow_generate_letters", "operator", "local_write", False, "Generate application letters."),
    _spec("workflow harvest-direct-company-links", "app.cli.workflow_sendability", "operator", "external_read", False, "Harvest direct company links."),
    _spec("workflow import-clarification-tasks", "app.cli.workflow_sendability", "operator", "local_write", False, "Import clarification tasks."),
    _spec("workflow inspect-run", "app.cli.workflow_run_ledger", "operator", "read_only", False, "Inspect one workflow run."),
    _spec("workflow list-clarification-tasks", "app.cli.workflow_sendability", "operator", "read_only", False, "List clarification tasks."),
    _spec("workflow list-runs", "app.cli.workflow_run_ledger", "operator", "read_only", False, "List workflow runs."),
    _spec("workflow opening-to-sheet", "app.cli.workflow_opening_to_sheet", "operator", "external_write", False, "Create opening application and sync Sheets.", requires_confirmation=True),
    _spec("workflow prepare-browser-proof-targets", "app.cli.workflow_sendability", "operator", "local_write", False, "Prepare browser proof targets."),
    _spec("workflow prepare-sendability-targets", "app.cli.workflow_sendability", "operator", "external_read", False, "Prepare sendability targets."),
    _spec("workflow recover-apply-urls", "app.cli.workflow_sendability", "operator", "external_read", False, "Recover apply URLs."),
    _spec("workflow recurring-proof-run", "app.cli.workflow_recurring_proof_run", "operator", "external_write", False, "Run recurring proof tracker pipeline.", requires_confirmation=True),
    _spec("workflow refresh-to-sheets", "app.cli.workflow_refresh_to_sheets", "operator", "external_write", False, "Refresh crawl and Sheets projections.", requires_confirmation=True),
    _spec("workflow run-continuously", "app.cli.workflow_run_continuously", "operator", "live_action", False, "Run continuous automation worker.", requires_confirmation=True),
    _spec("workflow screenshot-emails", "app.cli.workflow_screenshot_emails", "operator", "local_write", False, "Capture email screenshots."),
    _spec("workflow sendability-audit", "app.cli.workflow_sendability", "operator", "read_only", False, "Audit sendability coverage."),
    _spec("workflow stop-autopilot", "app.cli.workflow_autopilot", "operator", "live_action", False, "Request autopilot stop.", requires_confirmation=True),
    _spec("workflow stop-worker", "app.cli.workflow_run_continuously", "operator", "live_action", False, "Request worker stop.", requires_confirmation=True),
)

COMMAND_SPECS_BY_NAME: dict[str, CliCommandSpec] = {spec.name: spec for spec in COMMAND_SPECS}


def iter_command_specs(*, product_only: bool = False) -> tuple[CliCommandSpec, ...]:
    specs = COMMAND_SPECS
    if product_only:
        specs = tuple(
            spec for spec in specs if spec.role == "user" and spec.product_visible
        )
    return tuple(sorted(specs, key=lambda spec: (VALID_ROLES.index(spec.role), spec.name)))


def get_command_spec(name: str) -> CliCommandSpec | None:
    return COMMAND_SPECS_BY_NAME.get(name)


def command_path_from_args(args: argparse.Namespace) -> str | None:
    names = [
        "command",
        "applications_command",
        "companies_command",
        "config_command",
        "cost_audit_command",
        "crawl_command",
        "db_command",
        "github_skills_command",
        "openings_command",
        "profile_command",
        "reporting_command",
        "sources_command",
        "planning_override_command",
        "workflow_command",
    ]
    parts = [getattr(args, name, None) for name in names]
    return " ".join(part for part in parts if part) or None


def dev_cli_is_enabled() -> bool:
    return os.environ.get(DEV_CLI_ENV_VAR) == "1"


def required_confirmation_kind(spec: CliCommandSpec) -> CliRiskLevel | Literal["legacy"] | None:
    if spec.role == "legacy" and spec.requires_confirmation:
        return "legacy"
    if spec.risk_level in HIGH_RISK_LEVELS:
        return spec.risk_level
    return None


def required_confirmation_flag(spec: CliCommandSpec) -> str | None:
    kind = required_confirmation_kind(spec)
    if kind is None:
        return None
    return CONFIRMATION_FLAGS[kind]


def confirmation_is_present(args: argparse.Namespace, spec: CliCommandSpec) -> bool:
    kind = required_confirmation_kind(spec)
    if kind is None:
        return True
    return bool(getattr(args, CONFIRMATION_DESTS[kind], False))


def enforce_command_guard(args: argparse.Namespace) -> int | None:
    command_path = command_path_from_args(args)
    if command_path is None:
        return None
    spec = get_command_spec(command_path)
    if spec is None:
        print(
            json.dumps(
                {
                    "error": "unclassified_cli_command",
                    "command": command_path,
                    "message": "This CLI command is not present in the command registry.",
                },
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 2
    if spec.requires_dev_mode and not dev_cli_is_enabled():
        print(
            json.dumps(
                {
                    "error": "dev_cli_disabled",
                    "command": command_path,
                    "message": f"Set {DEV_CLI_ENV_VAR}=1 to run dev/test CLI commands.",
                },
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 2
    confirmation_flag = required_confirmation_flag(spec)
    if confirmation_flag is not None and not confirmation_is_present(args, spec):
        print(
            json.dumps(
                {
                    "error": "high_risk_cli_confirmation_required",
                    "command": command_path,
                    "role": spec.role,
                    "risk_level": spec.risk_level,
                    "required_confirmation_flag": confirmation_flag,
                    "message": (
                        f"Refusing to run high-risk CLI command {command_path!r}: "
                        f"role={spec.role} risk={spec.risk_level}. Re-run with "
                        f"{confirmation_flag} if this is intentional."
                    ),
                },
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 2
    return None


def build_commands_payload(*, product_only: bool = False) -> dict:
    grouped: dict[str, list[dict]] = {
        ROLE_HEADINGS[role]: [] for role in VALID_ROLES
    }
    for spec in iter_command_specs(product_only=product_only):
        grouped[ROLE_HEADINGS[spec.role]].append(asdict(spec))
    if product_only:
        grouped = {
            heading: commands
            for heading, commands in grouped.items()
            if commands
        }
    return {
        "product_only": product_only,
        "command_count": sum(len(commands) for commands in grouped.values()),
        "groups": grouped,
    }


def handle_commands(args: argparse.Namespace) -> int:
    print(
        json.dumps(
            build_commands_payload(product_only=args.product),
            indent=2,
            sort_keys=True,
        )
    )
    return 0
