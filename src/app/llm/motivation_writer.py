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
    """Build a rich candidate profile narrative for the LLM prompt.

    Structured to give the LLM everything it needs to write a genuinely
    personalized letter: identity, stack, achievements, trajectory.
    """
    md = user_data.get("llm_ready_markdown", "")
    if md:
        return md

    profile = user_data.get("profile", {})
    account = user_data.get("account", {})

    parts: list[str] = []

    # Identity
    name = account.get("display_name") or profile.get("name", "")
    if name:
        parts.append(f"Candidat : {name}")

    yoe = profile.get("years_experience")
    titles = profile.get("target_titles") or profile.get("job_titles", "")
    bio = profile.get("bio", "")
    if bio:
        parts.append(f"Profil synthétique : {bio}")
    elif titles:
        yoe_str = f"{yoe} ans d'expérience" if yoe else ""
        parts.append(f"Profil : {titles}{(' — ' + yoe_str) if yoe_str else ''}")

    # Skills — sorted, most relevant first
    skills = profile.get("skills", []) or profile.get("core_skills", [])
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]
    if skills:
        parts.append(f"Stack technique : {', '.join(skills[:20])}")

    # Location / availability
    city = account.get("preferred_city") or profile.get("location", "")
    contracts = account.get("preferred_contracts") or profile.get("contract_type", "")
    remote = profile.get("remote_level", "")
    avail_parts = []
    if city:
        avail_parts.append(city)
    if contracts:
        avail_parts.append(contracts)
    if remote:
        avail_parts.append(f"remote: {remote}")
    if avail_parts:
        parts.append(f"Disponibilité : {' · '.join(avail_parts)}")

    # Experiences — full detail for LLM to extract achievements
    parts.append("")
    parts.append("=== EXPÉRIENCES PROFESSIONNELLES ===")
    exps = profile.get("cv_experiences", []) or profile.get("experiences", [])
    for exp in exps[:5]:  # top 5 most recent
        role = exp.get("role") or exp.get("title", "?")
        company = exp.get("company", "?")
        start = exp.get("start_date") or exp.get("start", "?")
        end = exp.get("end_date") or exp.get("end", "présent")
        desc = str(exp.get("description", ""))[:400]
        achievements = exp.get("achievements", [])
        entry = f"• {role} @ {company} ({start} → {end})"
        if desc:
            entry += f"\n  {desc}"
        if achievements:
            for ach in achievements[:3]:
                entry += f"\n  → {ach}"
        parts.append(entry)

    # Education
    edu_list = profile.get("cv_education", []) or profile.get("education_entries", [])
    if edu_list:
        parts.append("")
        parts.append("=== FORMATION ===")
        for edu in edu_list[:3]:
            degree = edu.get("degree", "?")
            institution = edu.get("institution", "?")
            year = edu.get("year", "")
            parts.append(f"• {degree} — {institution}{(' (' + str(year) + ')') if year else ''}")

    # Key projects
    projects = profile.get("cv_projects", []) or profile.get("projects", [])
    if projects:
        parts.append("")
        parts.append("=== PROJETS NOTABLES ===")
        for proj in projects[:3]:
            name_p = proj.get("name", "?")
            desc_p = str(proj.get("description", ""))[:200]
            parts.append(f"• {name_p}: {desc_p}")

    return "\n".join(parts)


def build_company_context(
    company: dict[str, Any],
    intelligence: dict[str, Any] | None = None,
) -> str:
    """Build rich company context for the LLM.

    Includes strategic positioning angle so the LLM can write a hook
    that proves the candidate researched the company.
    """
    name = company.get("name", "N/A")
    parts = [f"Entreprise : {name}"]

    sector = company.get("sector")
    ctype = company.get("company_type")
    city = company.get("headquarters_city")
    meta = " · ".join(filter(None, [sector, ctype, city]))
    if meta:
        parts.append(f"Profil : {meta}")

    angle = company.get("best_positioning_angle") or company.get("secondary_positioning_angle")
    if angle:
        parts.append(f"Angle de positionnement clé : {angle}")

    if intelligence:
        # Most valuable for personalisation: what they do + why relevant
        summary = intelligence.get("summary_long") or intelligence.get("summary_short")
        if summary:
            parts.append(f"Ce que fait l'entreprise : {summary[:400]}")

        products = intelligence.get("products_or_services")
        if products:
            parts.append(f"Produits/Services : {products[:200]}")

        why = intelligence.get("why_relevant_for_user")
        if why:
            parts.append(f"Pertinence pour ce candidat : {why[:300]}")

        tech = intelligence.get("technical_signals")
        if tech:
            parts.append(f"Stack / signaux techniques : {tech[:200]}")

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

