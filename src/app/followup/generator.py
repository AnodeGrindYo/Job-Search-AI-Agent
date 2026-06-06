"""Follow-up message generator — EVO-0027-C.

Generates a personalised relance (follow-up) message for a given application
using the local Qwen3.5 LLM via Ollama.  The ``generate_fn`` parameter is
injectable for tests.

Architecture notes
------------------
* Stateless — takes application context as plain arguments.
* Returns a ``FollowupMessage`` dataclass; persistence is left to the caller.
* Prompt is in French by default; language should come from the active profile or company context.
* LLM calls are delegated to :func:`app.llm.ollama_client.generate` by default.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

_DEFAULT_MODEL = "qwen3:8b"
_MAX_PROMPT_CHARS = 4000

# System instruction for the LLM
_SYSTEM_PROMPT = (
    "Tu es un assistant expert en prospection d'emploi. "
    "Tu rédigés des messages de relance professionnels, concis et chaleureux, "
    "en français, dans un style adapté au marché de l'emploi."
)


@dataclass(frozen=True, slots=True)
class FollowupMessage:
    """Result of a follow-up message generation."""

    subject: str
    body: str


def _build_followup_prompt(
    *,
    company_name: str,
    job_title: str | None = None,
    applied_at: str | None = None,
    followup_count: int = 0,
    original_message_snippet: str | None = None,
    sender_role: str | None = None,
    sender_location: str | None = None,
) -> str:
    """Build the LLM prompt for a follow-up relance message.

    ``followup_count`` is the number of follow-ups *already sent* (0 for the
    first one, 1 for the second).

    ``sender_role`` and ``sender_location`` should come from the active
    TargetProfile.  When absent the prompt omits role/location assumptions so
    it does not silently encode Toulouse or a tech profession.
    """
    ordinal = "première" if followup_count == 0 else "deuxième"
    job_line = f"pour le poste : {job_title}" if job_title else "pour une opportunité dans leur équipe"
    applied_line = f"envoyée le {applied_at}" if applied_at else "envoyée récemment"
    snippet_line = (
        f"\nExtrait de ma candidature originale :\n{original_message_snippet[:500]}"
        if original_message_snippet
        else ""
    )

    if sender_role and sender_location:
        context_line = f"Je suis {sender_role} et je cherche un emploi ({sender_location})."
    elif sender_role:
        context_line = f"Je suis {sender_role} et je cherche un emploi."
    elif sender_location:
        context_line = f"Je cherche un emploi ({sender_location})."
    else:
        context_line = "Je cherche un emploi."

    return f"""Contexte :
{context_line}
J'ai envoyé une candidature spontanée à l'entreprise "{company_name}" {job_line}, {applied_line}.
Je n'ai pas encore reçu de réponse.
Je dois rédiger ma {ordinal} relance.{snippet_line}

Génère un message de relance professionnel et humain en français. Le message doit :
- Être court (3 à 5 phrases maximum pour le corps)
- Rappeler brièvement la candidature initiale
- Exprimer un intérêt sincère et non insistant
- Proposer d'échanger rapidement
- Se terminer par une formule de politesse adaptée

Réponds avec exactement ce format (deux sections séparées) :
SUJET: <objet de l'email en une ligne>
CORPS:
<corps du message>"""


def _parse_followup_response(raw: str) -> FollowupMessage:
    """Parse the LLM response into a FollowupMessage.

    Expected format::

        SUJET: Re: Candidature développeur — Relance
        CORPS:
        Bonjour, ...

    Falls back gracefully if the format is unexpected.
    """
    # Strip <think> tags (Qwen3 extended thinking)
    cleaned = raw.strip()
    if "<think>" in cleaned:
        idx = cleaned.rfind("</think>")
        if idx != -1:
            cleaned = cleaned[idx + len("</think>"):].strip()

    subject = ""
    body = ""

    lines = cleaned.splitlines()
    corps_start: int | None = None

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.upper().startswith("SUJET:"):
            subject = stripped[len("SUJET:"):].strip()
        elif stripped.upper().startswith("CORPS:"):
            corps_start = i + 1
            break

    if corps_start is not None:
        body = "\n".join(lines[corps_start:]).strip()

    # Fallback: use the whole text as body if parsing fails
    if not body:
        body = cleaned

    if not subject:
        subject = "Relance de candidature"

    return FollowupMessage(subject=subject, body=body)


def generate_followup_message(
    *,
    company_name: str,
    job_title: str | None = None,
    applied_at: str | None = None,
    followup_count: int = 0,
    original_message_snippet: str | None = None,
    model: str = _DEFAULT_MODEL,
    generate_fn: Callable[..., str] | None = None,
) -> FollowupMessage:
    """Generate a follow-up relance message for a job application.

    Parameters
    ----------
    company_name:
        The name of the company the application was sent to.
    job_title:
        Optional job title or opening title for more context.
    applied_at:
        ISO date string of when the application was submitted (e.g. "2025-01-15").
    followup_count:
        Number of follow-ups already sent.  0 → first relance, 1 → second.
    original_message_snippet:
        Optional excerpt from the original cover letter for LLM context.
    model:
        Ollama model name to use.
    generate_fn:
        Callable with signature ``generate_fn(prompt, *, model, system) -> str``.
        Defaults to :func:`app.llm.ollama_client.generate`.

    Returns
    -------
    FollowupMessage
        Generated subject line and message body.
    """
    if generate_fn is None:
        from app.llm.ollama_client import generate as _generate
        generate_fn = _generate

    prompt = _build_followup_prompt(
        company_name=company_name,
        job_title=job_title,
        applied_at=applied_at,
        followup_count=followup_count,
        original_message_snippet=original_message_snippet,
    )

    raw = generate_fn(prompt, model=model, system=_SYSTEM_PROMPT)
    return _parse_followup_response(raw)
