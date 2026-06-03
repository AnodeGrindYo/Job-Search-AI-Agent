"""Deterministic salary preparation from stored local interview evidence."""

from __future__ import annotations

import sqlite3
from dataclasses import asdict
from typing import Any

from app.cv_profile import get_cv_profile
from app.db.persistence import (
    CompanyRecord,
    JobOpeningRecord,
    get_application_by_id,
    get_company_by_id,
    get_interview_session_by_id,
    get_job_opening_by_id,
)
from app.interview_simulation import InterviewSessionMissing
from app.qualification.profile import UserProfileRecord, get_profile


def build_salary_preparation(
    connection: sqlite3.Connection,
    interview_session_id: int,
    *,
    user_id: int = 1,
) -> dict[str, Any]:
    """Build salary negotiation preparation without external benchmarks."""

    session = get_interview_session_by_id(
        connection,
        interview_session_id,
        user_id=user_id,
    )
    if session is None:
        raise InterviewSessionMissing(
            f"interview session not found: {interview_session_id}"
        )

    company = get_company_by_id(connection, session.company_id)
    opening = (
        get_job_opening_by_id(connection, session.opening_id)
        if session.opening_id is not None
        else None
    )
    application = (
        get_application_by_id(connection, session.application_id)
        if session.application_id is not None
        else None
    )
    cv_profile = get_cv_profile(connection, user_id=user_id)
    user_profile = get_profile(connection, user_id=user_id)
    warnings = _warnings(
        opening=opening,
        user_profile=user_profile,
        cv_profile=cv_profile,
        snapshot=session.context_snapshot,
    )
    constraints = _constraints(opening=opening, user_profile=user_profile)
    alignment = _salary_alignment(opening=opening, user_profile=user_profile)

    return {
        "interview_session_id": session.id,
        "company": _company_payload(company),
        "role": _role_payload(opening),
        "application": asdict(application) if application is not None else {},
        "constraints": constraints,
        "strategy": _strategy(alignment=alignment, constraints=constraints),
        "talking_points": _talking_points(
            company=company,
            opening=opening,
            user_profile=user_profile,
            cv_profile=cv_profile,
            alignment=alignment,
        ),
        "risks": _risks(
            opening=opening,
            user_profile=user_profile,
            alignment=alignment,
            warnings=warnings,
        ),
        "scripts": _scripts(
            company=company,
            opening=opening,
            user_profile=user_profile,
            alignment=alignment,
        ),
        "questions_to_ask": _questions_to_ask(opening=opening),
        "evidence": {
            "level": "stored_local_fields",
            "warnings": warnings,
            "sources": _sources(
                company=company,
                opening=opening,
                cv_profile=cv_profile,
                user_profile=user_profile,
                application_present=application is not None,
            ),
            "llm_used": False,
            "external_research_used": False,
            "market_benchmark_used": False,
        },
        "llm_used": False,
    }


def _company_payload(company: CompanyRecord | None) -> dict[str, Any]:
    if company is None:
        return {}
    return {
        "id": company.id,
        "name": company.name,
        "canonical_name": company.canonical_name,
        "domain": company.domain,
        "company_type": company.company_type,
        "sector": company.sector,
    }


def _role_payload(opening: JobOpeningRecord | None) -> dict[str, Any]:
    if opening is None:
        return {}
    return {
        "id": opening.id,
        "title": opening.normalized_title or opening.raw_title,
        "raw_title": opening.raw_title,
        "location": opening.normalized_location or opening.raw_location,
        "remote_type": opening.remote_type,
        "contract_type": opening.contract_type,
        "salary_raw": opening.salary_raw,
        "salary_min": opening.salary_min,
        "salary_max": opening.salary_max,
        "description_source": opening.description_source,
        "seniority_hint": opening.seniority_hint,
        "status": opening.status,
    }


def _constraints(
    *,
    opening: JobOpeningRecord | None,
    user_profile: UserProfileRecord | None,
) -> dict[str, Any]:
    currency = user_profile.salary_currency if user_profile is not None else "EUR"
    return {
        "currency": currency,
        "opening_range": {
            "raw": opening.salary_raw if opening is not None else None,
            "min": opening.salary_min if opening is not None else None,
            "max": opening.salary_max if opening is not None else None,
            "source": "job_openings" if opening is not None else None,
        },
        "profile_range": {
            "min": user_profile.min_salary if user_profile is not None else None,
            "max": user_profile.max_salary if user_profile is not None else None,
            "source": "user_profile" if user_profile is not None else None,
        },
        "negotiation_floor": (
            user_profile.min_salary if user_profile is not None else None
        ),
        "preferred_ceiling": (
            user_profile.max_salary if user_profile is not None else None
        ),
        "external_benchmark": None,
    }


