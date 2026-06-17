"""Generate personalized motivation letters and application emails using local LLM.

For each candidate application (targeted opening or spontaneous), produces a
Markdown file containing both a formal cover letter and a shorter application
email, ready to copy-paste and send.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# User-data loading
# ---------------------------------------------------------------------------

def load_user_data(user_data_dir: Path) -> dict[str, Any]:
    """Load the newest ``*.json`` file from *user_data_dir*."""
    json_files = sorted(
        user_data_dir.glob("*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not json_files:
        raise FileNotFoundError(f"No JSON files found in {user_data_dir}")
    with open(json_files[0], "r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Context builders
# ---------------------------------------------------------------------------

def _sanitize_dirname(name: str) -> str:
    """Create a filesystem-safe directory/file name component."""
    safe = re.sub(r"[^\w\s-]", "", name.lower())
    safe = re.sub(r"[\s]+", "_", safe.strip())
    return safe[:80] or "unknown"


def build_user_context(user_data: dict[str, Any]) -> str:
    """Build a concise user profile text block for the LLM prompt."""
    md = user_data.get("llm_ready_markdown", "")
    if md:
        return md

    profile = user_data.get("profile", {})
    account = user_data.get("account", {})
    parts = [
        f"Nom: {account.get('display_name', 'N/A')}",
        f"Bio: {profile.get('bio', 'N/A')}",
        f"Compétences: {', '.join(profile.get('skills', []))}",
        f"Titres ciblés: {profile.get('target_titles', 'N/A')}",
        f"Années d'expérience: {profile.get('years_experience', 'N/A')}",
        f"Ville préférée: {account.get('preferred_city', 'N/A')}",
        f"Contrat préféré: {account.get('preferred_contracts', 'N/A')}",
    ]
    for exp in profile.get("cv_experiences", []):
        desc = str(exp.get("description", ""))[:200]
        parts.append(
            f"Expérience: {exp.get('role', '?')} chez {exp.get('company', '?')}"
            f" ({exp.get('start_date', '?')}-{exp.get('end_date', '?')}): {desc}"
        )
    for edu in profile.get("cv_education", []):
        parts.append(
            f"Formation: {edu.get('degree', '?')}"
            f" à {edu.get('institution', '?')} ({edu.get('year', '?')})"
        )
    for proj in profile.get("cv_projects", []):
        desc = str(proj.get("description", ""))[:150]
        parts.append(f"Projet: {proj.get('name', '?')}: {desc}")
    return "\n".join(parts)


def build_company_context(
    company: dict[str, Any],
    intelligence: dict[str, Any] | None = None,
) -> str:
    """Build company context from DB fields + optional intelligence."""
    parts = [f"Entreprise: {company.get('name', 'N/A')}"]
    for key, label in (
        ("sector", "Secteur"),
        ("company_type", "Type"),
        ("headquarters_city", "Siège"),
        ("careers_url", "Page carrières"),
        ("best_positioning_angle", "Meilleur angle de positionnement"),
    ):
        val = company.get(key)
        if val:
            parts.append(f"{label}: {val}")

    if intelligence:
        for key, label in (
            ("summary_short", "Résumé"),
            ("summary_long", "Description"),
            ("products_or_services", "Produits/Services"),
            ("technical_signals", "Signaux techniques"),
            ("ai_signals", "Signaux IA"),
            ("why_relevant_for_user", "Pourquoi pertinent"),
        ):
            val = intelligence.get(key)
            if val:
                parts.append(f"{label}: {val}")
    return "\n".join(parts)


def build_opening_context(opening: dict[str, Any]) -> str:
    """Build opening context from DB fields."""
    parts = [f"Titre du poste: {opening.get('raw_title', 'N/A')}"]
    for key, label in (
        ("normalized_title", "Titre normalisé"),
        ("raw_location", "Localisation"),
        ("remote_type", "Remote"),
        ("contract_type", "Contrat"),
        ("salary_raw", "Salaire"),
        ("posting_url", "URL"),
        ("relevance_reasons", "Raisons de pertinence"),
    ):
        val = opening.get(key)
        if val:
            parts.append(f"{label}: {val}")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Language detection
# ---------------------------------------------------------------------------

_FRANCE_MARKERS = {
    "france", "paris", "lyon", "marseille", "toulouse", "bordeaux",
    "nantes", "strasbourg", "lille", "nice", "montpellier", "rennes",
    "grenoble", "aix-en-provence", "saint-etienne", "clermont-ferrand",
    "toulon", "dijon", "angers", "le mans", "reims", "brest",
    "rouen", "metz", "orléans", "mulhouse", "caen", "perpignan",
    "nancy", "avignon", "poitiers", "la rochelle", "pau", "bayonne",
    "île-de-france", "ile-de-france", "occitanie", "nouvelle-aquitaine",
    "auvergne-rhône-alpes", "hauts-de-france", "bretagne", "normandie",
    "grand est", "pays de la loire", "provence-alpes-côte d'azur",
    "centre-val de loire", "bourgogne-franche-comté", "corse",
}


def detect_language(
    company: dict[str, Any],
    opening: dict[str, Any] | None = None,
) -> str:
    """Return ``'fr'`` for France-based targets, ``'en'`` otherwise."""
    texts: list[str] = []
    hq = company.get("headquarters_city") or ""
    if hq:
        texts.append(hq)
    if opening:
        loc = opening.get("raw_location") or ""
        if loc:
            texts.append(loc)
    blob = " ".join(texts).lower()
    for marker in _FRANCE_MARKERS:
        if marker in blob:
            return "fr"
    return "en"


# ---------------------------------------------------------------------------
# LLM prompt templates
# ---------------------------------------------------------------------------

_SYSTEM_FR = (
    "Tu es un expert en rédaction de lettres de motivation professionnelles. "
    "Tu rédiges des lettres percutantes, personnalisées et authentiques qui font "
    "la différence, quel que soit le secteur ou le poste visé. Tu ne mets jamais "
    "de date dans les lettres. Tu écris toujours en français."
)

_SYSTEM_EN = (
    "You are an expert cover-letter writer for professional job applications. "
    "You write compelling, personalized and authentic letters that make a "
    "difference, regardless of sector or role. You never include dates in letters. "
    "You always write in English."
)

_LETTER_PROMPT_FR = """\
Rédige une lettre de motivation exceptionnelle pour la candidature suivante.

