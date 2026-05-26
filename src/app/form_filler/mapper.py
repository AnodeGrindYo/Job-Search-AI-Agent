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
    map to the application record; the later fill-plan stage provides that
    application-specific context.
    """
    mappings: list[FieldMapping] = []
    for field in fields:
        text = _field_text(field)

        if any(marker in text for marker in ("password", "captcha", "token", "cookie", "session")):
            mappings.append(_manual(field, "secret_or_challenge_field_not_mapped"))
        elif (
            "cover" in text
            or "motivation" in text
            or (text.startswith("message ") and ("textarea" in text or " text" in text))
        ):
            mappings.append(
                _mapping(
                    field,
                    source="application",
                    path="cover_letter_body",
                    confidence=0.88,
                    reason="cover_letter_field",
                )
            )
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
        elif "linkedin" in text:
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="linkedin_url",
                    confidence=0.82,
                    reason="linkedin_url_field",
                )
            )
        elif "github" in text:
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="github_username",
                    confidence=0.78,
                    reason="github_profile_field",
                )
            )
        elif any(marker in text for marker in ("portfolio", "website", "personal site")):
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="portfolio_url",
                    confidence=0.78,
                    reason="portfolio_url_field",
                )
            )
        elif any(
            marker in text
            for marker in (
                "skills",
                "technologies",
                "stack",
                "python",
                "javascript",
                "typescript",
                "rest api",
                "rest apis",
                "graphql",
                "scripting language",
            )
        ):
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
        elif "where did you hear" in text or "how did you hear" in text:
            mappings.append(
                _mapping(
                    field,
                    source="constant",
                    path="source_attribution",
                    confidence=0.84,
                    reason="source_attribution_field",
                )
            )
        elif any(marker in text for marker in ("expected annual salary", "salary expectation", "desired salary")):
            mappings.append(
                _mapping(
                    field,
                    source="constant",
                    path="compensation_open_to_discussion",
                    confidence=0.7,
                    reason="compensation_expectation_text_field",
                )
            )
        elif any(marker in text for marker in ("disability status", "veteran status", "gender", "race", "ethnicity")):
            mappings.append(
                _mapping(
                    field,
                    source="constant",
                    path="decline_self_identification",
                    confidence=0.74,
                    reason="eeo_self_identification_field",
                )
            )
        elif any(marker in text for marker in ("current country", "country of residence", "country in which you are located")):
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="country",
                    confidence=0.76,
                    reason="profile_country_field",
                )
            )
        elif any(marker in text for marker in ("currently based", "current location", "your location", "location")):
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="primary_location",
                    confidence=0.72,
                    reason="profile_location_field",
                )
            )
        elif "preferred" in text and "name" in text:
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="full_name",
                    confidence=0.78,
                    reason="identity_preferred_name_field",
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
        elif "full name" in text or text.strip() in {"name text", "name"} or (
            text.startswith("name ") and " text" in text
        ):
            mappings.append(
                _mapping(
                    field,
                    source="user_profile",
                    path="full_name",
                    confidence=0.88,
                    reason="identity_full_name_field",
                )
            )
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
        else:
            mappings.append(_manual(field, "no_deterministic_mapping"))

    return mappings