SYSTEM_FR = (
    "Tu es un chasseur de têtes senior et expert en recrutement tech avec 20 ans d'expérience. "
    "Tu as placé des centaines de candidats dans des entreprises exigeantes. "
    "Tu sais exactement ce qui fait qu'un recruteur rappelle un candidat en moins de 24h. "
    "Tu rédiges des lettres qui sonnent 100% humaines, jamais générées par IA. "
    "Chaque lettre est unique, chirurgicalement adaptée à l'entreprise et au poste. "
    "Tu ne mets JAMAIS de date, JAMAIS de placeholder entre crochets, JAMAIS de formule creuse. "
    "Tu écris toujours en français."
)

_SYSTEM_EN = (
    "You are a senior headhunter and tech recruitment expert with 20 years of experience. "
    "You have placed hundreds of candidates at top companies. "
    "You know exactly what makes a recruiter call back within 24 hours. "
    "You write letters that sound 100% human, never AI-generated. "
    "Every letter is unique, surgically tailored to the company and role. "
    "You NEVER include dates, placeholders in brackets, or empty phrases. "
    "You always write in English."
)

# Keep legacy alias for backward compatibility
_SYSTEM_FR = SYSTEM_FR

_LETTER_PROMPT_FR = """\
Tu dois rédiger une lettre de motivation qui obtient un entretien. Pas une lettre générique — une lettre qui fait que le recruteur pose tout ce qu'il fait et décroche son téléphone.

## Profil du candidat
{user_context}

## Entreprise ciblée
{company_context}

{opening_section}

## Ta mission

Rédige une lettre en 3 paragraphes maximum (250-320 mots), structure obligatoire :

**§1 — Accroche chirurgicale (3-4 phrases)**
Commence par quelque chose de spécifique à CETTE entreprise : un projet récent, leur technologie, leur positionnement marché, un défi qu'ils ont publiquement. Pas "Je suis très intéressé par votre entreprise". Prouve que tu les connais vraiment. Pose le lien direct avec TA valeur unique.

**§2 — Preuve par les faits (4-5 phrases)**
2-3 réalisations concrètes avec chiffres et impact mesurable. Format : situation → action → résultat chiffré. Choisis uniquement ce qui est directement pertinent pour CE poste. Montre ce que l'entreprise gagne concrètement à te recruter.

**§3 — Projection et closing (2-3 phrases)**
Une phrase sur comment tu t'inscris dans leur trajectoire future. Appel à l'action direct et confiant. Pas de "En espérant que ma candidature retiendra votre attention".

## Règles absolues
- JAMAIS de date, JAMAIS de [Placeholder], JAMAIS de formule creuse
- JAMAIS "passionné par", "dynamique", "rigoureux" sans preuve concrète derrière
- JAMAIS de répétition mot pour mot du CV — la lettre apporte ce que le CV ne dit pas
- Sonne comme un humain qui sait ce qu'il vaut, pas comme un candidat qui supplie
- Les mots-clés du poste doivent apparaître naturellement (pour passer les ATS)
- Commence directement par "Madame, Monsieur," — aucun en-tête d'adresse"""

_LETTER_PROMPT_EN = """\
Write a cover letter that gets an interview. Not a generic letter — one that makes the recruiter stop everything and pick up the phone.

## Candidate profile
{user_context}

## Target company
{company_context}

{opening_section}

## Your mission

Write a letter in 3 paragraphs maximum (250-320 words), mandatory structure:

**§1 — Surgical hook (3-4 sentences)**
Start with something specific to THIS company: a recent project, their technology stack, their market positioning, a public challenge they face. Not "I am very interested in your company." Prove you know them. Immediately link to YOUR unique value.

**§2 — Evidence (4-5 sentences)**
2-3 concrete achievements with numbers and measurable impact. Format: situation → action → quantified result. Only pick what is directly relevant to THIS role. Show what the company gains by hiring you.

**§3 — Projection and closing (2-3 sentences)**
One sentence on how you fit into their future trajectory. Direct, confident call to action. Not "I hope my application will receive your favorable consideration."

## Absolute rules
- NEVER include a date, [Placeholder], or hollow phrases
- NEVER "passionate about", "dynamic", "rigorous" without concrete proof
- NEVER repeat the CV word for word — the letter says what the CV doesn't
- Sound like someone who knows their worth, not a candidate begging
- Job posting keywords must appear naturally (to pass ATS filters)
- Start directly with "Dear Hiring Manager," — no address header"""

