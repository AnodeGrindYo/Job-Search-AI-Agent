"""Distribution and diagnostic bundle exclusion rules."""

from __future__ import annotations

from pathlib import Path


EXCLUDED_EXACT_NAMES = {
    ".env",
    ".git",
    ".pytest_cache",
    "__pycache__",
}

EXCLUDED_SUFFIXES = {
    ".db",
    ".db-shm",
    ".db-wal",
    ".env",
    ".log",
    ".sqlite",
    ".sqlite3",
}

EXCLUDED_PATH_PARTS = {
    ".git",
    ".tmp",
    ".venv",
    "artifacts",
    "download_cache",
    "logs",
    "node_modules",
    "raw",
    "var",
}

PRIVATE_DOCUMENT_PARTS = {
    "cv_dataset",
    "cv_documents",
    "generated_letters",
    "motivation_letters",
    "proof_pack",
    "resumes pdf",
}


def should_exclude_from_distribution(path: str | Path) -> bool:
    """Return True for files/directories excluded from commercial bundles."""
    parts = [part.lower() for part in Path(path).parts]
    name = parts[-1] if parts else ""
    suffixes = [suffix.lower() for suffix in Path(name).suffixes]
    if name in EXCLUDED_EXACT_NAMES:
        return True
    if any(part in EXCLUDED_PATH_PARTS for part in parts):
        return True
    if any(part in PRIVATE_DOCUMENT_PARTS for part in parts):
        return True
    if any(suffix in EXCLUDED_SUFFIXES for suffix in suffixes):
        return True
    if name.endswith((".sqlite3", ".sqlite", ".db", ".log")):
        return True
    return False


def collect_distribution_files(root: Path) -> list[Path]:
    """List bundle-safe files under root, excluding private/generated paths."""
    root = root.resolve()
    files: list[Path] = []
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if should_exclude_from_distribution(relative):
            continue
        if path.is_file():
            files.append(relative)
    return sorted(files)

