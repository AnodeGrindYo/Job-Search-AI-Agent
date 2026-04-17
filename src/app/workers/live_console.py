"""Rich live console output for the autopilot pipeline.

Provides colored, animated terminal output when ``--verbose`` is set.
Falls back to plain timestamped stderr messages when ``rich`` is not installed.
"""

from __future__ import annotations

import datetime
import sys
from typing import Any

try:
    from rich.console import Console

    _HAS_RICH = True
except ImportError:
    _HAS_RICH = False


_STEP_LABELS: dict[str, str] = {
    "seed_discovery": "Seed Discovery",
    "source_expansion": "Source Expansion",
    "candidate_promotion": "Candidate Promotion",
    "crawl_openings": "Crawl Openings",
    "qualification": "Qualification",
    "cv_generation": "CV Generation",
    "company_evidence_harvest": "Evidence Harvest",
    "company_intelligence": "Company Intelligence",
    "motivation_letters": "Motivation Letters",
    "master_tracker_refresh": "Master Tracker",
    "sheets_sync": "Sheets Sync",
}

_STEP_WORK_LABELS: dict[str, str] = {
    "seed_discovery": "Scanning seed pages for job sources...",
    "source_expansion": "Expanding source registry from discovered pages...",
    "candidate_promotion": "Promoting eligible candidates to registry...",
    "crawl_openings": "Crawling sources for job openings...",
    "qualification": "Matching discovered openings against the stored profile...",
    "cv_generation": "Generating structured CV variants for qualified openings...",
    "company_evidence_harvest": "Harvesting evidence from company pages...",
    "company_intelligence": "Building company intelligence snapshots (LLM)...",
    "motivation_letters": "Generating motivation letters (LLM)...",
    "master_tracker_refresh": "Rebuilding master tracker projection...",
    "sheets_sync": "Syncing data to Google Sheets...",
}