## Profil du candidat
{user_context}

## Entreprise ciblée
{company_context}

{opening_section}

## Consignes
- La lettre doit être percutante, personnalisée et montrer une vraie compréhension de l'entreprise
- Mets en valeur les compétences et projets les plus pertinents pour CE poste / CETTE entreprise
- Établis un lien naturel entre le parcours du candidat et les besoins de l'entreprise
- Sois authentique et enthousiaste mais professionnel
- Ne mets AUCUNE date, AUCUN placeholder entre crochets
- Écris en français
- Format: lettre de motivation formelle, prête à être envoyée
- Commence directement par "Madame, Monsieur," sans en-tête d'adresse"""

_LETTER_PROMPT_EN = """\
Write an outstanding cover letter for the following application.

## Candidate profile
{user_context}

## Target company
{company_context}

{opening_section}

## Instructions
- The letter must be compelling, personalized, and show genuine understanding of the company
- Highlight the skills and projects most relevant to THIS position / THIS company
- Draw a natural link between the candidate's background and the company's needs
- Be authentic and enthusiastic yet professional
- Do NOT include any date, any placeholder in brackets
- Write in English
- Format: formal cover letter, ready to send
- Start directly with "Dear Hiring Manager," without address header"""

_EMAIL_PROMPT_FR = """\
Rédige un email de candidature court et percutant pour accompagner l'envoi d'un CV.

## Profil du candidat
{user_context}

## Entreprise ciblée
{company_context}

{opening_section}

## Consignes
- L'email doit être court (10-15 lignes max), direct et captivant
- Accroche percutante dès la première phrase
- Mentionne 2-3 points forts clés du candidat en lien avec l'entreprise/le poste
- Termine par un appel à l'action clair (proposition d'entretien)
- Ne mets AUCUNE date, AUCUN placeholder entre crochets
- Écris en français
- Format: email prêt à envoyer avec objet et corps
- Commence par "Objet: " puis saute une ligne et écris le corps de l'email"""

