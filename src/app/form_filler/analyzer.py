"""Deterministic analysis of supplied application form evidence."""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from bs4 import BeautifulSoup
from bs4.element import Tag

from .mapper import FieldMapping, map_form_fields


SECRET_FIELD_MARKERS = frozenset(
    {"password", "passwd", "token", "cookie", "session", "secret", "captcha"}
)
SKIPPED_INPUT_TYPES = frozenset({"hidden", "submit", "button", "reset", "image"})
OPTION_INPUT_TYPES = frozenset({"radio", "checkbox"})
_SPACE_RE = re.compile(r"\s+")


class FormAnalysisError(ValueError):
    """Raised when supplied form evidence cannot be analyzed deterministically."""


@dataclass(frozen=True, slots=True)
class FormField:
    name: str
    label: str | None
    input_type: str
    required: bool
    options: list[str] = field(default_factory=list)
    placeholder: str | None = None
    autocomplete: str | None = None
    source_locator: str | None = None
    confidence_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class FormAnalysisResult:
    platform: str
    source_url: str
    form_signature: str
    form_name: str | None
    confidence_score: float
    fields: list[FormField]
    mappings: list[FieldMapping]
    warnings: list[str] = field(default_factory=list)

    def fields_payload(self) -> list[dict[str, Any]]:
        return [field.to_dict() for field in self.fields]

    def mapping_payload(self) -> dict[str, dict[str, object]]:
        return {mapping.field_name: mapping.to_dict() for mapping in self.mappings}

    def to_template_payload(self) -> dict[str, Any]:
        return {
            "platform": self.platform,
            "source_url": self.source_url,
            "form_signature": self.form_signature,
            "form_name": self.form_name,
            "confidence_score": self.confidence_score,
            "fields": self.fields_payload(),
            "mapping": self.mapping_payload(),
            "warnings": list(self.warnings),
        }