def _salary_alignment(
    *,
    opening: JobOpeningRecord | None,
    user_profile: UserProfileRecord | None,
) -> str:
    if opening is None:
        return "opening_missing"
    if (
        opening.salary_min is None
        and opening.salary_max is None
        and not opening.salary_raw
    ):
        return "opening_salary_missing"
    if user_profile is None or (
        user_profile.min_salary is None and user_profile.max_salary is None
    ):
        return "profile_salary_missing"
    if (
        opening.salary_max is not None
        and user_profile.min_salary is not None
        and opening.salary_max < user_profile.min_salary
    ):
        return "opening_below_profile_floor"
    if (
        opening.salary_min is not None
        and user_profile.max_salary is not None
        and opening.salary_min > user_profile.max_salary
    ):
        return "opening_above_profile_ceiling"
    if (
        opening.salary_max is not None
        and user_profile.min_salary is not None
        and opening.salary_max >= user_profile.min_salary
    ):
        return "ranges_overlap"
    return "partial_salary_evidence"


def _strategy(*, alignment: str, constraints: dict[str, Any]) -> dict[str, str]:
    if alignment == "ranges_overlap":
        stance = "Confirm the stored opening range, then anchor within the overlapping range."
    elif alignment == "opening_below_profile_floor":
        stance = "Treat compensation as a qualification risk and ask whether the stored range is flexible."
    elif alignment == "opening_salary_missing":
        stance = "Ask the employer range first; do not volunteer an external benchmark."
    elif alignment == "profile_salary_missing":
        stance = "Clarify personal constraints before anchoring a number."
    elif alignment == "opening_missing":
        stance = "Keep compensation discussion exploratory until a concrete role is attached."
    else:
        stance = "Use stored salary evidence conservatively and separate facts from assumptions."
    return {
        "alignment": alignment,
        "recommended_stance": stance,
        "benchmark_policy": "No market benchmark is included because no verified external salary dataset is stored for this session.",
        "floor": _format_money(
            constraints["profile_range"]["min"],
            constraints["currency"],
        ),
        "preferred_ceiling": _format_money(
            constraints["profile_range"]["max"],
            constraints["currency"],
        ),
    }


def _talking_points(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    user_profile: UserProfileRecord | None,
    cv_profile: Any,
    alignment: str,
) -> list[str]:
    points: list[str] = []
    role = opening.normalized_title or opening.raw_title if opening is not None else None
    company_name = company.name if company is not None else None
    if role and company_name:
        points.append(
            f"Frame compensation around the stored {role} scope at {company_name}."
        )
    elif role:
        points.append(f"Frame compensation around the stored {role} scope.")
    if opening is not None and opening.contract_type:
        points.append(
            "Confirm compensation expectations in the context of the stored "
            f"{opening.contract_type} contract type."
        )
    if opening is not None and opening.remote_type:
        points.append(
            f"Confirm whether the stored {opening.remote_type} setup affects total "
            "package expectations."
        )
    if user_profile is not None and user_profile.min_salary is not None:
        points.append(
            f"Keep the personal floor explicit internally: {_format_money(user_profile.min_salary, user_profile.salary_currency)}."
        )
    if cv_profile is not None and cv_profile.core_skills:
        points.append(
            "Tie the ask to stored proof points: "
            + ", ".join(cv_profile.core_skills[:3])
            + "."
        )
    if alignment == "opening_below_profile_floor":
        points.append("Ask about range flexibility before spending time on late-stage interviews.")
    if not points:
        points.append("Ask for the employer range first and avoid unsupported salary claims.")
    return points


def _risks(
    *,
    opening: JobOpeningRecord | None,
    user_profile: UserProfileRecord | None,
    alignment: str,
    warnings: list[str],
) -> list[dict[str, str]]:
    risks: list[dict[str, str]] = []
    if "opening_salary_missing" in warnings:
        risks.append(
            {
                "risk": "salary_range_unknown",
                "mitigation": "Ask the recruiter for the allocated range before giving a number.",
            }
        )
    if "profile_salary_constraints_missing" in warnings:
        risks.append(
            {
                "risk": "personal_floor_unknown",
                "mitigation": "Set a local floor before the interview to avoid improvising.",
            }
        )
    if alignment == "opening_below_profile_floor":
        risks.append(
            {
                "risk": "stored_opening_below_profile_minimum",
                "mitigation": "Raise flexibility early and qualify out if the gap is structural.",
            }
        )
    if opening is not None and opening.salary_raw and (
        opening.salary_min is None or opening.salary_max is None
    ):
        risks.append(
            {
                "risk": "salary_text_not_normalized",
                "mitigation": "Treat the raw salary text as evidence, not a computed range.",
            }
        )
    if user_profile is not None and user_profile.max_salary is not None and (
        opening is not None
        and opening.salary_min is not None
        and opening.salary_min > user_profile.max_salary
    ):
        risks.append(
            {
                "risk": "stored_opening_above_preferred_ceiling",
                "mitigation": "Verify seniority, scope, and expectations before anchoring too low.",
            }
        )
    if not risks:
        risks.append(
            {
                "risk": "unsupported_market_claims",
                "mitigation": "Do not cite market benchmarks unless a verified local dataset is added later.",
            }
        )
    return risks


