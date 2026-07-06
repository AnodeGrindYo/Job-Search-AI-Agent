"""Beta launch readiness gates and checklist (INIT-0143).

Defines the minimum criteria that must be met before:
1. Inviting external beta testers
2. Enabling auto-send for a user
3. Scaling beyond 10 users
4. Moving to paid tiers

Usage::

    from app.beta.launch_gates import check_beta_readiness, BetaReadinessReport

    report = check_beta_readiness(connection)
    if report.ready_for_testers:
        # Safe to invite first beta users
        pass
    for gate in report.failed_gates:
        print(f"BLOCKED: {gate.name} — {gate.reason}")
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


# ---------------------------------------------------------------------------
# Gate definitions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LaunchGate:
    """A single go/no-go criterion."""
    name: str
    description: str
    category: str          # "auth" | "isolation" | "observability" | "ux" | "legal"
    blocking: bool = True  # blocking gates must pass before any external tester


# Ordered checklist — blocking gates first
LAUNCH_GATES: tuple[LaunchGate, ...] = (
    # Auth & accounts
    LaunchGate("user_accounts", "users table exists with id/email/status", "auth", blocking=True),
    LaunchGate("session_tokens", "user_sessions table exists with token_hash", "auth", blocking=True),
    LaunchGate("local_dev_user", "local dev user id=1 exists", "auth", blocking=True),

    # Data isolation
    LaunchGate("ownership_columns", "user_id column in applications and workflow_runs", "isolation", blocking=True),
    LaunchGate("onboarding_table", "user_onboarding table exists", "isolation", blocking=True),

    # Observability
    LaunchGate("diagnostics_table", "diagnostics_log table exists", "observability", blocking=True),
    LaunchGate("bug_reports_table", "bug_reports table exists", "observability", blocking=True),

    # Security / GDPR
    LaunchGate("gdpr_export", "export_user_data function importable", "legal", blocking=True),
    LaunchGate("gdpr_delete", "delete_user_data function importable", "legal", blocking=True),

    # UX / feature
    LaunchGate("auth_me_route", "/auth/me route registered", "ux", blocking=True),
    LaunchGate("onboarding_wizard", "onboarding wizard can produce TargetProfile", "ux", blocking=True),
    LaunchGate("send_gate", "automation blocked for incomplete onboarding", "ux", blocking=True),

    # Non-blocking quality gates
    LaunchGate("inference_available", "Ollama running with at least one model", "quality", blocking=False),
    LaunchGate("admin_console", "/admin/console/health route accessible", "quality", blocking=False),
    LaunchGate("topology_route", "/infra/topology/brief accessible", "quality", blocking=False),
)


# ---------------------------------------------------------------------------
# Gate check result
# ---------------------------------------------------------------------------

@dataclass
class GateResult:
    gate: LaunchGate
    passed: bool
    reason: str = ""
    detail: Any = None


@dataclass
class BetaReadinessReport:
    checked_at: str
    passed_gates: list[GateResult] = field(default_factory=list)
    failed_gates: list[GateResult] = field(default_factory=list)
    warnings: list[GateResult] = field(default_factory=list)

    @property
    def ready_for_testers(self) -> bool:
        """True when all blocking gates pass."""
        return all(g.passed for g in self.passed_gates + self.failed_gates
                   if g.gate.blocking)

    @property
    def blocking_failures(self) -> list[GateResult]:
        return [g for g in self.failed_gates if g.gate.blocking]

    def to_dict(self) -> dict:
        return {
            "checked_at": self.checked_at,
            "ready_for_testers": self.ready_for_testers,
            "blocking_failures": len(self.blocking_failures),
            "non_blocking_warnings": len(self.warnings),
            "passed": [{"name": g.gate.name, "category": g.gate.category} for g in self.passed_gates],
            "failed": [
                {"name": g.gate.name, "category": g.gate.category,
                 "blocking": g.gate.blocking, "reason": g.reason}
                for g in self.failed_gates
            ],
        }


# ---------------------------------------------------------------------------
# Gate checks
# ---------------------------------------------------------------------------

def check_beta_readiness(
    connection: sqlite3.Connection | None = None,
    *,
    check_inference: bool = False,
) -> BetaReadinessReport:
    """Run all launch gates and return a readiness report.

    Args:
        connection: SQLite connection for DB-level checks. Required for
                    most gates; pass None to check code-level gates only.
        check_inference: whether to probe Ollama (adds latency).
    """
    now = datetime.now(timezone.utc).isoformat()
    results: list[GateResult] = []

    for gate in LAUNCH_GATES:
        result = _check_gate(gate, connection, check_inference=check_inference)
        results.append(result)

    passed = [r for r in results if r.passed]
    failed = [r for r in results if not r.passed and r.gate.blocking]
    warnings = [r for r in results if not r.passed and not r.gate.blocking]

    return BetaReadinessReport(
        checked_at=now,
        passed_gates=passed,
        failed_gates=failed,
        warnings=warnings,
    )


def _check_gate(
    gate: LaunchGate,
    connection: sqlite3.Connection | None,
    check_inference: bool = False,
) -> GateResult:
    try:
        if gate.name == "user_accounts":
            _require_table(connection, "users", ["id", "email", "status"])
            return GateResult(gate=gate, passed=True)

        if gate.name == "session_tokens":
            _require_table(connection, "user_sessions", ["id", "user_id", "token_hash"])
            return GateResult(gate=gate, passed=True)

        if gate.name == "local_dev_user":
            if connection is None:
                return GateResult(gate=gate, passed=False, reason="no DB connection")
            row = connection.execute("SELECT id FROM users WHERE id = 1;").fetchone()
            if row:
                return GateResult(gate=gate, passed=True)
            return GateResult(gate=gate, passed=False, reason="local dev user (id=1) not seeded")

        if gate.name == "ownership_columns":
            for table in ("applications", "workflow_runs"):
                _require_column(connection, table, "user_id")
            return GateResult(gate=gate, passed=True)

        if gate.name == "onboarding_table":
            _require_table(connection, "user_onboarding", ["user_id", "step_consent_done"])
            return GateResult(gate=gate, passed=True)

        if gate.name == "diagnostics_table":
            _require_table(connection, "diagnostics_log", ["id", "correlation_id", "event_type"])
            return GateResult(gate=gate, passed=True)

        if gate.name == "bug_reports_table":
            _require_table(connection, "bug_reports", ["id", "correlation_id", "title"])
            return GateResult(gate=gate, passed=True)

        if gate.name == "gdpr_export":
            from app.security.gdpr import export_user_data  # noqa
            return GateResult(gate=gate, passed=True)

        if gate.name == "gdpr_delete":
            from app.security.gdpr import delete_user_data  # noqa
            return GateResult(gate=gate, passed=True)

        if gate.name == "auth_me_route":
            from app.server.routes.auth import router  # noqa
            route_paths = [r.path for r in router.routes]
            if any("/me" in p for p in route_paths):
                return GateResult(gate=gate, passed=True)
            return GateResult(gate=gate, passed=False, reason="/auth/me not registered")

        if gate.name == "onboarding_wizard":
            from app.onboarding.wizard import save_profile_step  # noqa
            from app.profile.target_profile import normalize_profile
            test_profile = normalize_profile({
                "target_roles": ["assistant administratif"],
                "target_locations": ["paris"],
            })
            if not test_profile.is_compat_default:
                return GateResult(gate=gate, passed=True)
            return GateResult(gate=gate, passed=False, reason="TargetProfile normalizer broken")

        if gate.name == "send_gate":
            from app.onboarding.wizard import check_automation_gate, OnboardingState
            fresh = OnboardingState(user_id=99)
            g = check_automation_gate(fresh)
            if not g.allowed:
                return GateResult(gate=gate, passed=True)
            return GateResult(gate=gate, passed=False, reason="automation not blocked for empty profile")

        if gate.name == "inference_available" and check_inference:
            from app.infra.topology import _probe_ollama
            cap = _probe_ollama()
            if cap.ollama_available:
                return GateResult(gate=gate, passed=True, detail={"models": list(cap.available_models)})
            return GateResult(gate=gate, passed=False, reason=cap.note)

        if gate.name == "inference_available":
            return GateResult(gate=gate, passed=False, reason="inference probe skipped (check_inference=False)")

        if gate.name in ("admin_console", "topology_route"):
            # Just check the module imports
            from app.server.routes.admin_console import router as ac  # noqa
            from app.server.routes.infra import router as ir  # noqa
            return GateResult(gate=gate, passed=True)

    except Exception as exc:
        return GateResult(gate=gate, passed=False, reason=f"{type(exc).__name__}: {exc}")

    return GateResult(gate=gate, passed=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_table(
    connection: sqlite3.Connection | None,
    table: str,
    required_columns: list[str],
) -> None:
    if connection is None:
        raise RuntimeError(f"no DB connection to check table {table}")
    rows = connection.execute(f"PRAGMA table_info({table});").fetchall()
    if not rows:
        raise RuntimeError(f"table {table} not found")
    existing = {r[1] for r in rows}
    missing = [c for c in required_columns if c not in existing]
    if missing:
        raise RuntimeError(f"table {table} missing columns: {missing}")


def _require_column(
    connection: sqlite3.Connection | None,
    table: str,
    column: str,
) -> None:
    _require_table(connection, table, [column])