def _normalize_space(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = _SPACE_RE.sub(" ", value).strip()
    return normalized or None


def _normalize_identifier(value: str | None) -> str | None:
    value = _normalize_space(value)
    if value is None:
        return None
    normalized = re.sub(r"[^a-zA-Z0-9_.:-]+", "_", value).strip("_").lower()
    return normalized or None


def _tag_attr(tag: Tag, name: str) -> str | None:
    value = tag.get(name)
    if value is None:
        return None
    if isinstance(value, list):
        value = " ".join(str(item) for item in value)
    return _normalize_space(str(value))


def _label_for(control: Tag, soup: BeautifulSoup) -> str | None:
    control_id = _tag_attr(control, "id")
    if control_id:
        label = soup.find("label", attrs={"for": control_id})
        if isinstance(label, Tag):
            text = _normalize_space(label.get_text(" "))
            if text:
                return text

    parent = control.parent
    while isinstance(parent, Tag):
        if parent.name == "label":
            text = _normalize_space(parent.get_text(" "))
            if text:
                return text
        parent = parent.parent

    for attr in ("aria-label", "title", "placeholder"):
        value = _tag_attr(control, attr)
        if value:
            return value
    return _tag_attr(control, "name") or _tag_attr(control, "id")


def _field_name(control: Tag, label: str | None, index: int) -> str:
    for attr in ("name", "id", "aria-label", "placeholder"):
        identifier = _normalize_identifier(_tag_attr(control, attr))
        if identifier:
            return identifier
    return _normalize_identifier(label) or f"field_{index:03d}"


def _input_type(control: Tag) -> str:
    if control.name == "select":
        return "select"
    if control.name == "textarea":
        return "textarea"
    return (_tag_attr(control, "type") or "text").lower()


def _is_required(control: Tag) -> bool:
    return control.has_attr("required") or (_tag_attr(control, "aria-required") or "").lower() == "true"


def _options_from_select(control: Tag) -> list[str]:
    options: list[str] = []
    for option in control.find_all("option"):
        if not isinstance(option, Tag):
            continue
        value = _normalize_space(option.get_text(" ")) or _tag_attr(option, "value")
        if value and value not in options:
            options.append(value)
    return options


def _control_text(name: str, label: str | None, input_type: str) -> str:
    return " ".join(value.lower() for value in (name, label, input_type) if value)


def _is_secret_or_challenge(name: str, label: str | None, input_type: str) -> bool:
    text = _control_text(name, label, input_type)
    return input_type == "password" or any(marker in text for marker in SECRET_FIELD_MARKERS)


def _is_hidden_technical_control(control: Tag) -> bool:
    return (
        _tag_attr(control, "aria-hidden") == "true"
        or _tag_attr(control, "tabindex") == "-1"
        or "requiredinput" in (_tag_attr(control, "class") or "").lower()
    )


def _locator(control: Tag) -> str:
    parts = [control.name or "control"]
    for attr in ("name", "id", "type"):
        value = _tag_attr(control, attr)
        if value:
            parts.append(f"{attr}={value}")
    return "[" + " ".join(parts) + "]"


def _field_confidence(control: Tag, label: str | None, name: str) -> float:
    score = 0.45
    if _tag_attr(control, "name") or _tag_attr(control, "id"):
        score += 0.25
    if label:
        score += 0.2
    if _tag_attr(control, "type") or control.name in {"select", "textarea"}:
        score += 0.1
    if name.startswith("field_"):
        score -= 0.15
    return round(min(1.0, max(0.0, score)), 2)


def _option_label(control: Tag, soup: BeautifulSoup) -> str | None:
    value = _tag_attr(control, "value")
    label = _label_for(control, soup)
    return label or value


def _form_name(form: Tag, explicit_name: str | None) -> str | None:
    if explicit_name:
        return _normalize_space(explicit_name)
    for attr in ("aria-label", "name", "id", "title"):
        value = _tag_attr(form, attr)
        if value:
            return value
    heading = form.find_previous(["h1", "h2", "h3"])
    if isinstance(heading, Tag):
        return _normalize_space(heading.get_text(" "))
    return None


def _extract_fields(form: Tag, soup: BeautifulSoup) -> tuple[list[FormField], list[str]]:
    fields: list[FormField] = []
    warnings: list[str] = []
    grouped_options: dict[str, list[str]] = {}
    grouped_required: dict[str, bool] = {}
    grouped_controls: dict[str, Tag] = {}
    grouped_labels: dict[str, str | None] = {}

    controls = [
        control
        for control in form.find_all(["input", "select", "textarea"])
        if isinstance(control, Tag)
    ]
    for index, control in enumerate(controls, start=1):
        input_type = _input_type(control)
        if _is_hidden_technical_control(control):
            continue
        label = _label_for(control, soup)
        name = _field_name(control, label, index)

        if input_type in SKIPPED_INPUT_TYPES:
            continue
        if _is_secret_or_challenge(name, label, input_type):
            warnings.append(f"Skipped secret or challenge field: {name}")
            continue

        if input_type in OPTION_INPUT_TYPES:
            grouped_controls.setdefault(name, control)
            grouped_labels.setdefault(name, label)
            grouped_required[name] = grouped_required.get(name, False) or _is_required(control)
            option = _option_label(control, soup)
            if option:
                grouped_options.setdefault(name, [])
                if option not in grouped_options[name]:
                    grouped_options[name].append(option)
            continue

        options = _options_from_select(control) if input_type == "select" else []
        fields.append(
            FormField(
                name=name,
                label=label,
                input_type=input_type,
                required=_is_required(control),
                options=options,
                placeholder=_tag_attr(control, "placeholder"),
                autocomplete=_tag_attr(control, "autocomplete"),
                source_locator=_locator(control),
                confidence_score=_field_confidence(control, label, name),
            )
        )

    for name in sorted(grouped_controls):
        control = grouped_controls[name]
        label = grouped_labels[name]
        fields.append(
            FormField(
                name=name,
                label=label,
                input_type=_input_type(control),
                required=grouped_required.get(name, False),
                options=grouped_options.get(name, []),
                placeholder=_tag_attr(control, "placeholder"),
                autocomplete=_tag_attr(control, "autocomplete"),
                source_locator=_locator(control),
                confidence_score=_field_confidence(control, label, name),
            )
        )

    fields.sort(key=lambda field: field.source_locator or field.name)
    return fields, warnings


def _best_form(soup: BeautifulSoup) -> Tag:
    forms = [form for form in soup.find_all("form") if isinstance(form, Tag)]
    if not forms:
        return soup  # type: ignore[return-value]
    return max(forms, key=lambda form: len(form.find_all(["input", "select", "textarea"])))


def _signature(
    *,
    platform: str,
    source_url: str,
    form_name: str | None,
    fields: list[FormField],
) -> str:
    parts = [platform.strip().lower(), source_url.strip().lower(), form_name or ""]
    parts.extend(
        f"{field.name}:{field.input_type}:{int(field.required)}:{','.join(field.options)}"
        for field in fields
    )
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:20]
    normalized_platform = _normalize_identifier(platform) or "unknown"
    return f"{normalized_platform}:{digest}"


def _analysis_confidence(fields: list[FormField], mappings: list[FieldMapping]) -> float:
    if not fields:
        return 0.0
    field_score = sum(field.confidence_score for field in fields) / len(fields)
    mapping_score = sum(mapping.confidence_score for mapping in mappings) / len(mappings)
    return round((field_score * 0.65) + (mapping_score * 0.35), 2)


def analyze_form_structure(
    html: str,
    *,
    source_url: str,
    platform: str = "unknown",
    form_name: str | None = None,
) -> FormAnalysisResult:
    """Analyze supplied HTML form evidence without network or browser access."""
    if not html or not html.strip():
        raise FormAnalysisError("html form evidence must not be empty")

    soup = BeautifulSoup(html, "html.parser")
    form = _best_form(soup)
    fields, warnings = _extract_fields(form, soup)
    if not fields:
        raise FormAnalysisError("no supported form fields found in supplied evidence")

    resolved_form_name = _form_name(form, form_name)
    normalized_platform = _normalize_space(platform) or "unknown"
    normalized_source_url = _normalize_space(source_url) or "local-evidence"
    mappings = map_form_fields(fields)
    signature = _signature(
        platform=normalized_platform,
        source_url=normalized_source_url,
        form_name=resolved_form_name,
        fields=fields,
    )
    confidence = _analysis_confidence(fields, mappings)
    return FormAnalysisResult(
        platform=normalized_platform,
        source_url=normalized_source_url,
        form_signature=signature,
        form_name=resolved_form_name,
        confidence_score=confidence,
        fields=fields,
        mappings=mappings,
        warnings=warnings,
    )