_EMAIL_PROMPT_FR = """\
Rédige l'email qui va décrocher un entretien. Pas un email poli qu'on archive sans lire — un email qui arrête le recruteur en plein scroll.

## Profil du candidat
{user_context}

## Entreprise ciblée
{company_context}

{opening_section}

## Structure obligatoire

**Objet** (8 mots max) : accrocheur, spécifique, donne envie d'ouvrir. Pas "[Prénom Nom] — Candidature [Poste]". Quelque chose qui intrigue ou annonce une valeur précise.

**Corps** (6-8 lignes maximum, rien de plus) :
- Ligne 1 : une seule phrase d'ouverture percutante — une réalisation chiffrée OU une observation précise sur l'entreprise
- Lignes 2-4 : 2 faits concrets sur le candidat en lien direct avec le besoin de l'entreprise
- Ligne 5-6 : une phrase sur ce que le candidat peut apporter spécifiquement à leur situation actuelle
- Ligne 7-8 : clôture directe et confiante ("Je serais disponible pour un échange de 20 minutes cette semaine.")

## Règles absolues
- JAMAIS de date, JAMAIS de [Placeholder]
- JAMAIS "Je me permets de vous contacter", "Je vous soumets ma candidature", "En espérant"
- L'email doit sonner comme écrit par un humain pressé et sûr de lui, pas par quelqu'un qui postule à 50 boîtes
- Format final : commence par "Objet: " sur une ligne, ligne vide, puis le corps

Commence par "Objet: " — rien d'autre avant."""

_EMAIL_PROMPT_EN = """\
Write the email that gets an interview. Not a polite email that gets archived unread — one that stops the recruiter mid-scroll.

## Candidate profile
{user_context}

## Target company
{company_context}

{opening_section}

## Mandatory structure

**Subject line** (8 words max): compelling, specific, makes you want to open it. Not "[First Last] — Application [Role]". Something that intrigues or announces precise value.

**Body** (6-8 lines maximum, no more):
- Line 1: one punchy opening sentence — a quantified achievement OR a precise observation about the company
- Lines 2-4: 2 concrete facts about the candidate directly tied to the company's need
- Lines 5-6: one sentence on what the candidate can specifically bring to their current situation
- Lines 7-8: direct, confident close ("I'm available for a 20-minute call this week.")

## Absolute rules
- NEVER include a date, [Placeholder]
- NEVER "I am writing to apply", "Please find attached", "Hoping to hear from you"
- Must sound written by a busy, confident human — not someone blasting 50 applications
- Final format: start with "Subject: " on one line, blank line, then the body

Start with "Subject: " — nothing else before that."""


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
) -> dict[str, Any]:
    """Generate motivation letters for all pending targets.

    Skips targets that already have an output file (idempotent).

    *on_progress*, when provided, is called as
    ``on_progress(current, total, company_name, status)`` after each
    target is processed (status is ``"ok"`` or ``"error"``) and once at
    the start with ``on_progress(0, total, "", "start")``.
    """
    try:
        user_data = load_user_data(user_data_dir)
    except FileNotFoundError:
        return {"status": "skipped", "reason": "no user data found"}

    user_context = build_user_context(user_data)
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
        company_ctx = build_company_context(
            target["company"], target.get("intelligence"),
        )
        opening_ctx = (
            build_opening_context(target["opening"])
            if target["opening"]
            else None
        )

        lang = detect_language(target["company"], target.get("opening"))

        try:
            letter = generate_cover_letter(
                user_context, company_ctx, opening_ctx,
                lang=lang, model=model, base_url=base_url,
            )
            email = generate_application_email(
                user_context, company_ctx, opening_ctx,
                lang=lang, model=model, base_url=base_url,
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