_EMAIL_PROMPT_EN = """\
Write a short, punchy application email to accompany a CV submission.

## Candidate profile
{user_context}

## Target company
{company_context}

{opening_section}

## Instructions
- The email must be short (10-15 lines max), direct and captivating
- Punchy hook right from the first sentence
- Mention 2-3 key strengths of the candidate relevant to the company/position
- End with a clear call to action (suggest an interview)
- Do NOT include any date, any placeholder in brackets
- Write in English
- Format: ready-to-send email with subject line and body
- Start with "Subject: " then skip a line and write the body"""


def _strip_thinking(text: str) -> str:
    """Remove ``<think>…</think>`` blocks emitted by reasoning models."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def _opening_section(opening_context: str | None, lang: str = "fr") -> str:
    if opening_context:
        heading = "Offre d'emploi" if lang == "fr" else "Job opening"
        return f"## {heading}\n{opening_context}"
    if lang == "fr":
        return (
            "## Type de candidature\n"
            "Candidature spontanée (l'entreprise n'a pas d'offre publiée correspondante)"
        )
    return (
        "## Application type\n"
        "Spontaneous application (no matching published opening found)"
    )


# ---------------------------------------------------------------------------
# Generation helpers
# ---------------------------------------------------------------------------

def generate_cover_letter(
    user_context: str,
    company_context: str,
    opening_context: str | None = None,
    *,
    lang: str = "fr",
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
) -> str:
    """Generate a formal cover letter via local Ollama (fr or en)."""
    from app.llm.ollama_client import generate

    template = _LETTER_PROMPT_FR if lang == "fr" else _LETTER_PROMPT_EN
    system = _SYSTEM_FR if lang == "fr" else _SYSTEM_EN
    prompt = template.format(
        user_context=user_context,
        company_context=company_context,
        opening_section=_opening_section(opening_context, lang=lang),
    )
    raw = generate(prompt, model=model, system=system, base_url=base_url, temperature=0.7)
    return _strip_thinking(raw)


def generate_application_email(
    user_context: str,
    company_context: str,
    opening_context: str | None = None,
    *,
    lang: str = "fr",
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
) -> str:
    """Generate a short, punchy application email via local Ollama (fr or en)."""
    from app.llm.ollama_client import generate

    template = _EMAIL_PROMPT_FR if lang == "fr" else _EMAIL_PROMPT_EN
    system = _SYSTEM_FR if lang == "fr" else _SYSTEM_EN
    prompt = template.format(
        user_context=user_context,
        company_context=company_context,
        opening_section=_opening_section(opening_context, lang=lang),
    )
    raw = generate(prompt, model=model, system=system, base_url=base_url, temperature=0.7)
    return _strip_thinking(raw)


# ---------------------------------------------------------------------------
# Target querying
# ---------------------------------------------------------------------------

def query_targets(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """Return all targets needing a motivation letter.

    Two categories:
    1. Job openings with ``relevance_score > 0`` (targeted applications).
    2. Companies with a ``careers_url`` but **no** relevant openings
       (spontaneous applications).

    Each dict has keys: ``company``, ``opening`` (or *None*),
    ``intelligence`` (or *None*), ``output_dir``, ``output_file``.
    """
    targets: list[dict[str, Any]] = []

    # --- 1. Targeted openings ---
    rows = connection.execute(
        """
        SELECT
            jo.id, jo.raw_title, jo.normalized_title, jo.raw_location,
            jo.remote_type, jo.contract_type, jo.salary_raw,
            jo.posting_url, jo.relevance_score, jo.relevance_reasons,
            c.id, c.name, c.sector, c.company_type, c.headquarters_city,
            c.careers_url, c.best_positioning_angle,
            ci.summary_short, ci.summary_long, ci.products_or_services,
            ci.technical_signals, ci.ai_signals, ci.why_relevant_for_user
        FROM job_openings jo
        JOIN companies c ON c.id = jo.company_id
        LEFT JOIN company_intelligence ci ON ci.company_id = c.id
        WHERE jo.relevance_score > 0
        ORDER BY jo.relevance_score DESC
        """,
    ).fetchall()

    for row in rows:
        company = {
            "id": row[10], "name": row[11], "sector": row[12],
            "company_type": row[13], "headquarters_city": row[14],
            "careers_url": row[15], "best_positioning_angle": row[16],
        }
        opening = {
            "id": row[0], "raw_title": row[1], "normalized_title": row[2],
            "raw_location": row[3], "remote_type": row[4],
            "contract_type": row[5], "salary_raw": row[6],
            "posting_url": row[7], "relevance_score": row[8],
            "relevance_reasons": row[9],
        }
        intelligence = None
        if row[17] is not None:
            intelligence = {
                "summary_short": row[17], "summary_long": row[18],
                "products_or_services": row[19], "technical_signals": row[20],
                "ai_signals": row[21], "why_relevant_for_user": row[22],
            }
        targets.append({
            "company": company,
            "opening": opening,
            "intelligence": intelligence,
            "output_dir": _sanitize_dirname(company["name"]),
            "output_file": _sanitize_dirname(opening["raw_title"] or "poste"),
        })

    # --- 2. Spontaneous applications ---
    rows2 = connection.execute(
        """
        SELECT
            c.id, c.name, c.sector, c.company_type, c.headquarters_city,
            c.careers_url, c.best_positioning_angle,
            ci.summary_short, ci.summary_long, ci.products_or_services,
            ci.technical_signals, ci.ai_signals, ci.why_relevant_for_user
        FROM companies c
        LEFT JOIN company_intelligence ci ON ci.company_id = c.id
        WHERE c.careers_url IS NOT NULL AND c.careers_url != ''
        AND NOT EXISTS (
            SELECT 1 FROM job_openings jo
            WHERE jo.company_id = c.id AND jo.relevance_score > 0
        )
        ORDER BY c.name
        """,
    ).fetchall()

    for row in rows2:
        company = {
            "id": row[0], "name": row[1], "sector": row[2],
            "company_type": row[3], "headquarters_city": row[4],
            "careers_url": row[5], "best_positioning_angle": row[6],
        }
        intelligence = None
        if row[7] is not None:
            intelligence = {
                "summary_short": row[7], "summary_long": row[8],
                "products_or_services": row[9], "technical_signals": row[10],
                "ai_signals": row[11], "why_relevant_for_user": row[12],
            }
        targets.append({
            "company": company,
            "opening": None,
            "intelligence": intelligence,
            "output_dir": _sanitize_dirname(company["name"]),
            "output_file": "candidature_spontanee",
        })

    return targets


# ---------------------------------------------------------------------------
# Pipeline orchestrator
# ---------------------------------------------------------------------------

# Callback type for progress reporting
ProgressCallback = Any  # Callable[[int, int, str, str], None] | None


def run_motivation_pipeline(
    connection: sqlite3.Connection,
    user_data_dir: Path,
    output_dir: Path,
    *,
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
    limit: int | None = None,
    dry_run: bool = False,
    on_progress: ProgressCallback = None,
    user_id: int = 1,
) -> dict[str, Any]:
    """Generate motivation letters for all pending targets.

    The legacy file-export pipeline now delegates actual letter generation to
    the DB-backed ``application_materials`` skill-pack engine. The old prompt
    helpers remain importable for compatibility tests, but this product path
    no longer sends cover-letter prompts to Ollama.

    Skips targets that already have an output file (idempotent).

    *on_progress*, when provided, is called as
    ``on_progress(current, total, company_name, status)`` after each
    target is processed (status is ``"ok"`` or ``"error"``) and once at
    the start with ``on_progress(0, total, "", "start")``.
    """
    targets = query_targets(connection)

    # Filter out already-generated
    pending: list[tuple[dict, Path]] = []
    for t in targets:
        out_path = output_dir / t["output_dir"] / (t["output_file"] + ".md")
        if not out_path.exists():
            pending.append((t, out_path))

    if limit is not None and limit > 0:
        pending = pending[:limit]

    if dry_run:
        return {
            "status": "dry_run",
            "total_targets": len(targets),
            "already_generated": len(targets) - len(pending),
            "pending": len(pending),
        }

    if on_progress:
        on_progress(0, len(pending), "", "start")

    generated = 0
    errors = 0

    for idx, (target, out_path) in enumerate(pending, 1):
        company_name = target["company"]["name"]
        lang = detect_language(target["company"], target.get("opening"))
        try:
            from app.applier.letter_engine import generate_and_persist_letter

            if target["opening"]:
                generation = generate_and_persist_letter(
                    connection,
                    opening_id=int(target["opening"]["id"]),
                    model=model,
                    base_url=base_url,
                    user_id=user_id,
                )
            else:
                generation = generate_and_persist_letter(
                    connection,
                    company_id=int(target["company"]["id"]),
                    model=model,
                    base_url=base_url,
                    user_id=user_id,
                )
            letter = str(generation["cover_letter_body"])
            email = _render_application_email_from_letter(
                target,
                lang=lang,
                skill_pack_id=str(generation.get("skill_pack_id") or "combined_v1"),
            )

            if lang == "fr":
                if target["opening"]:
                    title = target["opening"]["raw_title"]
                    header = f"# Candidature — {company_name} — {title}"
                else:
                    header = f"# Candidature spontanée — {company_name}"
                letter_heading = "## Lettre de motivation"
                email_heading = "## Email de candidature"
            else:
                if target["opening"]:
                    title = target["opening"]["raw_title"]
                    header = f"# Application — {company_name} — {title}"
                else:
                    header = f"# Spontaneous Application — {company_name}"
                letter_heading = "## Cover Letter"
                email_heading = "## Application Email"

            content = (
                f"{header}\n\n"
                f"{letter_heading}\n\n{letter}\n\n"
                f"---\n\n"
                f"{email_heading}\n\n{email}\n"
            )

            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(content, encoding="utf-8")

            # Generate PDF alongside Markdown
            try:
                from app.llm.letter_pdf import render_letter_pdf
                render_letter_pdf(content, out_path.with_suffix(".pdf"))
            except Exception:
                pass  # PDF is best-effort; MD is the primary artifact

            generated += 1
            if on_progress:
                on_progress(idx, len(pending), f"{company_name} [{lang.upper()}]", "ok")
        except Exception:
            errors += 1
            if on_progress:
                on_progress(idx, len(pending), f"{company_name} [{lang.upper()}]", "error")

    return {
        "status": "ok",
        "total_targets": len(targets),
        "already_generated": len(targets) - len(pending),
        "generated": generated,
        "errors": errors,
    }


def _render_application_email_from_letter(
    target: dict[str, Any],
    *,
    lang: str,
    skill_pack_id: str,
) -> str:
    company = target["company"].get("name") or "votre entreprise"
    opening = target.get("opening")
    if lang == "en":
        subject = (
            f"Subject: Application - {opening.get('raw_title')}"
            if opening
            else f"Subject: Spontaneous application - {company}"
        )
        body = (
            f"Dear Hiring Manager,\n\n"
            f"Please find my application for {opening.get('raw_title') if opening else company}. "
            f"The attached cover letter was prepared with FastJob's {skill_pack_id} evidence-matching workflow.\n\n"
            "I would be glad to discuss the fit in an interview."
        )
        return f"{subject}\n\n{body}"
    subject = (
        f"Objet: Candidature - {opening.get('raw_title')}"
        if opening
        else f"Objet: Candidature spontanée - {company}"
    )
    body = (
        "Madame, Monsieur,\n\n"
        f"Je vous transmets ma candidature pour {opening.get('raw_title') if opening else company}. "
        f"La lettre jointe a été préparée avec le workflow d'analyse de preuves {skill_pack_id} de FastJob.\n\n"
        "Je serais disponible pour échanger sur l'adéquation avec vos besoins."
    )
    return f"{subject}\n\n{body}"
