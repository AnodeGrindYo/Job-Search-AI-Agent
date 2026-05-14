from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
DEFAULT_FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "cv_import" / "fr"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def configure_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect French CV PDF fixtures through the MarkItDown-backed CV "
            "import path."
        )
    )
    parser.add_argument(
        "--fixture-dir",
        type=Path,
        default=DEFAULT_FIXTURE_DIR,
        help="Directory containing PDF fixtures.",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=None,
        help="Inspect one PDF instead of all PDFs in --fixture-dir.",
    )
    parser.add_argument(
        "--chars",
        type=int,
        default=2500,
        help="Number of extracted Markdown characters to print per PDF.",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        default=False,
        help="Print full extracted Markdown for each PDF.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Emit machine-readable JSON instead of human-readable text.",
    )
    parser.add_argument(
        "--import-smoke",
        action="store_true",
        default=False,
        help=(
            "Run a local DB import smoke using the actual MarkItDown text and a "
            "deterministic mock LLM."
        ),
    )
    return parser


def iter_pdf_paths(fixture_dir: Path, single_file: Path | None) -> list[Path]:
    if single_file is not None:
        path = single_file if single_file.is_absolute() else (REPO_ROOT / single_file)
        return [path.resolve()]
    return sorted(fixture_dir.resolve().glob("*.pdf"))


def summarize_markdown(markdown: str) -> dict[str, Any]:
    words = [word for word in markdown.replace("\n", " ").split(" ") if word]
    return {
        "characters": len(markdown),
        "lines": len(markdown.splitlines()),
        "words": len(words),
    }


def deterministic_llm_response(prompt: str) -> str:
    normalized = prompt.casefold()
    if "ecole centrale" in normalized or "école centrale" in normalized:
        return json.dumps(
            {
                "first_name": "Nom",
                "last_name": "Prenom",
                "headline": "Ingenieur",
                "skills": ["physique des solides", "bureau d etudes"],
                "education": [{"school": "Ecole Centrale Paris"}],
            },
            ensure_ascii=False,
        )
    if "cv fictif" in normalized:
        return json.dumps(
            {
                "headline": "Profil fictif",
                "skills": ["redaction de CV", "diplomes", "experiences"],
            },
            ensure_ascii=False,
        )
    if "jean-sebastien fictif" in normalized:
        return json.dumps(
            {
                "first_name": "Jean-Sebastien",
                "last_name": "Fictif",
                "skills": ["analyse", "gestion de projet", "communication"],
            },
            ensure_ascii=False,
        )
    return "{}"


def run_import_smoke(pdf_path: Path) -> dict[str, Any]:
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database
    from app.profile.cv_importer import import_cv_to_profile

    saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_cv_fixture_smoke_")).resolve()
    config = load_config(root_dir)
    bootstrap_from_config(config)
    connection = connect_database(config.database.sqlite_path)
    try:
        result = import_cv_to_profile(pdf_path, connection, deterministic_llm_response)
        return {
            "fields_updated": result.fields_updated,
            "skills_found": result.skills_found,
            "warnings": result.warnings,
        }
    finally:
        connection.close()
        if saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]


def inspect_pdf(pdf_path: Path, *, chars: int, full: bool, import_smoke: bool) -> dict[str, Any]:
    from app.profile.cv_importer import convert_cv_to_markdown

    markdown = convert_cv_to_markdown(pdf_path)
    output: dict[str, Any] = {
        "file": str(pdf_path.relative_to(REPO_ROOT) if pdf_path.is_relative_to(REPO_ROOT) else pdf_path),
        "summary": summarize_markdown(markdown),
        "markdown": markdown if full else markdown[:chars],
        "truncated": not full and len(markdown) > chars,
    }
    if import_smoke:
        output["import_smoke"] = run_import_smoke(pdf_path)
    return output


def print_human(results: list[dict[str, Any]]) -> None:
    for result in results:
        summary = result["summary"]
        print(f"==== {result['file']} ====")
        print(
            f"characters={summary['characters']} "
            f"words={summary['words']} lines={summary['lines']}"
        )
        if result.get("import_smoke") is not None:
            print("import_smoke=" + json.dumps(result["import_smoke"], ensure_ascii=False, sort_keys=True))
        print()
        print(result["markdown"])
        if result["truncated"]:
            print("\n[truncated: use --full to print all extracted Markdown]")
        print()


def main(argv: Sequence[str] | None = None) -> int:
    configure_stdout()
    args = build_parser().parse_args(argv)
    paths = iter_pdf_paths(args.fixture_dir, args.file)
    if not paths:
        print("No PDF fixtures found.", file=sys.stderr)
        return 2

    results = [
        inspect_pdf(path, chars=args.chars, full=args.full, import_smoke=args.import_smoke)
        for path in paths
    ]
    if args.json:
        print(json.dumps({"results": results}, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print_human(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
