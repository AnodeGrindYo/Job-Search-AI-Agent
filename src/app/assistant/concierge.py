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
    "journey",
    "cv_start",
    "cv_import",
    "profile_preferences",
    "onboarding_checklist",
    "clarification_tasks",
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
    status: str | None = None
    summary: str | None = None
    note: str | None = None
    facts: list[dict[str, str]] = field(default_factory=list)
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
    open_clarification_tasks_total: int


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.lower())
    return "".join(character for character in normalized if unicodedata.category(character) != "Mn")


def _public_display_name(value: str | None) -> str:
    name = (value or "").strip()
    if not name:
        return ""
    normalized = _normalize(name)
    if (
        normalized == "testeur"
        or normalized.startswith("testeur ")
        or normalized.startswith("testeur-")
        or normalized.startswith("testeur_")
    ):
        return ""
    return name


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


def _count_open_clarification_tasks(connection: sqlite3.Connection, *, user_id: int) -> int:
    row = connection.execute(
        """
        SELECT COUNT(*)
        FROM application_clarification_tasks
        WHERE user_id = ? AND status = 'open';
        """,
        (user_id,),
    ).fetchone()
    return int(row[0]) if row is not None else 0


def build_snapshot(connection: sqlite3.Connection, *, user: AuthUser) -> AssistantSnapshot:
    onboarding = get_onboarding_state(connection, user.id)
    gate = check_automation_gate(onboarding)
    profile = get_profile(connection, user_id=user.id)
    cv_profile = get_cv_profile(connection, user_id=user.id)

    public_account_name = _public_display_name(user.display_name)
    greeting_name = (
        ((profile.first_name if profile is not None else "") or "").strip()
        or (public_account_name.split(" ")[0] if public_account_name else "")
        or ""
    )
    has_cv_profile = _has_cv_content(cv_profile)
    has_profile_preferences = _has_profile_content(profile)
    applications_total = _count_user_applications(connection, user_id=user.id)
    generated_cv_total = _count_generated_cvs(connection, user_id=user.id)
    open_clarification_tasks_total = _count_open_clarification_tasks(
        connection,
        user_id=user.id,
    )
    has_existing_data = any(
        [
            has_cv_profile,
            has_profile_preferences,
            applications_total > 0,
            generated_cv_total > 0,
            open_clarification_tasks_total > 0,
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
        open_clarification_tasks_total=open_clarification_tasks_total,
    )


def _setup_suggestions() -> list[str]:
    return ["Importer mon CV", "Construire mon CV", "Mon profil"]


def _blocked_suggestions() -> list[str]:
    return ["Mon CV", "Mon profil", "Que manque-t-il ?"]


def _ready_suggestions() -> list[str]:
    return [
        "Mes offres compatibles",
        "Ou en sont mes candidatures ?",
        "Lance l'auto-pilote",
        "Mes statistiques",
    ]


def _suggestions_for_snapshot(snapshot: AssistantSnapshot) -> list[str]:
    if not snapshot.has_cv_profile:
        return _setup_suggestions()
    if not snapshot.onboarding_complete or not snapshot.has_profile_preferences:
        suggestions = _blocked_suggestions()
        if snapshot.open_clarification_tasks_total > 0:
            suggestions.insert(0, "Questions en attente")
        return suggestions
    return _ready_suggestions()


def _blocked_widgets(snapshot: AssistantSnapshot) -> list[AssistantWidget]:
    widgets = [_journey_widget(snapshot)]
    if not snapshot.onboarding_complete or not snapshot.has_profile_preferences:
        widgets.append(AssistantWidget(type="onboarding_checklist"))
        widgets.append(AssistantWidget(type="profile_preferences"))
    if snapshot.open_clarification_tasks_total > 0:
        widgets.append(AssistantWidget(type="clarification_tasks"))
    return widgets


def _profile_actions() -> list[AssistantLinkAction]:
    return [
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
        AssistantLinkAction(
            to="/profile",
            label="Verifier mon profil",
            description="Preferences, contraintes, liens et cibles de recherche.",
        ),
    ]


def _setup_widget() -> AssistantWidget:
    return AssistantWidget(
        type="journey",
        title="Par ou commencer",
        icon="cv",
        status="CV manquant",
        summary=(
            "FastJob ne peut pas encore prospecter pour vous. La prochaine vraie etape "
            "est de me donner un CV ou de construire une base candidat exploitable."
        ),
        note="Une fois le CV importe, je reviens avec le profil a verifier puis la mission a deleguer.",
        facts=[
            {"label": "CV", "value": "A importer"},
            {"label": "Profil", "value": "En attente"},
            {"label": "Mission", "value": "Verrouillee"},
        ],
        actions=[],
    )


def _cv_start_widget(*, mode: str = "import") -> AssistantWidget:
    return AssistantWidget(
        type="cv_start",
        title="Construire la base CV",
        icon="cv",
        status=mode,
        summary=(
            "Tout se fait ici: importez un CV si vous l'avez, ou construisez-le "
            "en discutant pas a pas avec FastJob."
        ),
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


def _journey_widget(snapshot: AssistantSnapshot) -> AssistantWidget:
    blockers = snapshot.missing_steps + snapshot.missing_consents
    if not snapshot.has_cv_profile:
        return _setup_widget()

    if not snapshot.onboarding_complete or not snapshot.has_profile_preferences:
        return AssistantWidget(
            type="journey",
            title="Progression du dossier",
            icon="profile",
            status="Profil a finaliser",
            summary=(
                "Votre CV de reference existe deja. Il faut maintenant confirmer le "
                "ciblage, les contraintes et les autorisations avant de deleguer la recherche."
            ),
            note=(
                "Blocages actuels: " + ", ".join(blockers[:3])
                if blockers
                else "Il manque encore des preferences ou validations explicites."
            ),
            facts=[
                {"label": "CV", "value": "Pret"},
                {
                    "label": "Profil",
                    "value": "A confirmer" if not snapshot.has_profile_preferences else "A completer",
                },
                {"label": "Auto-pilote", "value": "Bloque"},
            ],
            actions=[
                AssistantLinkAction(
                    to="/cv?tab=manual",
                    label="Verifier mon CV de reference",
                    description="Corriger la base avant les candidatures adaptees.",
                ),
                AssistantLinkAction(
                    to="/profile",
                    label="Completer mes preferences",
                    description="Cibles, exclusions, remote, salaire, liens et preuves.",
                ),
                AssistantLinkAction(
                    to="/autopilot",
                    label="Voir les blocages de mission",
                    description="Comprendre ce qui manque avant de lancer FastJob.",
                ),
            ],
        )

    return AssistantWidget(
        type="journey",
        title="Mission prete",
        icon="assistant",
        status="Pret a deleguer",
        summary=(
            "Votre dossier est exploitable. FastJob peut chercher, trier et preparer les "
            "candidatures a partir de ce profil."
        ),
        note=(
            f"{snapshot.generated_cv_total} CV genere(s) et {snapshot.applications_total} candidature(s) deja enregistree(s)."
        ),
        facts=[
            {"label": "CV", "value": "Pret"},
            {"label": "Profil", "value": "Valide"},
            {"label": "Auto-pilote", "value": "Disponible"},
        ],
        actions=[
            AssistantLinkAction(
                to="/autopilot",
                label="Confier ma recherche a FastJob",
                description="Lancer ou reprendre la mission agent.",
            ),
            AssistantLinkAction(
                to="/openings",
                label="Voir mes offres compatibles",
                description="Inspecter ce que FastJob a deja retenu.",
            ),
            AssistantLinkAction(
                to="/applications",
                label="Suivre mes candidatures",
                description="Voir les brouillons, envois et relances.",
            ),
        ],
    )


def build_bootstrap_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    if not snapshot.has_existing_data:
        prefix = (
            f"Bonjour {snapshot.greeting_name}. "
            if snapshot.greeting_name
            else "Bonjour. "
        )
        return AssistantReply(
            reply=(
                f"{prefix}Je prends en charge votre recherche "
                "d'emploi. Pour demarrer correctement, donnez-moi votre CV ou construisez "
                "votre base avec moi. Ensuite je m'occupe du profil, du ciblage et des "
                "candidatures."
            ),
            suggestions=_setup_suggestions(),
            widgets=[_journey_widget(snapshot), _cv_start_widget()],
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

    widgets = _blocked_widgets(snapshot)
    widgets.append(_resume_widget(snapshot))

    prefix = (
        f"Bonjour {snapshot.greeting_name}. "
        if snapshot.greeting_name
        else "Bonjour. "
    )
    return AssistantReply(
        reply=(
            f"{prefix}J'ai retrouve votre dossier."
            f"{cv_text}{applications_text}{blocker_text} Dites-moi ce que vous voulez "
            "reprendre et je vous montre directement le bon outil."
        ),
        suggestions=_suggestions_for_snapshot(snapshot),
        widgets=widgets,
    )


def _cv_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    if snapshot.has_cv_profile:
        return AssistantReply(
            reply=(
                "Votre CV existe deja. Je vous envoie directement les points utiles: "
                "reference, apercu PDF et edition."
            ),
            suggestions=["Mon profil", "Mes offres compatibles", "Lance l'auto-pilote"],
            widgets=[
                _journey_widget(snapshot),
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
                ),
            ],
        )
    return AssistantReply(
        reply=(
            "Je n'ai pas encore de CV exploitable pour vous. On reste ici: "
            "vous pouvez importer un fichier ou le construire tranquillement avec moi."
        ),
        suggestions=_setup_suggestions(),
        widgets=[_journey_widget(snapshot), _cv_start_widget()],
    )


def _cv_builder_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    return AssistantReply(
        reply=(
            "On va le construire ensemble, sans vous demander de tout raconter d'un coup. "
            "Je vais poser une petite question a la fois, puis je garde l'historique ici."
        ),
        suggestions=["Importer mon CV", "Mon profil", "Reprendre plus tard"],
        widgets=[_journey_widget(snapshot), _cv_start_widget(mode="build")],
    )


def _profile_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    return AssistantReply(
        reply=(
            "Voici votre dossier candidat. C'est ici que FastJob reprend vos preferences, "
            "vos liens et les preuves de competences."
        ),
        suggestions=_blocked_suggestions() if not snapshot.onboarding_complete else ["Mon CV", "Mes offres compatibles", "Lance l'auto-pilote"],
        widgets=[
            *_blocked_widgets(snapshot),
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
            ),
        ],
    )


def _autopilot_reply(snapshot: AssistantSnapshot) -> AssistantReply:
    if snapshot.automation_allowed:
        return AssistantReply(
            reply="Voici la mission agent. Vous pouvez lancer, suivre ou reprendre la recherche depuis cet espace.",
            suggestions=["Mes offres compatibles", "Ou en sont mes candidatures ?", "Mes statistiques"],
            widgets=[_journey_widget(snapshot), AssistantWidget(type="autopilot")],
        )

    blockers = snapshot.missing_steps + snapshot.missing_consents
    detail = ", ".join(blockers[:4]) if blockers else "profil ou consentements incomplets"
    return AssistantReply(
        reply=(
            "Je ne peux pas lancer l'automatisation complete tout de suite. "
            f"Blocage actuel: {detail}. Je vous renvoie vers les bons ecrans."
        ),
        suggestions=_blocked_suggestions(),
        widgets=[*_blocked_widgets(snapshot), _resume_widget(snapshot)],
    )


def route_user_message(message: str, snapshot: AssistantSnapshot) -> AssistantReply:
    normalized = _normalize(message).strip()
    if not normalized:
        return build_bootstrap_reply(snapshot)

    if any(token in normalized for token in ["bonjour", "salut", "hello", "help", "aide"]):
        return build_bootstrap_reply(snapshot)

    if "cv" in normalized and any(
        token in normalized
        for token in ["constru", "creer", "créer", "faire", "rediger", "rédiger", "discussion"]
    ):
        return _cv_builder_reply(snapshot)

    if any(token in normalized for token in ["cv", "curriculum", "lettre", "document"]):
        return _cv_reply(snapshot)

    if any(token in normalized for token in ["profil", "preference", "ciblage", "github", "competence"]):
        return _profile_reply(snapshot)

    if any(token in normalized for token in ["question", "questions", "clarification", "attente", "reponse"]):
        return AssistantReply(
            reply=(
                "Voici les questions qui bloquent encore certaines preuves ou candidatures. "
                "Repondez ici et je mets le dossier a jour."
            ),
            suggestions=_suggestions_for_snapshot(snapshot),
            widgets=[
                *_blocked_widgets(snapshot),
                _resume_widget(snapshot),
            ],
        )

    if any(token in normalized for token in ["manque", "bloque", "blocage", "pourquoi pas", "etapes"]):
        return _autopilot_reply(snapshot)

    if any(token in normalized for token in ["offre", "offres", "job", "poste", "postes", "opportunit"]):
        return AssistantReply(
            reply="Voici les offres que FastJob a deja retenues comme compatibles.",
            suggestions=_ready_suggestions(),
            widgets=[_journey_widget(snapshot), AssistantWidget(type="openings")],
        )

    if any(token in normalized for token in ["candidatur", "postul", "relance", "pipeline", "envois"]):
        return AssistantReply(
            reply="Voici vos candidatures et leur etat courant.",
            suggestions=["Mes offres compatibles", "Mes statistiques", "Lance l'auto-pilote"],
            widgets=[_journey_widget(snapshot), AssistantWidget(type="applications")],
        )

    if any(token in normalized for token in ["auto-pilote", "autopilote", "automatis", "lance", "demarre", "scan", "go"]):
        return _autopilot_reply(snapshot)

    if any(token in normalized for token in ["stat", "taux", "funnel", "conversion", "performance", "analytics"]):
        return AssistantReply(
            reply="Voici vos indicateurs de progression et de conversion.",
            suggestions=["Mes candidatures", "Mes offres compatibles", "Lance l'auto-pilote"],
            widgets=[_journey_widget(snapshot), AssistantWidget(type="analytics")],
        )

    if any(token in normalized for token in ["resume", "recap", "vue d ensemble", "bilan", "dashboard"]):
        return AssistantReply(
            reply="Voici la vue d'ensemble de votre mission en cours.",
            suggestions=_suggestions_for_snapshot(snapshot),
            widgets=[_journey_widget(snapshot), AssistantWidget(type="overview")],
        )

    return AssistantReply(
        reply=(
            "Je peux vous aider a avancer tout de suite. Dites-moi simplement si vous "
            "voulez travailler le CV, le profil, les offres, les candidatures ou la mission."
        ),
        suggestions=_suggestions_for_snapshot(snapshot),
        widgets=[_journey_widget(snapshot), _resume_widget(snapshot)]
        if snapshot.has_existing_data
        else [_journey_widget(snapshot), _cv_start_widget()],
    )


def reply_to_dict(reply: AssistantReply) -> dict[str, object]:
    return asdict(reply)


def build_streaming_prompt(
    *,
    message: str,
    snapshot: AssistantSnapshot,
    routed_reply: AssistantReply,
) -> str:
    """Build the prompt used by the real streamed assistant path."""
    state = {
        "has_cv_profile": snapshot.has_cv_profile,
        "has_profile_preferences": snapshot.has_profile_preferences,
        "has_existing_data": snapshot.has_existing_data,
        "automation_allowed": snapshot.automation_allowed,
        "onboarding_complete": snapshot.onboarding_complete,
        "missing_steps": snapshot.missing_steps,
        "missing_consents": snapshot.missing_consents,
        "applications_total": snapshot.applications_total,
        "generated_cv_total": snapshot.generated_cv_total,
        "open_clarification_tasks_total": snapshot.open_clarification_tasks_total,
        "suggestions": routed_reply.suggestions,
        "widget_types": [widget.type for widget in routed_reply.widgets],
    }
    return (
        "Tu es l'assistant produit FastJob, un agent de prospection et de candidature.\n"
        "Reponds en francais, de facon concise, concrete et rassurante.\n"
        "Ne pretends jamais avoir lance une action qui n'est pas dans l'etat fourni.\n"
        "Ne promets aucun envoi sans consentement explicite.\n"
        "N'invente pas d'offres, de candidatures, de resultats, de sources ou de donnees personnelles.\n"
        "Si le modele emet des balises <think>...</think>, elles seront affichees comme raisonnement du modele; "
        "sinon seule la reponse sera affichee.\n\n"
        f"Message utilisateur:\n{message.strip()}\n\n"
        f"Etat reel FastJob:\n{state}\n\n"
        f"Reponse backend deterministe de reference:\n{routed_reply.reply}\n\n"
        "Formule la reponse finale pour l'utilisateur. Garde les memes contraintes et la meme prochaine action utile."
    )