class _NullContext:
    """No-op context manager used as spinner fallback."""

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class LiveReporter:
    """Rich console reporter for autopilot pipeline progress.

    When ``rich`` is available, shows colored output with animated spinners.
    Falls back to plain timestamped stderr messages otherwise.
    """

    def __init__(self, *, enabled: bool = True):
        self._enabled = enabled
        self._rich = enabled and _HAS_RICH
        if self._rich:
            self._console = Console(stderr=True, highlight=False)
        else:
            self._console = None

    @property
    def is_rich(self) -> bool:
        return self._rich

    # ── Low-level output ─────────────────────────────────────────

    def _plain(self, msg: str) -> None:
        if self._enabled:
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            print(f"[{ts}] {msg}", file=sys.stderr, flush=True)

    # ── Worker lifecycle ─────────────────────────────────────────

    def worker_info(self, msg: str) -> None:
        if not self._enabled:
            return
        if self._rich:
            self._console.print(f"  [dim]{msg}[/]")
        else:
            self._plain(msg)

    # ── Cycle lifecycle ──────────────────────────────────────────

    def cycle_header(self, cycle_index: int, total_steps: int) -> None:
        if not self._enabled:
            return
        if self._rich:
            self._console.print()
            self._console.rule(
                f"[bold cyan]AUTOPILOT CYCLE {cycle_index}[/]"
                f"  [dim]({total_steps} steps)[/]",
                style="cyan",
            )
            self._console.print()
        else:
            self._plain(f"cycle {cycle_index}: starting ({total_steps} steps)")

    def cycle_footer(
        self, cycle_index: int, status: str, elapsed: float
    ) -> None:
        if not self._enabled:
            return
        if self._rich:
            color = {"ok": "green", "stopped": "yellow"}.get(status, "red")
            icon = {"ok": "✓", "stopped": "■"}.get(status, "✗")
            self._console.print()
            self._console.rule(
                f"[bold {color}]{icon} CYCLE {cycle_index}"
                f" {status.upper()}[/]  [dim]({elapsed:.1f}s)[/]",
                style=color,
            )
            self._console.print()
        else:
            self._plain(f"cycle {cycle_index}: {status} ({elapsed:.1f}s total)")

    # ── Step lifecycle ───────────────────────────────────────────

    def step_starting(self, step_idx: int, total: int, step_name: str):
        """Print step header and return a spinner context manager."""
        label = _STEP_LABELS.get(step_name, step_name)
        work_label = _STEP_WORK_LABELS.get(step_name, "Working...")

        if not self._enabled:
            return _NullContext()

        if self._rich:
            self._console.print(
                f"  [bold white]\\[{step_idx}/{total}][/]"
                f"  [bold]{label}[/]"
            )
            return self._console.status(
                f"       [dim italic]{work_label}[/]",
                spinner="dots",
                spinner_style="cyan",
            )

        self._plain(f"  [{step_idx}/{total}] {step_name} ...")
        return _NullContext()

    def step_ok(
        self,
        step_idx: int,
        total: int,
        step_name: str,
        elapsed: float,
        result: Any,
    ) -> None:
        label = _STEP_LABELS.get(step_name, step_name)
        if not self._enabled:
            return
        if self._rich:
            self._console.print(
                f"       [green]✓[/] [bold green]{label}[/]"
                f" [dim]({elapsed:.1f}s)[/]"
            )
            self._format_step_result(step_name, result)
            self._console.print()
        else:
            self._plain(
                f"  [{step_idx}/{total}] {step_name} OK ({elapsed:.1f}s)"
            )

    def step_error(
        self,
        step_idx: int,
        total: int,
        step_name: str,
        elapsed: float,
        error_msg: str,
    ) -> None:
        label = _STEP_LABELS.get(step_name, step_name)
        if not self._enabled:
            return
        if self._rich:
            self._console.print(
                f"       [red]✗[/] [bold red]{label} FAILED[/]"
                f" [dim]({elapsed:.1f}s)[/]"
            )
            self._console.print(f"       [red dim]{error_msg}[/]")
            self._console.print()
        else:
            self._plain(
                f"  [{step_idx}/{total}] {step_name}"
                f" FAILED ({elapsed:.1f}s): {error_msg}"
            )

    def stop_requested(self, before_step: str) -> None:
        label = _STEP_LABELS.get(before_step, before_step)
        if not self._enabled:
            return
        if self._rich:
            self._console.print(
                f"  [bold yellow]■ Stop requested[/]"
                f" [dim]before {label}[/]"
            )
        else:
            self._plain(
                f"  stop requested, aborting before {before_step}"
            )

    # ── Detail: per-item progress within steps ───────────────────

    def detail(self, msg: str) -> None:
        """Show a detail line within a step (e.g. per-company progress)."""
        if not self._enabled:
            return
        if self._rich:
            self._console.print(f"       [dim]│[/] {msg}")
        else:
            self._plain(f"    {msg}")

    # ── Step result formatters ───────────────────────────────────

    def _format_step_result(self, step_name: str, result: Any) -> None:
        if result is None or not isinstance(result, dict):
            return
        formatter = {
            "seed_discovery": self._fmt_seed_discovery,
            "source_expansion": self._fmt_source_expansion,
            "candidate_promotion": self._fmt_candidate_promotion,
            "crawl_openings": self._fmt_crawl_openings,
            "qualification": self._fmt_qualification,
            "cv_generation": self._fmt_cv_generation,
            "company_evidence_harvest": self._fmt_evidence_harvest,
            "company_intelligence": self._fmt_intelligence,
            "motivation_letters": self._fmt_motivation_letters,
            "master_tracker_refresh": self._fmt_master_tracker,
            "sheets_sync": self._fmt_sheets_sync,
        }.get(step_name)
        if formatter:
            formatter(result)
        else:
            self._fmt_generic(result)

    def _kv(self, label: str, val: Any, *, color: str = "cyan") -> None:
        self._console.print(f"       [dim]│[/] [{color}]{label}:[/] {val}")

    def _fmt_generic(self, result: dict) -> None:
        for key, val in result.items():
            if isinstance(val, (str, int, float, bool)):
                self._kv(key, val)

    def _fmt_seed_discovery(self, r: dict) -> None:
        self._kv("Pages scanned", r.get("pages_scanned", 0))
        self._kv("Links seen", r.get("links_seen", 0))
        self._kv("Candidates discovered", r.get("candidates_discovered", 0))
        created = r.get("candidates_created", 0)
        self._kv("New", created, color="green" if created else "dim")
        updated = r.get("candidates_updated", 0)
        self._kv("Updated", updated, color="yellow" if updated else "dim")
        promotable = r.get("candidates_promotable", 0)
        self._kv("Promotable", promotable, color="green" if promotable else "dim")

    def _fmt_source_expansion(self, r: dict) -> None:
        self._kv("Sources processed", r.get("processed_source_count", 0))
        total = r.get("candidate_count_total", 0)
        self._kv("Candidates found", total)
        persisted = r.get("candidate_count_persisted", 0)
        self._kv("Persisted", persisted, color="green" if persisted else "dim")
        filtered = r.get("candidate_count_filtered_out", 0)
        if filtered:
            self._kv("Filtered out", filtered, color="yellow")
        skipped = r.get("candidate_count_skipped_existing_root_url", 0)
        if skipped:
            self._kv("Skipped (existing)", skipped, color="dim")
        by_type = r.get("candidate_count_by_type", {})
        if by_type:
            parts = ", ".join(
                f"{k}: {v}" for k, v in sorted(by_type.items()) if v
            )
            if parts:
                self._console.print(f"       [dim]│ By type: {parts}[/]")

    def _fmt_candidate_promotion(self, r: dict) -> None:
        self._kv("Candidates seen", r.get("candidates_seen", 0))
        eligible = r.get("candidates_eligible", 0)
        self._kv("Eligible", eligible, color="cyan" if eligible else "dim")
        promoted = r.get("candidates_promoted", 0)
        self._kv("Promoted", promoted, color="green" if promoted else "dim")
        already = r.get("candidates_skipped_already_promoted", 0)
        if already:
            self._kv("Already promoted", already, color="dim")
        existing = r.get("candidates_skipped_existing", 0)
        if existing:
            self._kv("In registry already", existing, color="dim")

    def _fmt_crawl_openings(self, r: dict) -> None:
        self._kv("Sources selected", r.get("total_selected", 0))
        crawled = r.get("total_crawled", 0)
        self._kv("Crawled", crawled, color="green" if crawled else "dim")
        failed = r.get("total_failed", 0)
        if failed:
            self._kv("Failed", failed, color="red")
        parsed = r.get("total_parsed", 0)
        self._kv("Jobs parsed", parsed, color="cyan" if parsed else "dim")
        persisted = r.get("total_persisted", 0)
        self._kv(
            "Jobs persisted",
            persisted,
            color="green" if persisted else "dim",
        )
        sources = r.get("sources", [])
        if sources:
            for src in sources[:8]:
                name = src.get("source_name", "?")
                st = src.get("status", "?")
                if st == "ok":
                    ptype = src.get("parser_type", "?")
                    p = src.get("parsed", 0)
                    ps = src.get("persisted", 0)
                    self._console.print(
                        f"       [dim]│   {name}:"
                        f" {p} parsed, {ps} persisted ({ptype})[/]"
                    )
                elif st == "fetch_failed":
                    self._console.print(
                        f"       [dim]│   [red]{name}: fetch failed[/][/]"
                    )
                elif st == "error":
                    err = str(src.get("error", ""))[:60]
                    self._console.print(
                        f"       [dim]│   [red]{name}: {err}[/][/]"
                    )
            if len(sources) > 8:
                self._console.print(
                    f"       [dim]│   ... and {len(sources) - 8} more[/]"
                )

    def _fmt_qualification(self, r: dict) -> None:
        status = r.get("status", "")
        if status == "skipped":
            self._console.print(
                f"       [dim]│ Skipped: {r.get('reason', '')}[/]"
            )
            return
        self._kv("Qualified", r.get("qualified", 0), color="green")
        self._kv("Rejected", r.get("rejected", 0), color="yellow")
        if r.get("dry_run"):
            self._kv("Mode", "dry run", color="dim")

    def _fmt_cv_generation(self, r: dict) -> None:
        status = r.get("status", "")
        if status == "skipped":
            self._console.print(
                f"       [dim]â”‚ Skipped: {r.get('reason', '')}[/]"
            )
            return
        self._kv("Openings selected", r.get("selected", 0))
        skipped = r.get("skipped_existing", 0)
        if skipped:
            self._kv("Skipped existing", skipped, color="dim")
        generated = r.get("generated", 0)
        self._kv(
            "CV documents generated",
            generated,
            color="green" if generated else "dim",
        )
        if r.get("dry_run"):
            self._kv("Mode", "dry run", color="dim")

    def _fmt_evidence_harvest(self, r: dict) -> None:
        self._kv("Companies selected", r.get("total_selected", 0))
        harvested = r.get("total_harvested", 0)
        self._kv(
            "Harvested", harvested, color="green" if harvested else "dim"
        )
        skipped = r.get("total_skipped", 0)
        if skipped:
            self._kv("Skipped", skipped, color="dim")
        errors = r.get("total_errors", 0)
        if errors:
            self._kv("Errors", errors, color="red")

    def _fmt_intelligence(self, r: dict) -> None:
        self._kv("Companies selected", r.get("total_selected", 0))
        built = r.get("total_built", 0)
        self._kv(
            "Intelligence built", built, color="green" if built else "dim"
        )
        skipped = r.get("total_skipped", 0)
        if skipped:
            self._kv("Skipped (existing)", skipped, color="dim")

    def _fmt_motivation_letters(self, r: dict) -> None:
        status = r.get("status", "")
        if status == "skipped":
            self._console.print(
                f"       [dim]│ Skipped: {r.get('reason', '')}[/]"
            )
            return
        if status == "dry_run":
            self._kv("Total targets", r.get("total_targets", 0))
            self._kv("Already generated", r.get("already_generated", 0))
            self._kv("Pending", r.get("pending", 0), color="yellow")
            return
        self._kv("Total targets", r.get("total_targets", 0))
        already = r.get("already_generated", 0)
        if already:
            self._kv("Already generated", already, color="dim")
        generated = r.get("generated", 0)
        self._kv(
            "Generated", generated, color="green" if generated else "dim"
        )
        errors = r.get("errors", 0)
        if errors:
            self._kv("Errors", errors, color="red")

    def _fmt_master_tracker(self, r: dict) -> None:
        self._kv("Total rows", r.get("total_rows", 0))
        by_type = r.get("row_type_counts", {})
        if by_type:
            parts = ", ".join(
                f"{k}: {v}" for k, v in sorted(by_type.items()) if v
            )
            if parts:
                self._console.print(f"       [dim]│ {parts}[/]")

    def _fmt_sheets_sync(self, r: dict) -> None:
        status = r.get("status", "")
        if status == "skipped":
            self._console.print(
                f"       [dim]│ Skipped: {r.get('reason', '')}[/]"
            )
            return
        worksheets = r.get("worksheets", {})
        for ws_name, ws_info in worksheets.items():
            ws_status = ws_info.get("status", "?")
            if ws_status == "ok":
                count = ws_info.get("synced_count", 0)
                self._console.print(
                    f"       [dim]│[/] [green]{ws_name}:[/] {count} rows"
                )
            else:
                reason = ws_info.get("reason", "error")
                self._console.print(
                    f"       [dim]│[/] [red]{ws_name}: {reason}[/]"
                )
