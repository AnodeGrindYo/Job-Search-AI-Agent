"""Deterministic mapping from form fields to existing local profile contracts."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .analyzer import FormField


@dataclass(frozen=True, slots=True)
class FieldMapping:
    field_name: str
    target_source: str
    target_path: str | None
    confidence_score: float
    reason: str
    requires_manual_input: bool = False

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _field_text(field: "FormField") -> str:
    return " ".join(
        value.lower()
        for value in (
            field.name,
            field.label,
            field.input_type,
            field.placeholder,
            field.autocomplete,
        )
        if value
    )


def _manual(field: "FormField", reason: str) -> FieldMapping:
    return FieldMapping(
        field_name=field.name,
        target_source="manual",
        target_path=None,
        confidence_score=0.0,
        reason=reason,
        requires_manual_input=True,
    )


def _mapping(
    field: "FormField",
    *,
    source: str,
    path: str,
    confidence: float,
    reason: str,
) -> FieldMapping:
    return FieldMapping(
        field_name=field.name,
        target_source=source,
        target_path=path,
        confidence_score=round(confidence, 2),
        reason=reason,
        requires_manual_input=False,
    )


def map_form_fields(fields: list["FormField"]) -> list[FieldMapping]:
    """Map fields to local profile/CV categories.

    Identity fields (first_name, last_name, email, phone, address) are mapped to
    ``user_profile`` after INIT-0098 added them to the schema. Cover letter fields
    stay manual because ``applications.cover_letter_body`` requires application
    context that this function does not receive.
    """
    mappings: list[FieldMapping] = []
    for field in fields:
        text = _field_text(field)

        if any(marker in text for marker in ("password", "captcha", "token", "cookie", "session")):
            mappings.append(_manual(field, "secret_or_challenge_field_not_mapped"))
        elif "cover" in text or "motivation" in text:
            mappings.append(_manual(field, "cover_letter_requires_application_context"))
        elif field.input_type == "file" and any(
            marker in text for marker in ("resume", "cv", "curriculum")
        ):
            mappings.append(
                _mapping(
                    field,
                    source="cv_document",
                    path="pdf",
                    confidence=0.95,
                    reason="resume_upload_field",
                )
            )
        elif any(marker in text for marker in ("portfolio", "github", "website", "personal site")):
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="portfolio_url",
                    confidence=0.78,
                    reason="portfolio_url_field",
                )
            )
        elif any(marker in text for marker in ("skills", "technologies", "stack")):
            mappings.append(
                _mapping(
                    field,
                    source="cv_profile",
                    path="core_skills",
                    confidence=0.86,
                    reason="skills_field",
                )
            )
        elif any(marker in text for marker in ("experience", "employment", "work history")):
            mappings.append(
                _mapping(
                    field,
                    source="cv_profile",
                    path="experiences",
                    confidence=0.76,
                    reason="experience_field",
                )
            )
        elif any(marker in text for marker in ("education", "school", "degree", "university")):
            mappings.append(
                _mapping(
                    field,
                    source="cv_profile",
                    path="education_entries",
                    confidence=0.76,
                    reason="education_field",
                )
            )
        elif any(marker in text for marker in ("language", "languages")):
            mappings.append(
                _mapping(
                    field,
                    source="cv_profile",
                    path="languages",
                    confidence=0.82,
                    reason="language_field",
                )
            )
        elif any(marker in text for marker in ("certification", "certificate")):
            mappings.append(
                _mapping(
                    field,
                    source="cv_profile",
                    path="certifications",
                    confidence=0.82,
                    reason="certification_field",
                )
            )
        elif any(marker in text for marker in ("summary", "about", "profile", "bio")):
            mappings.append(
                _mapping(
                    field,
                    source="cv_profile",
                    path="summary",
                    confidence=0.74,
                    reason="profile_summary_field",
                )
            )
        elif any(marker in text for marker in ("headline", "current role", "job title")):
            mappings.append(
                _mapping(
                    field,
                    source="cv_profile",
                    path="headline",
                    confidence=0.72,
                    reason="headline_field",
                )
            )
        elif "remote" in text:
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="remote_level",
                    confidence=0.66,
                    reason="remote_preference_field",
                )
            )
        elif any(marker in text for marker in ("preferred location", "work location")):
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="onsite_zones",
                    confidence=0.62,
                    reason="work_location_preference_field",
                )
            )
        elif any(marker in text for marker in ("first name", "firstname")):
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="first_name",
                    confidence=0.92,
                    reason="identity_first_name_field",
                )
            )
        elif any(marker in text for marker in ("last name", "lastname")):
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="last_name",
                    confidence=0.90,
                    reason="identity_last_name_field",
                )
            )
        elif "full name" in text:
            mappings.append(_manual(field, "identity_full_name_no_single_field"))
        elif "email" in text:
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="email",
                    confidence=0.95,
                    reason="identity_email_field",
                )
            )
        elif "phone" in text:
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="phone",
                    confidence=0.88,
                    reason="identity_phone_field",
                )
            )
        elif "address" in text:
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="address",
                    confidence=0.72,
                    reason="identity_address_field",
                )
            )
        elif "linkedin" in text:
            mappings.append(_manual(field, "linkedin_not_in_user_profile"))
        else:
            mappings.append(_manual(field, "no_deterministic_mapping"))

    return mappings
