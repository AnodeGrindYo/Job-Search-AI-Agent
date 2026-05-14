"""CLI handlers for local profile import commands."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.profile.cv_importer import (
    CV_EXTRACTION_SYSTEM_PROMPT,
    apply_extracted_profile_fields,
    build_import_preview,
    convert_cv_to_markdown,
    extract_profile_fields,
)


def handle_profile_import_cv(args) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        try:
            markdown = convert_cv_to_markdown(Path(args.file))
            fields = extract_profile_fields(
                markdown,
                lambda prompt: _generate_profile_extraction(
                    prompt,
                    model=getattr(args, "model", None) or config.llm.primary_model,
                ),
            )
        except Exception as exc:
            print(json.dumps({"error": f"cv_import_failed: {exc}"}, ensure_ascii=False), file=sys.stderr)
            return 2

        preview = build_import_preview(fields)
        print(json.dumps({"preview": preview}, ensure_ascii=False, sort_keys=True))

        force = bool(getattr(args, "force", False))
        if not force:
            answer = input("Write extracted fields to local profile? [y/N] ").strip().casefold()
            if answer not in {"y", "yes"}:
                print(json.dumps({"status": "cancelled"}, ensure_ascii=False))
                return 0

        result = apply_extracted_profile_fields(connection, fields, overwrite=force)
        print(
            json.dumps(
                {
                    "fields_updated": result.fields_updated,
                    "skills_found": result.skills_found,
                    "warnings": result.warnings,
                    "overwrite": force,
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )
        return 0
    finally:
        connection.close()


def _generate_profile_extraction(prompt: str, *, model: str) -> str:
    from app.llm.ollama_client import generate

    return generate(
        prompt,
        model=model,
        system=CV_EXTRACTION_SYSTEM_PROMPT,
        temperature=0.1,
    )
