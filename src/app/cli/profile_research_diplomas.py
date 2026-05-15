"""CLI handler for diploma web research (EVO-0075)."""

from __future__ import annotations

import json
import sys

from app.config import load_config
from app.db import bootstrap_from_config, connect_database


def handle_profile_research_diplomas(args) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        from app.profile.diploma_researcher import research_all_diplomas

        model = getattr(args, "model", None) or config.llm.primary_model

        def llm_fn(prompt: str) -> str:
            return _call_llm(prompt, model=model)

        # Show diplomas from profile before starting
        row = connection.execute(
            "SELECT education_entries FROM cv_profile WHERE id = 1;"
        ).fetchone()
        if row and row[0]:
            try:
                entries = json.loads(row[0])
            except (json.JSONDecodeError, TypeError):
                entries = []
        else:
            entries = []

        if not entries:
            print(
                "Aucun diplôme ou formation trouvé dans le profil cv_profile.",
                file=sys.stderr,
            )
            return 0

        print(f"Diplômes/formations trouvés ({len(entries)}) :")
        for entry in entries:
            if isinstance(entry, dict):
                degree = entry.get("degree", "?")
                institution = entry.get("institution", "?")
                year = entry.get("year", "?")
                print(f"  • {degree} — {institution} ({year})")

        print("\nRecherche web en cours…")
        report = research_all_diplomas(connection, llm_fn)

        print(f"\n--- Rapport de recherche ---")
        print(f"Diplômes traités   : {report.diplomas_processed}")
        print(f"Compétences ajoutées : {report.skills_added}")
        print(f"Sources crawlées   : {len(report.sources)}")

        for sr in report.sources:
            if sr.skills_found:
                print(f"\n  {sr.url}")
                for sk in sr.skills_found[:10]:
                    print(f"    - {sk}")
                if len(sr.skills_found) > 10:
                    print(f"    … et {len(sr.skills_found) - 10} autres")

        if report.warnings:
            print("\nAvertissements :")
            for w in report.warnings:
                print(f"  ⚠ {w}", file=sys.stderr)

        return 0

    except Exception as exc:
        print(f"Erreur lors de la recherche : {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()


def _call_llm(prompt: str, *, model: str) -> str:
    from app.llm.ollama_client import generate

    return generate(prompt, model=model, temperature=0.3)
