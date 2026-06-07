"""FastJobCrawler-native application-materials skill-pack engine (INIT-0154-F).

Generates structured CV/cover-letter plans from a candidate profile, a job
offer, and a list of evidence items, under one of several internal "skill
packs" (see :mod:`app.application_materials.skill_packs`). Every claim is
audited against evidence before it is allowed into a final document — see
:mod:`app.application_materials.claim_audit`.

Entry points for future UI/API/CLI surfaces:

* :func:`app.application_materials.ab_evaluation.generate_application_materials`
* :func:`app.application_materials.ab_evaluation.compare_application_materials_runs`

This engine is provider-neutral: it makes no real LLM/network calls and does
not depend on any external skill-pack runtime. DOCX/PDF/LaTeX export is out
of scope for this slice.
"""

from __future__ import annotations

from app.application_materials.ab_evaluation import (
    compare_application_materials_runs,
    generate_application_materials,
)

__all__ = [
    "compare_application_materials_runs",
    "generate_application_materials",
]
