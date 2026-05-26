"""Build non-submitting fill plans from analyzed form mappings."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from app.cv_profile import CVProfileRecord
from app.db.persistence import CVDocumentRecord
from app.qualification.profile import UserProfileRecord


READY = "ready"
MANUAL_REQUIRED = "manual_required"
MISSING_PROFILE_DATA = "missing_profile_data"
MISSING_CV_DOCUMENT = "missing_cv_document"
UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class FillPlanField:
    field_name: str
    label: str | None
    input_type: str
    required: bool
    target_source: str
    target_path: str | None
    status: str
    value_preview: str | None
    value_kind: str | None
    confidence_score: float
    reason: str
    requires_manual_input: bool
    source_locator: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class FillPlanResult:
    platform: str
    source_url: str
    form_signature: str
    form_name: str | None
    template_id: int | None
    template_learned: bool | None
    fields: list[FillPlanField]
    warnings: list[str]

    @property
    def ready_count(self) -> int:
        return _count_status(self.fields, READY)

    @property
    def manual_count(self) -> int:
        return _count_status(self.fields, MANUAL_REQUIRED)

    @property
    def missing_count(self) -> int:
        return _count_status(self.fields, MISSING_PROFILE_DATA) + _count_status(
            self.fields,
            MISSING_CV_DOCUMENT,
        )

    @property
    def unsupported_count(self) -> int:
        return _count_status(self.fields, UNSUPPORTED)

    def to_dict(self) -> dict[str, Any]:
        return {
            "platform": self.platform,
            "source_url": self.source_url,
            "form_signature": self.form_signature,
            "form_name": self.form_name,
            "template_id": self.template_id,
            "template_learned": self.template_learned,
            "ready_count": self.ready_count,
            "manual_count": self.manual_count,
            "missing_count": self.missing_count,
            "unsupported_count": self.unsupported_count,
            "fields": [field.to_dict() for field in self.fields],
            "warnings": list(self.warnings),
            "source": "fill_plan",
            "network_access": False,
            "browser_execution": False,
            "submission": False,
        }


def _count_status(fields: list[FillPlanField], status: str) -> int:
    return sum(1 for field in fields if field.status == status)


def _as_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        normalized = value.strip()
        return normalized or None
    if isinstance(value, (int, float)):
        return str(value)
    return None


def _join_strings(items: list[Any]) -> str | None:
    values = [str(item).strip() for item in items if str(item).strip()]
    return ", ".join(values) if values else None


def _summarize_records(items: list[dict[str, Any]]) -> str | None:
    summaries: list[str] = []
    for item in items:
        parts = [
            _as_text(item.get(key))
            for key in ("title", "name", "company", "school", "degree", "language", "level")
        ]
        summary = " - ".join(part for part in parts if part)
        if summary:
            summaries.append(summary)
    return "; ".join(summaries) if summaries else None


def _cv_profile_value(profile: CVProfileRecord | None, path: str | None) -> tuple[str | None, str | None]:
    if profile is None or path is None:
        return None, None
    if path in {"headline", "summary"}:
        return _as_text(getattr(profile, path)), "text"
    if path in {"core_skills", "target_roles"}:
        return _join_strings(getattr(profile, path)), "text_list"
    if path in {
        "experiences",
        "education_entries",
        "languages",
        "certifications",
        "projects",
    }:
        return _summarize_records(getattr(profile, path)), "structured_summary"
    return None, None


def _user_profile_value(profile: UserProfileRecord | None, path: str | None) -> tuple[str | None, str | None]:
    if profile is None or path is None:
        return None, None
    if path == "full_name":
        parts = [_as_text(profile.first_name), _as_text(profile.last_name)]
        value = " ".join(part for part in parts if part)
        return value or None, "text"
    if path == "primary_location":
        if profile.address:
            return _as_text(profile.address), "text"
        zones = [zone for zone in profile.onsite_zones if zone.lower() != "remote"]
        return _join_strings(zones[:2]), "text_list"
    if path == "country":
        zones = [zone for zone in profile.onsite_zones if zone.lower() != "remote"]
        for zone in zones:
            if zone.lower() == "france":
                return "France", "text"
        return zones[-1] if zones else None, "text"
    if path in {"first_name", "last_name", "email", "phone", "address"}:
        return _as_text(getattr(profile, path, None)), "text"
    if path in {"portfolio_url", "linkedin_url", "github_username", "remote_level", "salary_currency"}:
        return _as_text(getattr(profile, path)), "text"
    if path in {
        "onsite_zones",
        "skills_required",
        "skills_nice_to_have",
        "blacklisted_companies",
        "blacklisted_sectors",
        "blacklisted_keywords",
    }:
        return _join_strings(getattr(profile, path)), "text_list"
    if path in {"min_salary", "max_salary"}:
        return _as_text(getattr(profile, path)), "number"
    return None, None


def _field_value(
    *,
    target_source: str,
    target_path: str | None,
    cv_profile: CVProfileRecord | None,
    user_profile: UserProfileRecord | None,
    cv_document: CVDocumentRecord | None,
    cover_letter_body: str | None = None,
) -> tuple[str | None, str | None, str]:
    if target_source == "manual":
        return None, None, MANUAL_REQUIRED
    if target_source == "cv_document" and target_path == "pdf":
        if cv_document is None:
            return None, None, MISSING_CV_DOCUMENT
        return f"cv_document:{cv_document.id}:pdf", "file_reference", READY
    if target_source == "cv_profile":
        value, value_kind = _cv_profile_value(cv_profile, target_path)
        return value, value_kind, READY if value else MISSING_PROFILE_DATA
    if target_source == "user_profile":
        value, value_kind = _user_profile_value(user_profile, target_path)
        return value, value_kind, READY if value else MISSING_PROFILE_DATA
    if target_source == "application" and target_path == "cover_letter_body":
        value = _as_text(cover_letter_body)
        return value, "text", READY if value else MISSING_PROFILE_DATA
    if target_source == "constant" and target_path == "source_attribution":
        return "FastJobCrawler", "text", READY
    if target_source == "constant" and target_path == "compensation_open_to_discussion":
        return "Open to discussion", "text", READY
    if target_source == "constant" and target_path == "decline_self_identification":
        return "Decline to self-identify", "text", READY
    return None, None, UNSUPPORTED


def _field_by_name(fields: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for field in fields:
        name = _as_text(field.get("name"))
        if name:
            result[name] = field
    return result


def build_fill_plan(
    *,
    platform: str,
    source_url: str,
    form_signature: str,
    fields: list[dict[str, Any]],
    mapping: dict[str, dict[str, Any]],
    form_name: str | None = None,
    template_id: int | None = None,
    template_learned: bool | None = None,
    cv_profile: CVProfileRecord | None = None,
    user_profile: UserProfileRecord | None = None,
    cv_document: CVDocumentRecord | None = None,
    cover_letter_body: str | None = None,
    warnings: list[str] | None = None,
) -> FillPlanResult:
    """Return a deterministic plan only; never execute browser actions."""
    fields_by_name = _field_by_name(fields)
    plan_fields: list[FillPlanField] = []

    for field_name in sorted(fields_by_name):
        field = fields_by_name[field_name]
        field_mapping = mapping.get(field_name, {})
        target_source = _as_text(field_mapping.get("target_source")) or "manual"
        target_path = _as_text(field_mapping.get("target_path"))
        reason = _as_text(field_mapping.get("reason")) or "no_mapping_reason"
        value_preview, value_kind, status = _field_value(
            target_source=target_source,
            target_path=target_path,
            cv_profile=cv_profile,
            user_profile=user_profile,
            cv_document=cv_document,
            cover_letter_body=cover_letter_body,
        )
        requires_manual = bool(field_mapping.get("requires_manual_input")) or status == MANUAL_REQUIRED
        plan_fields.append(
            FillPlanField(
                field_name=field_name,
                label=_as_text(field.get("label")),
                input_type=_as_text(field.get("input_type")) or "text",
                required=bool(field.get("required")),
                target_source=target_source,
                target_path=target_path,
                status=status,
                value_preview=value_preview,
                value_kind=value_kind,
                confidence_score=float(field_mapping.get("confidence_score") or 0.0),
                reason=reason,
                requires_manual_input=requires_manual,
                source_locator=_as_text(field.get("source_locator")),
            )
        )

    return FillPlanResult(
        platform=platform,
        source_url=source_url,
        form_signature=form_signature,
        form_name=form_name,
        template_id=template_id,
        template_learned=template_learned,
        fields=plan_fields,
        warnings=warnings or [],
    )
