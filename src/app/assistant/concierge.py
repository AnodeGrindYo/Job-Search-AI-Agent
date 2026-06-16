from __future__ import annotations

import sqlite3
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Literal

from app.auth.session import AuthUser
from app.cv_profile import CVProfileRecord, get_cv_profile
from app.onboarding.wizard import check_automation_gate, get_onboarding_state
from app.qualification.profile import UserProfileRecord, get_profile

AssistantWidgetKind = Literal[
    "links",
    "overview",
    "openings",
    "applications",
    "autopilot",
    "analytics",
]


@dataclass
class AssistantLinkAction:
    to: str
    label: str
    description: str | None = None


@dataclass
class AssistantWidget:
    type: AssistantWidgetKind
    title: str | None = None
    icon: str | None = None
    actions: list[AssistantLinkAction] = field(default_factory=list)


@dataclass
class AssistantReply:
    reply: str
    suggestions: list[str] = field(default_factory=list)
    widgets: list[AssistantWidget] = field(default_factory=list)


@dataclass
class AssistantSnapshot:
    greeting_name: str
    has_cv_profile: bool
    has_profile_preferences: bool
    has_existing_data: bool
    automation_allowed: bool
    onboarding_complete: bool
    missing_steps: list[str]
    missing_consents: list[str]
    applications_total: int
    generated_cv_total: int


READY_SUGGESTIONS = [
    "Mes offres compatibles",
    "Ou en sont mes candidatures ?",
    "Lance l'auto-pilote",
    "Mes statistiques",
]

SETUP_SUGGESTIONS = [
    "Importer mon CV",
    "Construire mon CV",
    "Mon profil",
]


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.lower())
    return "".join(character for character in normalized if unicodedata.category(character) != "Mn")


def _has_cv_content(profile: CVProfileRecord | None) -> bool:
    if profile is None:
        return False
    return any(
        [
            bool((profile.headline or "").strip()),
            bool((profile.summary or "").strip()),
            bool(profile.target_roles),
            bool(profile.core_skills),
            bool(profile.experiences),
            bool(profile.education_entries),
            bool(profile.languages),
            bool(profile.certifications),
            bool(profile.projects),
            bool(profile.guided_answers),
        ]
    )


def _has_profile_content(profile: UserProfileRecord | None) -> bool:
    if profile is None:
        return False
    return any(
        [
            bool((profile.first_name or "").strip()),
            bool((profile.last_name or "").strip()),
            bool((profile.email or "").strip()),
            bool((profile.phone or "").strip()),
            bool((profile.address or "").strip()),
            bool(profile.onsite_zones),
            bool(profile.skills_required),
            bool(profile.skills_nice_to_have),
            bool((profile.portfolio_url or "").strip()),
            bool((profile.linkedin_url or "").strip()),
            bool((profile.github_username or "").strip()),
            profile.remote_level not in (None, "", "any"),
            profile.min_salary is not None,
            profile.max_salary is not None,
        ]
    )


