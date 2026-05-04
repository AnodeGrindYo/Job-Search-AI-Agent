from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent
TRACKING_ITEMS_DIR = REPO_ROOT / "tracking" / "items"
MASTER_TRACKER_PATH = TRACKING_ITEMS_DIR / "EVO-MASTER.md"
CONFIG_PATH = REPO_ROOT / "tracking" / "branch_governance.json"

ITEM_FILENAME_PATTERN = re.compile(r"^(EVO|INIT|DISC)-\d{4}(?:-.+)?\.md$")
ITEM_ID_PATTERN = re.compile(r"^(EVO|INIT|DISC)-\d{4}$")
BRANCH_ITEM_ID_PATTERN = re.compile(
    r"^(?:origin/)?(?:feature|fix)/(evo|init|disc)-(\d{4})(?:-.+)?$",
    re.IGNORECASE,
)


@dataclass(slots=True)
class ValidationIssue:
    level: str
    message: str


def read_governance_config(config_path: Path = CONFIG_PATH) -> dict[str, object]:
    return json.loads(config_path.read_text(encoding="utf-8"))


def ensure_master_tracker_is_utf8(master_tracker_path: Path = MASTER_TRACKER_PATH) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    raw = master_tracker_path.read_bytes()

    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        issues.append(
            ValidationIssue(
                "ERROR",
                "tracking/items/EVO-MASTER.md must be UTF-8, not UTF-16/BOM encoded.",
            )
        )
        return issues

    try:
        master_tracker_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        issues.append(
            ValidationIssue(
                "ERROR",
                f"tracking/items/EVO-MASTER.md is not valid UTF-8: {exc}",
            )
        )
    return issues


def find_duplicate_tracking_item_ids(tracking_items_dir: Path = TRACKING_ITEMS_DIR) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    by_id: dict[str, list[str]] = {}

    for path in sorted(tracking_items_dir.glob("*.md")):
        if path.name == "EVO-MASTER.md":
            continue
        if not ITEM_FILENAME_PATTERN.match(path.name):
            continue
        item_id = "-".join(path.stem.split("-")[:2])
        by_id.setdefault(item_id, []).append(path.name)

    for item_id, names in sorted(by_id.items()):
        if len(names) > 1:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"duplicate tracking item id {item_id}: {', '.join(names)}",
                )
            )
    return issues


def parse_master_execution_authority(master_text: str) -> dict[str, str]:
    fields = {
        "current_item": "- Item en cours (autorité d'exécution) :",
        "next_prompt": "- Prochain prompt executable (PRIORITE) :",
        "allowed_branch": "- Branche autorisée pour l'item en cours :",
    }
    parsed: dict[str, str] = {}
    for key, prefix in fields.items():
        for line in master_text.splitlines():
            if line.startswith(prefix):
                parsed[key] = line[len(prefix):].strip()
                break
    return parsed


def validate_master_execution_authority(master_tracker_path: Path = MASTER_TRACKER_PATH) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    text = master_tracker_path.read_text(encoding="utf-8")
    parsed = parse_master_execution_authority(text)

    for key in ("current_item", "next_prompt", "allowed_branch"):
        value = parsed.get(key, "")
        if not value:
            issues.append(ValidationIssue("ERROR", f"EVO-MASTER.md missing execution-authority field: {key}"))

    current_item = parsed.get("current_item", "").split()[0]
    if current_item and not ITEM_ID_PATTERN.match(current_item):
        issues.append(
            ValidationIssue(
                "ERROR",
                f"EVO-MASTER current execution item must start with a concrete item id, got: {parsed.get('current_item', '')}",
            )
        )

    if "EVO-0050" in parsed.get("current_item", "") or "EVO-0050" in parsed.get("next_prompt", ""):
        issues.append(
            ValidationIssue(
                "ERROR",
                "EVO-MASTER points directly at the frozen Godot chain. The execution authority must target the governance/motor gate first.",
            )
        )
    return issues


def normalise_ref(ref: str) -> str:
    return ref[7:] if ref.startswith("origin/") else ref


def collect_git_refs(repo_root: Path = REPO_ROOT) -> list[str]:
    command = [
        "git",
        "-C",
        str(repo_root),
        "for-each-ref",
        "--format=%(refname:short)",
        "refs/heads",
        "refs/remotes/origin",
    ]
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        return []
    return [line.strip() for line in completed.stdout.splitlines() if line.strip()]


def find_unexpected_branch_id_collisions(
    refs: Iterable[str],
    allowed_collisions: dict[str, list[str]],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    grouped: dict[str, set[str]] = {}

    for ref in refs:
        match = BRANCH_ITEM_ID_PATTERN.match(ref)
        if not match:
            continue
        family = match.group(1).upper()
        item_id = f"{family}-{match.group(2)}"
        grouped.setdefault(item_id, set()).add(normalise_ref(ref))

    for item_id, branches in sorted(grouped.items()):
        if len(branches) <= 1:
            continue
        allowed = {normalise_ref(branch) for branch in allowed_collisions.get(item_id, [])}
        if branches != allowed:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"unexpected branch id collision for {item_id}: {', '.join(sorted(branches))}",
                )
            )
    return issues


def find_forbidden_live_branches(refs: Iterable[str], forbidden_branches: list[str]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    normalised_refs = {normalise_ref(ref) for ref in refs}
    for branch in forbidden_branches:
        if branch in normalised_refs:
            issues.append(
                ValidationIssue(
                    "WARN",
                    f"legacy read-only branch still exists and must not be reused for new work: {branch}",
                )
            )
    return issues


def run_validation() -> list[ValidationIssue]:
    config = read_governance_config()
    refs = collect_git_refs()

    issues: list[ValidationIssue] = []
    issues.extend(ensure_master_tracker_is_utf8())
    issues.extend(find_duplicate_tracking_item_ids())
    issues.extend(validate_master_execution_authority())
    issues.extend(
        find_unexpected_branch_id_collisions(
            refs,
            config.get("allowed_legacy_branch_id_collisions", {}),
        )
    )
    issues.extend(
        find_forbidden_live_branches(
            refs,
            config.get("forbidden_new_work_branches", []),
        )
    )
    return issues


def main() -> int:
    issues = run_validation()
    has_error = False
    for issue in issues:
        print(f"{issue.level}: {issue.message}")
        if issue.level == "ERROR":
            has_error = True

    if has_error:
        return 1

    print("Tracking and branch governance validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
