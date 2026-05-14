"""CLI handler for the interactive skills enrichment dialogue (EVO-0074)."""

from __future__ import annotations

import sys

from app.config import load_config
from app.db import bootstrap_from_config, connect_database


def handle_profile_enrich_skills(args) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        from app.profile.skills_dialogue import run_skills_session

        max_q = getattr(args, "max_questions", 10)
        model = getattr(args, "model", None) or config.llm.primary_model

        def llm_fn(prompt: str) -> str:
            return _call_llm(prompt, model=model)

        run_skills_session(connection, llm_fn, max_questions=max_q)
        return 0
    except KeyboardInterrupt:
        print("\nSession interrompue par l'utilisateur.", file=sys.stderr)
        return 0
    except Exception as exc:
        print(f"Erreur lors de la session : {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()


def _call_llm(prompt: str, *, model: str) -> str:
    from app.llm.ollama_client import generate

    return generate(prompt, model=model, temperature=0.3)