def _scripts(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    user_profile: UserProfileRecord | None,
    alignment: str,
) -> dict[str, str]:
    currency = user_profile.salary_currency if user_profile is not None else "EUR"
    floor = (
        _format_money(user_profile.min_salary, currency)
        if user_profile is not None and user_profile.min_salary is not None
        else "my minimum package"
    )
    role = (
        opening.normalized_title or opening.raw_title
        if opening is not None
        else "the role"
    )
    company_name = company.name if company is not None else "the company"
    opening_range = _opening_range_text(opening=opening, currency=currency)

    scripts = {
        "range_request": (
            f"Before I give a number, could you share the compensation range allocated for {role} at {company_name}?"
        ),
        "local_evidence_anchor": (
            f"Based on the stored role evidence I have, I would like to discuss the package around {opening_range} and validate responsibilities first."
        ),
        "no_benchmark_available": (
            "I do not have a verified external benchmark in my local data, so I prefer to reason from the role scope, stored range, and my constraints."
        ),
        "below_floor_response": (
            f"The role is interesting, but I need to check whether the package can be aligned with {floor}; is the stored range flexible?"
        ),
    }
    if alignment == "opening_below_profile_floor":
        scripts["recommended_first_response"] = scripts["below_floor_response"]
    elif alignment == "opening_salary_missing":
        scripts["recommended_first_response"] = scripts["range_request"]
    else:
        scripts["recommended_first_response"] = scripts["local_evidence_anchor"]
    return scripts


def _questions_to_ask(*, opening: JobOpeningRecord | None) -> list[str]:
    questions = [
        "What compensation range is budgeted for this role?",
        "Which elements are included in the package: fixed salary, variable, equity, benefits, remote allowance?",
    ]
    if opening is not None and opening.contract_type:
        questions.append(
            f"Does the stored {opening.contract_type} contract type change compensation structure or benefits?"
        )
    if opening is not None and opening.remote_type:
        questions.append(
            f"Does the stored {opening.remote_type} work mode affect the package or location constraints?"
        )
    return questions


def _warnings(
    *,
    opening: JobOpeningRecord | None,
    user_profile: UserProfileRecord | None,
    cv_profile: Any,
    snapshot: dict[str, Any],
) -> list[str]:
    warnings = [str(item) for item in snapshot.get("warnings", [])]
    if opening is None:
        warnings.append("opening_context_missing")
    elif (
        opening.salary_raw is None
        and opening.salary_min is None
        and opening.salary_max is None
    ):
        warnings.append("opening_salary_missing")
    elif opening.salary_raw and (opening.salary_min is None or opening.salary_max is None):
        warnings.append("opening_salary_unparsed")
    if user_profile is None or (
        user_profile.min_salary is None and user_profile.max_salary is None
    ):
        warnings.append("profile_salary_constraints_missing")
    if cv_profile is None:
        warnings.append("cv_profile_missing")
    return _unique(warnings)


def _sources(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    cv_profile: Any,
    user_profile: UserProfileRecord | None,
    application_present: bool,
) -> list[str]:
    sources: list[str] = []
    if company is not None:
        sources.append("companies")
    if opening is not None:
        sources.append("job_openings")
    if application_present:
        sources.append("applications")
    if cv_profile is not None:
        sources.append("cv_profile")
    if user_profile is not None:
        sources.append("user_profile")
    return sources


def _opening_range_text(
    *,
    opening: JobOpeningRecord | None,
    currency: str,
) -> str:
    if opening is None:
        return "the employer-provided range once available"
    if opening.salary_min is not None and opening.salary_max is not None:
        return (
            f"{_format_money(opening.salary_min, currency)}"
            f"-{_format_money(opening.salary_max, currency)}"
        )
    if opening.salary_raw:
        return opening.salary_raw
    return "the employer-provided range once available"


def _format_money(value: float | None, currency: str) -> str:
    if value is None:
        return "unknown"
    rounded = int(value) if float(value).is_integer() else value
    return f"{rounded} {currency}"


def _unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        normalized = item.strip().lower()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(item.strip())
    return result