def _count_user_applications(connection: sqlite3.Connection, *, user_id: int) -> int:
    row = connection.execute(
        "SELECT COUNT(*) FROM applications WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    return int(row[0]) if row is not None else 0


def _count_generated_cvs(connection: sqlite3.Connection, *, user_id: int) -> int:
    row = connection.execute(
        "SELECT COUNT(*) FROM cv_documents WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    return int(row[0]) if row is not None else 0


def build_snapshot(connection: sqlite3.Connection, *, user: AuthUser) -> AssistantSnapshot:
    onboarding = get_onboarding_state(connection, user.id)
    gate = check_automation_gate(onboarding)
    profile = get_profile(connection, user_id=user.id)
    cv_profile = get_cv_profile(connection, user_id=user.id)

    greeting_name = (
        ((profile.first_name if profile is not None else "") or "").strip()
        or (user.display_name or "").strip().split(" ")[0]
        or "vous"
    )
    has_cv_profile = _has_cv_content(cv_profile)
    has_profile_preferences = _has_profile_content(profile)
    applications_total = _count_user_applications(connection, user_id=user.id)
    generated_cv_total = _count_generated_cvs(connection, user_id=user.id)
    has_existing_data = any(
        [
            has_cv_profile,
            has_profile_preferences,
            applications_total > 0,
            generated_cv_total > 0,
        ]
    )

    return AssistantSnapshot(
        greeting_name=greeting_name,
        has_cv_profile=has_cv_profile,
        has_profile_preferences=has_profile_preferences,
        has_existing_data=has_existing_data,
        automation_allowed=gate.allowed,
        onboarding_complete=onboarding.is_complete,
        missing_steps=list(gate.missing_steps),
        missing_consents=list(gate.missing_consents),
        applications_total=applications_total,
        generated_cv_total=generated_cv_total,
    )


def _setup_widget() -> AssistantWidget:
    return AssistantWidget(
        type="links",
        title="Demarrer votre dossier",
        icon="cv",
        actions=[
            AssistantLinkAction(
                to="/cv?tab=import",
                label="Importer mon CV",
                description="Deposez un PDF ou DOCX, FastJob construit le profil a partir de votre fichier.",
            ),
            AssistantLinkAction(
                to="/cv?tab=chat",
                label="Construire mon CV avec l'IA",
                description="Si vous n'avez pas encore de fichier, l'agent vous guide directement.",
            ),
        ],
    )


def _resume_widget(snapshot: AssistantSnapshot) -> AssistantWidget:
    actions = []
    if snapshot.has_cv_profile:
        actions.append(
            AssistantLinkAction(
                to="/cv?tab=manual",
                label="Revoir mon CV de reference",
                description="Verifier le contenu de base, l'apercu PDF et les enrichissements.",
            )
        )
    else:
        actions.append(
            AssistantLinkAction(
                to="/cv?tab=import",
                label="Importer mon CV",
                description="Votre dossier existe, mais il manque encore un CV de reference exploitable.",
            )
        )
    actions.append(
        AssistantLinkAction(
            to="/profile",
            label="Verifier mon profil",
            description="Confirmer preferences, contraintes, liens et preuves de competences.",
        )
    )
    if snapshot.automation_allowed:
        actions.append(
            AssistantLinkAction(
                to="/autopilot",
                label="Reprendre l'auto-pilote",
                description="Voir les runs, l'activite en direct et reprendre la mission.",
            )
        )
    else:
        actions.append(
            AssistantLinkAction(
                to="/autopilot",
                label="Voir ce qui bloque l'automatisation",
                description="FastJob vous montre les etapes ou consentements encore manquants.",
            )
        )
    return AssistantWidget(
        type="links",
        title="Reprendre votre dossier",
        icon="assistant",
        actions=actions,
    )


def build_bootstrap_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    if not snapshot.has_existing_data:
        return AssistantReply(
            reply=(
                f"Bonjour {snapshot.greeting_name}. Je prends en charge votre recherche "
                "d'emploi. Pour demarrer correctement, donnez-moi votre CV ou construisez "
                "votre base avec moi. Ensuite je m'occupe du profil, du ciblage et des "
                "candidatures."
            ),
            suggestions=SETUP_SUGGESTIONS,
            widgets=[_setup_widget()],
        )

    blockers = snapshot.missing_steps + snapshot.missing_consents
    blocker_text = ""
    if blockers:
        blocker_text = " Il reste a finaliser: " + ", ".join(blockers[:3]) + "."

    cv_text = ""
    if snapshot.generated_cv_total > 0:
        cv_text = f" Vous avez deja {snapshot.generated_cv_total} CV genere(s)."
    elif snapshot.has_cv_profile:
        cv_text = " Votre CV de reference est deja en place."

    applications_text = ""
    if snapshot.applications_total > 0:
        applications_text = (
            f" Votre dossier contient deja {snapshot.applications_total} candidature(s)."
        )

    return AssistantReply(
        reply=(
            f"Bonjour {snapshot.greeting_name}. J'ai retrouve votre dossier."
            f"{cv_text}{applications_text}{blocker_text} Dites-moi ce que vous voulez "
            "reprendre et je vous montre directement le bon outil."
        ),
        suggestions=READY_SUGGESTIONS if snapshot.has_cv_profile else SETUP_SUGGESTIONS,
        widgets=[_resume_widget(snapshot)],
    )


def _cv_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    if snapshot.has_cv_profile:
        return AssistantReply(
            reply=(
                "Votre CV existe deja. Je vous envoie directement les points utiles : "
                "reference, aperçu PDF et edition."
            ),
            suggestions=["Mon profil", "Mes offres compatibles", "Lance l'auto-pilote"],
            widgets=[
                AssistantWidget(
                    type="links",
                    title="Votre CV",
                    icon="cv",
                    actions=[
                        AssistantLinkAction(
                            to="/cv?tab=manual",
                            label="Mon CV de reference",
                            description="Verifier et corriger la base de travail de FastJob.",
                        ),
                        AssistantLinkAction(
                            to="/cv?tab=documents",
                            label="Mes CV generes",
                            description="Ouvrir les CV adaptes deja produits.",
                        ),
                        AssistantLinkAction(
                            to="/cv?tab=import",
                            label="Remplacer ou reimporter mon CV",
                            description="Si vous voulez repartir d'un nouveau fichier.",
                        ),
                    ],
                )
            ],
        )
    return AssistantReply(
        reply="Je n'ai pas encore de CV exploitable pour vous. Voici les deux vraies options utiles.",
        suggestions=SETUP_SUGGESTIONS,
        widgets=[_setup_widget()],
    )


def _profile_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    return AssistantReply(
        reply=(
            "Voici votre dossier candidat. C'est ici que FastJob reprend vos preferences, "
            "vos liens et les preuves de competences."
        ),
        suggestions=["Mon CV", "Mes offres compatibles", "Lance l'auto-pilote"],
        widgets=[
            AssistantWidget(
                type="links",
                title="Profil et preferences",
                icon="profile",
                actions=[
                    AssistantLinkAction(
                        to="/profile",
                        label="Preferences de recherche",
                        description="Ciblage, remote, salaire, exclusions et liens utiles.",
                    ),
                    AssistantLinkAction(
                        to="/cv?tab=manual",
                        label="Mon CV de reference",
                        description="Le document de base sur lequel FastJob travaille.",
                    ),
                ],
            )
        ],
    )


def _autopilot_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    if snapshot.automation_allowed:
        return AssistantReply(
            reply="Voici la mission agent. Vous pouvez lancer, suivre ou reprendre la recherche depuis cet espace.",
            suggestions=["Mes offres compatibles", "Ou en sont mes candidatures ?", "Mes statistiques"],
            widgets=[AssistantWidget(type="autopilot")],
        )

    blockers = snapshot.missing_steps + snapshot.missing_consents
    detail = ", ".join(blockers[:4]) if blockers else "profil ou consentements incomplets"
    return AssistantReply(
        reply=(
            "Je ne peux pas lancer l'automatisation complete tout de suite. "
            f"Blocage actuel: {detail}. Je vous renvoie vers les bons ecrans."
        ),
        suggestions=["Mon CV", "Mon profil", "Mes offres compatibles"],
        widgets=[_resume_widget(snapshot)],
    )


def route_user_message(message: str, snapshot: AssistantSnapshot) -> AssistantReply:
    normalized = _normalize(message).strip()
    if not normalized:
        return build_bootstrap_reply(snapshot)

    if any(token in normalized for token in ["bonjour", "salut", "hello", "help", "aide"]):
        return build_bootstrap_reply(snapshot)

    if any(token in normalized for token in ["cv", "curriculum", "lettre", "document"]):
        return _cv_reply(snapshot)

    if any(token in normalized for token in ["profil", "preference", "ciblage", "github", "competence"]):
        return _profile_reply(snapshot)

    if any(token in normalized for token in ["offre", "offres", "job", "poste", "postes", "opportunit"]):
        return AssistantReply(
            reply="Voici les offres que FastJob a deja retenues comme compatibles.",
            suggestions=["Ou en sont mes candidatures ?", "Lance l'auto-pilote", "Mes statistiques"],
            widgets=[AssistantWidget(type="openings")],
        )

    if any(token in normalized for token in ["candidatur", "postul", "relance", "pipeline", "envois"]):
        return AssistantReply(
            reply="Voici vos candidatures et leur etat courant.",
            suggestions=["Mes offres compatibles", "Mes statistiques", "Lance l'auto-pilote"],
            widgets=[AssistantWidget(type="applications")],
        )

    if any(token in normalized for token in ["auto-pilote", "autopilote", "automatis", "lance", "demarre", "scan", "go"]):
        return _autopilot_reply(snapshot)

    if any(token in normalized for token in ["stat", "taux", "funnel", "conversion", "performance", "analytics"]):
        return AssistantReply(
            reply="Voici vos indicateurs de progression et de conversion.",
            suggestions=["Mes candidatures", "Mes offres compatibles", "Lance l'auto-pilote"],
            widgets=[AssistantWidget(type="analytics")],
        )

    if any(token in normalized for token in ["resume", "recap", "vue d ensemble", "bilan", "dashboard"]):
        return AssistantReply(
            reply="Voici la vue d'ensemble de votre mission en cours.",
            suggestions=READY_SUGGESTIONS,
            widgets=[AssistantWidget(type="overview")],
        )

    return AssistantReply(
        reply=(
            "Je n'ai pas besoin d'un menu deguisé en chat. Dites-moi directement "
            "ce que vous voulez voir: CV, profil, offres, candidatures, auto-pilote "
            "ou statistiques."
        ),
        suggestions=READY_SUGGESTIONS if snapshot.has_existing_data else SETUP_SUGGESTIONS,
        widgets=[_resume_widget(snapshot)] if snapshot.has_existing_data else [_setup_widget()],
    )


def reply_to_dict(reply: AssistantReply) -> dict[str, object]:
    return asdict(reply)
