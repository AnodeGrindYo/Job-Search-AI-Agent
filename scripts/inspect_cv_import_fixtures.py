from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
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
            "deterministic CI-safe LLM stub."
        ),
    )
    parser.add_argument(
        "--real-llm",
        action="store_true",
        default=False,
        help="Call the real local Ollama model and print structured extracted fields.",
    )
    parser.add_argument(
        "--real-import",
        action="store_true",
        default=False,
        help=(
            "With --real-llm, apply the extracted fields to a temporary local DB "
            "and print the import result."
        ),
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Ollama model for --real-llm (default: repository config primary model).",
    )
    parser.add_argument(
        "--ollama-base-url",
        default="http://localhost:11434",
        help="Ollama base URL for --real-llm.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=300,
        help="Ollama timeout in seconds for --real-llm.",
    )
    parser.add_argument(
        "--list-models",
        action="store_true",
        default=False,
        help="List locally available Ollama models and exit.",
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


def run_real_llm_extraction(
    markdown: str,
    *,
    model: str | None,
    base_url: str,
    timeout: int,
) -> dict[str, Any]:
    from app.config import load_config
    from app.llm.ollama_client import generate
    from app.profile.cv_importer import CV_EXTRACTION_SYSTEM_PROMPT, extract_profile_fields

    selected_model = model or load_config().llm.primary_model

    def llm_fn(prompt: str) -> str:
        return generate(
            prompt,
            model=selected_model,
            system=CV_EXTRACTION_SYSTEM_PROMPT,
            base_url=base_url,
            timeout=timeout,
            temperature=0.1,
        )

    try:
        fields = extract_profile_fields(markdown, llm_fn)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"Ollama returned HTTP {exc.code} for model {selected_model!r}. "
            "Run with --list-models, then pass an installed model with --model."
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Cannot reach Ollama at {base_url!r}: {exc.reason}. "
            "Start Ollama or pass --ollama-base-url."
        ) from exc
    return {
        "model": selected_model,
        "fields": fields,
    }


def run_real_import(extracted_fields: dict[str, Any]) -> dict[str, Any]:
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database
    from app.profile.cv_importer import apply_extracted_profile_fields

    saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_cv_real_import_")).resolve()
    config = load_config(root_dir)
    bootstrap_from_config(config)
    connection = connect_database(config.database.sqlite_path)
    try:
        result = apply_extracted_profile_fields(connection, extracted_fields, overwrite=True)
        return {
            "temporary_root": str(root_dir),
            "temporary_database": str(config.database.sqlite_path),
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


def inspect_pdf(
    pdf_path: Path,
    *,
    chars: int,
    full: bool,
    import_smoke: bool,
    real_llm: bool,
    real_import: bool,
    model: str | None,
    ollama_base_url: str,
    timeout: int,
) -> dict[str, Any]:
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
    if real_llm:
        real_extraction = run_real_llm_extraction(
            markdown,
            model=model,
            base_url=ollama_base_url,
            timeout=timeout,
        )
        output["real_llm_extraction"] = real_extraction
        if real_import:
            output["real_import"] = run_real_import(real_extraction["fields"])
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
        if result.get("real_llm_extraction") is not None:
            print("real_llm_extraction=" + json.dumps(result["real_llm_extraction"], ensure_ascii=False, indent=2, sort_keys=True))
        if result.get("real_import") is not None:
            print("real_import=" + json.dumps(result["real_import"], ensure_ascii=False, indent=2, sort_keys=True))
        print()
        print(result["markdown"])
        if result["truncated"]:
            print("\n[truncated: use --full to print all extracted Markdown]")
        print()


def list_ollama_models(*, base_url: str, timeout: int) -> list[str]:
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/tags",
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Ollama model listing failed with HTTP {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Cannot reach Ollama at {base_url!r}: {exc.reason}.") from exc
    models = payload.get("models", [])
    return [
        str(model.get("name"))
        for model in models
        if isinstance(model, dict) and model.get("name")
    ]


def main(argv: Sequence[str] | None = None) -> int:
    configure_stdout()
    args = build_parser().parse_args(argv)
    if args.list_models:
        try:
            models = list_ollama_models(base_url=args.ollama_base_url, timeout=args.timeout)
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps({"models": models}, ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    paths = iter_pdf_paths(args.fixture_dir, args.file)
    if not paths:
        print("No PDF fixtures found.", file=sys.stderr)
        return 2

    try:
        results = [
            inspect_pdf(
                path,
                chars=args.chars,
                full=args.full,
                import_smoke=args.import_smoke,
                real_llm=args.real_llm,
                real_import=args.real_import,
                model=args.model,
                ollama_base_url=args.ollama_base_url,
                timeout=args.timeout,
            )
            for path in paths
        ]
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"results": results}, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print_human(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
