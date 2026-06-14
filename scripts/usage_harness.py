"""Synthetic user-journey harness for the token-usage business model.

Runs the CV-import extraction journey over real resumes from the local
``data/cv_dataset`` collection, under synthetic test accounts, so that the
``llm_usage`` ledger fills with realistic per-user token costs — clearly
separated from human-tester traffic by ``account_kind = 'synthetic'``.

Usage (from repo root, with the editable env installed):

    PYTHONPATH=src python scripts/usage_harness.py --count 5 \
        --model fastjobcrawler-qwen36:latest

It writes a fresh throwaway SQLite DB under .tmp/ and prints a usage summary.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = REPO_ROOT / "tests" / "fixtures" / "cv_import"
MAX_CV_CHARS = 5000

# Built-in representative CV texts (diverse roles/lengths) so the harness can
# run many real journeys without depending on OCR. The large bundled dataset
# (data/cv_dataset) is image-only and would need an OCR pass to be usable.
_BUILTIN_CVS: list[tuple[str, str]] = [
    (
        "backend-python",
        "Sarah Martin\nIngénieure backend Python — Lyon / Remote\n"
        "sarah.martin@example.com — 06 12 34 56 78\n\n"
        "Expérience:\n- 2021-2024 Senior Backend Engineer, Acme SaaS: API FastAPI, "
        "PostgreSQL, Docker, AWS, CI/CD. Réduit la latence de 40%.\n"
        "- 2018-2021 Backend Developer, DataCorp: Django, Celery, Redis.\n\n"
        "Compétences: Python, FastAPI, Django, SQL, Docker, Kubernetes, AWS, Git.\n"
        "Formation: Master Informatique, INSA Lyon, 2018.\nLangues: Français, Anglais.",
    ),
    (
        "data-scientist",
        "Karim Benali\nData Scientist — Paris\nkarim.benali@example.com\n\n"
        "5 ans d'expérience en machine learning et NLP. Mise en production de "
        "modèles de scoring et de recommandation.\n"
        "Expériences: Lead DS chez FinTechX (2020-2024), DS chez RetailY (2019-2020).\n"
        "Compétences: Python, PyTorch, scikit-learn, pandas, SQL, MLflow, Spark.\n"
        "Formation: Master Data Science, Université Paris-Saclay.",
    ),
    (
        "product-manager",
        "Élise Dubois\nProduct Manager — Bordeaux / Hybride\n"
        "elise.dubois@example.com\n\nProduct Manager B2B SaaS, 6 ans. "
        "Discovery, roadmap, delivery agile, analyse de données produit.\n"
        "Expériences: Senior PM chez CloudTools (2021-2024), PM chez StartupZ (2018-2021).\n"
        "Compétences: roadmapping, analytics, SQL, Figma, A/B testing, Scrum.\n"
        "Formation: École de commerce, EDHEC.",
    ),
    (
        "devops",
        "Thomas Leroy\nIngénieur DevOps / SRE — Toulouse\n"
        "thomas.leroy@example.com\n\nAutomatisation d'infrastructure, "
        "observabilité, fiabilité. 7 ans d'expérience.\n"
        "Compétences: Terraform, Kubernetes, AWS, GCP, Prometheus, Grafana, "
        "GitLab CI, Python, Bash, Ansible.\n"
        "Expériences: SRE chez ScaleCo (2020-2024), DevOps chez WebAgency (2017-2020).",
    ),
    (
        "frontend",
        "Léa Moreau\nDéveloppeuse Frontend — Nantes / Remote\n"
        "lea.moreau@example.com\n\nSpécialiste React/TypeScript, design systems, "
        "accessibilité. 4 ans d'expérience.\n"
        "Compétences: React, TypeScript, Next.js, CSS, Jest, Figma, Vite.\n"
        "Expériences: Frontend chez MediaCorp (2022-2024), Junior Frontend chez "
        "AgencyWeb (2020-2022).\nFormation: Licence Informatique, Nantes.",
    ),
    (
        "fullstack-junior",
        "Yanis Caron\nDéveloppeur Fullstack junior — Lille\n"
        "yanis.caron@example.com\n\nJeune diplômé, stage de 6 mois en startup. "
        "Motivé, curieux.\nCompétences: JavaScript, Node.js, React, MongoDB, Git.\n"
        "Formation: Bachelor développement web, 2024.\nProjets: une app de gestion "
        "de tâches, un clone d'e-commerce.",
    ),
]


def _iter_cv_texts(limit: int) -> list[tuple[str, str, str]]:
    """Return up to ``limit`` (label, category, text) journeys from real text
    CVs: the bundled text fixtures first, then the built-in profiles, cycling."""
    sources: list[tuple[str, str, str]] = []

    # Text-bearing fixture PDFs (the image dataset yields no text without OCR).
    from app.profile.cv_importer import convert_cv_to_markdown

    if FIXTURE_ROOT.exists():
        for pdf in sorted(FIXTURE_ROOT.rglob("*.pdf")):
            try:
                text = convert_cv_to_markdown(pdf)
            except Exception:
                continue
            if text and text.strip():
                sources.append((pdf.stem, "fixture", text[:MAX_CV_CHARS]))

    for label, text in _BUILTIN_CVS:
        sources.append((label, "builtin", text))

    if not sources:
        return []
    # Cycle through the sources to reach the requested count.
    out: list[tuple[str, str, str]] = []
    i = 0
    while len(out) < limit:
        out.append(sources[i % len(sources)])
        i += 1
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Token-usage synthetic harness")
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--model", default="fastjobcrawler-qwen36:latest")
    parser.add_argument("--category", default=None)
    parser.add_argument(
        "--db",
        default=str(REPO_ROOT / ".tmp" / "usage_harness.db"),
    )
    args = parser.parse_args(argv)

    from app.db.bootstrap import _migrate_add_columns, load_schema_sql
    from app.db.persistence.users import create_user
    from app.llm import ollama_client
    from app.profile.cv_importer import extract_profile_fields
    from app.usage.context import reset_current_user_id, set_current_user_id
    from app.usage.ledger import summarize_usage
    from app.usage.recorder import install_db_usage_recorder

    db_path = Path(args.db)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    conn.executescript(load_schema_sql())
    _migrate_add_columns(conn)
    conn.commit()

    install_db_usage_recorder(db_path)

    def llm_fn(prompt: str) -> str:
        return ollama_client.generate(prompt, model=args.model, temperature=0.3)

    cvs = _iter_cv_texts(args.count)
    if not cvs:
        print("No text CV sources available", file=sys.stderr)
        return 1

    print(f"Running {len(cvs)} synthetic CV-import journeys with model {args.model}...")
    per_cv = []
    for i, (label, category, text) in enumerate(cvs, start=1):
        user = create_user(
            conn,
            email=f"synthetic+{i}@harness.test",
            display_name=f"Synthetic Candidate {i}",
            account_kind="synthetic",
        )
        conn.commit()

        before = conn.execute(
            "SELECT COALESCE(SUM(total_tokens),0) FROM llm_usage WHERE user_id=?;",
            (user.id,),
        ).fetchone()[0]
        start = time.time()
        set_current_user_id(user.id)
        try:
            extract_profile_fields(text, llm_fn)
        except Exception as exc:  # journey may produce junk JSON; tokens still count
            print(f"  [{i}] extraction note: {exc}", file=sys.stderr)
        finally:
            reset_current_user_id()
        elapsed = time.time() - start

        after = conn.execute(
            "SELECT COALESCE(SUM(total_tokens),0) FROM llm_usage WHERE user_id=?;",
            (user.id,),
        ).fetchone()[0]
        used = int(after) - int(before)
        per_cv.append({"cv": label, "source": category, "tokens": used, "seconds": round(elapsed, 1)})
        print(f"  [{i}] {category}/{label}: {used} tokens in {elapsed:.1f}s")

    summary = summarize_usage(conn, scope="synthetic")
    conn.close()

    print("\n=== SYNTHETIC USAGE SUMMARY ===")
    print(json.dumps({"per_cv": per_cv, "summary": summary}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
