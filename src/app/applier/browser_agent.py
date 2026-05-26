"""Browser-using application agent proof harness.

This module is intentionally pre-submit by default. It proves that a browser
agent can reach and fill an application flow, while keeping real external
submission behind explicit consent and a separate transport boundary.
"""

from __future__ import annotations

import json
import re
import sqlite3
import time
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Protocol
from urllib.parse import urljoin, urlparse

from app.qualification.profile import get_profile


@dataclass(frozen=True, slots=True)
class BrowserField:
    selector: str
    label: str
    field_type: str = "text"
    required: bool = False
    options: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class BrowserNavigationTarget:
    selector: str
    label: str
    url: str | None = None


@dataclass(frozen=True, slots=True)
class BrowserAgentAction:
    action: str
    selector: str | None
    status: str
    detail: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BrowserAgentProofResult:
    application_id: int
    apply_url: str | None
    status: str
    submit_withheld: bool
    fields_seen: int
    fields_filled: int
    blockers: list[str]
    artifacts: dict[str, str]
    actions: list[BrowserAgentAction]
    final_url: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "application_id": self.application_id,
            "apply_url": self.apply_url,
            "final_url": self.final_url,
            "status": self.status,
            "submit_withheld": self.submit_withheld,
            "fields_seen": self.fields_seen,
            "fields_filled": self.fields_filled,
            "blockers": list(self.blockers),
            "artifacts": dict(self.artifacts),
            "actions": [action.to_dict() for action in self.actions],
        }


@dataclass(frozen=True, slots=True)
class BrowserAgentBatchResult:
    scanned: int
    browser_agent_ready: int
    blocked: int
    failed: int
    blocker_counts: dict[str, int]
    profile_completion_missing: dict[str, int]
    results: list[BrowserAgentProofResult]

    def to_dict(self) -> dict[str, object]:
        return {
            "scanned": self.scanned,
            "browser_agent_ready": self.browser_agent_ready,
            "blocked": self.blocked,
            "failed": self.failed,
            "blocker_counts": dict(self.blocker_counts),
            "profile_completion_missing": dict(self.profile_completion_missing),
            "results": [result.to_dict() for result in self.results],
        }


class BrowserSession(Protocol):
    def open(self, url: str) -> None:
        """Open the application URL."""

    def visible_fields(self) -> list[BrowserField]:
        """Return visible fillable fields."""

    def visible_navigation_targets(self) -> list[BrowserNavigationTarget]:
        """Return visible links and buttons that can advance toward a form."""

    def click(self, selector: str) -> None:
        """Click a visible link or button."""

    def current_url(self) -> str:
        """Return the current browser URL."""

    def fill(self, selector: str, value: str) -> None:
        """Fill a text-like field."""

    def attach_file(self, selector: str, path: str) -> None:
        """Attach a file to an upload field."""

    def snapshot_dom(self) -> str:
        """Return the current DOM."""

    def screenshot(self, path: str) -> None:
        """Write a screenshot to path."""

    def close(self) -> None:
        """Release browser resources."""


BrowserFactory = Callable[[int], BrowserSession]


class SeleniumBrowserSession:
    """Selenium-backed browser session.

    The Selenium import is lazy so unit tests and non-browser workflows do not
    require a local browser driver to be available.
    """

    def __init__(self, *, headless: bool = True) -> None:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options

        options = Options()
        if headless:
            options.add_argument("--headless=new")
        self._driver = webdriver.Chrome(options=options)
        self._driver.set_page_load_timeout(30)

    def open(self, url: str) -> None:
        self._driver.get(url)

    def visible_fields(self) -> list[BrowserField]:
        fields: list[BrowserField] = []
        elements = self._driver.find_elements("css selector", "input, textarea, select")
        visible_counts_by_tag: Counter[str] = Counter()
        for index, element in enumerate(elements):
            try:
                if not element.is_displayed():
                    continue
                if hasattr(element, "is_enabled") and not element.is_enabled():
                    continue
                element_id = element.get_attribute("id")
                field_type = (element.get_attribute("type") or element.tag_name or "text").lower()
                if field_type in {"hidden", "submit", "button", "reset"}:
                    continue
                tag_name = (element.tag_name or "input").lower()
                visible_counts_by_tag[tag_name] += 1
                if field_type == "file":
                    selector = _selector_for_element(element, visible_counts_by_tag[tag_name])
                else:
                    selector = _stable_selector_for_element(
                        self._driver,
                        element,
                        visible_counts_by_tag[tag_name],
                        len(fields) + 1,
                    )
                label = " ".join(
                    value
                    for value in (
                        _accessible_label_for_element(self._driver, element),
                        _contextual_label_for_element(self._driver, element),
                        element.get_attribute("aria-label"),
                        element.get_attribute("name"),
                        element_id,
                        element.get_attribute("placeholder"),
                    )
                    if value
                )
                required = bool(element.get_attribute("required"))
                options: tuple[str, ...] = ()
                if element.tag_name.lower() == "select":
                    options = tuple(
                        option.text.strip()
                        for option in element.find_elements("css selector", "option")
                        if option.text and option.text.strip()
                    )
                if field_type in {"checkbox", "radio"}:
                    value = _clean(element.get_attribute("value"))
                    options = (value,) if value else ()
            except Exception:
                continue
            fields.append(
                BrowserField(
                    selector=selector,
                    label=label or selector,
                    field_type=field_type,
                    required=required,
                    options=options,
                )
            )
        return fields

    def visible_navigation_targets(self) -> list[BrowserNavigationTarget]:
        targets: list[BrowserNavigationTarget] = []
        elements = self._driver.find_elements("css selector", "a[href], button, input[type='button']")
        for index, element in enumerate(elements):
            try:
                if not element.is_displayed():
                    continue
                selector = _selector_for_navigation_element(element, index)
                label = " ".join(
                    value
                    for value in (
                        element.text,
                        element.get_attribute("aria-label"),
                        element.get_attribute("value"),
                        element.get_attribute("title"),
                        element.get_attribute("href"),
                    )
                    if value
                ).strip()
                href = _clean(element.get_attribute("href"))
            except Exception:
                continue
            if not label:
                continue
            targets.append(
                BrowserNavigationTarget(
                    selector=selector,
                    label=label,
                    url=href,
                )
            )
        targets.extend(_javascript_navigation_targets(self._driver, start_index=len(targets) + 1))
        return targets

    def click(self, selector: str) -> None:
        element = self._driver.find_element("css selector", selector)
        try:
            self._driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center', inline: 'center'});",
                element,
            )
            element.click()
        except Exception:
            self._driver.execute_script("arguments[0].click();", element)

    def current_url(self) -> str:
        return str(self._driver.current_url or "")

    def fill(self, selector: str, value: str) -> None:
        element = self._driver.find_element("css selector", selector)
        field_type = (element.get_attribute("type") or "").lower()
        if field_type in {"checkbox", "radio"}:
            if not element.is_selected():
                try:
                    self._driver.execute_script(
                        "arguments[0].scrollIntoView({block: 'center', inline: 'center'});",
                        element,
                    )
                    element.click()
                except Exception:
                    self._driver.execute_script(
                        """
                        arguments[0].click();
                        arguments[0].dispatchEvent(new Event('input', {bubbles: true}));
                        arguments[0].dispatchEvent(new Event('change', {bubbles: true}));
                        """,
                        element,
                    )
            return
        if element.tag_name.lower() == "select":
            self._select_option(element, value)
            return
        try:
            element.clear()
            element.send_keys(value)
        except Exception:
            self._driver.execute_script(
                """
                const element = arguments[0];
                const value = arguments[1];
                if (element.disabled || element.readOnly) {
                  throw new Error('element_not_editable');
                }
                element.scrollIntoView({block: 'center', inline: 'center'});
                element.value = value;
                element.dispatchEvent(new Event('input', {bubbles: true}));
                element.dispatchEvent(new Event('change', {bubbles: true}));
                """,
                element,
                value,
            )

    def attach_file(self, selector: str, path: str) -> None:
        self._driver.find_element("css selector", selector).send_keys(path)

    def snapshot_dom(self) -> str:
        return str(self._driver.page_source or "")

    def screenshot(self, path: str) -> None:
        self._driver.save_screenshot(path)

    def close(self) -> None:
        self._driver.quit()

    def _select_option(self, element: object, value: str) -> None:
        from selenium.webdriver.support.ui import Select

        select = Select(element)
        candidates = _select_value_candidates(value)
        for candidate in candidates:
            try:
                select.select_by_visible_text(candidate)
                return
            except Exception:
                pass
            try:
                select.select_by_value(candidate)
                return
            except Exception:
                pass
        for option in select.options:
            text = (option.text or "").strip()
            option_value = (option.get_attribute("value") or "").strip()
            haystack = f"{text} {option_value}".lower()
            if any(candidate.lower() in haystack for candidate in candidates):
                option.click()
                return
        raise ValueError(f"no selectable option matching {value!r}")


def _selector_for_element(element: object, tag_index: int) -> str:
    get_attribute = getattr(element, "get_attribute")
    element_id = get_attribute("id")
    if element_id:
        return f"[id={json.dumps(element_id)}]"
    name = get_attribute("name")
    value = get_attribute("value")
    field_type = (get_attribute("type") or "").lower()
    if name and field_type in {"checkbox", "radio"} and value:
        return f"[name={json.dumps(name)}][value={json.dumps(value)}]"
    if name:
        return f"[name={json.dumps(name)}]"
    tag_name = getattr(element, "tag_name", "input") or "input"
    return f"{tag_name}:nth-of-type({tag_index})"


def _stable_selector_for_element(
    driver: object,
    element: object,
    tag_index: int,
    field_index: int,
) -> str:
    selector = _selector_for_element(element, tag_index)
    if "nth-of-type" not in selector:
        return selector
    token = f"fjc-field-{field_index}"
    execute_script = getattr(driver, "execute_script", None)
    if execute_script is None:
        return selector
    try:
        execute_script("arguments[0].setAttribute('data-fjc-browser-field', arguments[1]);", element, token)
    except Exception:
        return selector
    return f"[data-fjc-browser-field={json.dumps(token)}]"


def _selector_for_navigation_element(element: object, index: int) -> str:
    get_attribute = getattr(element, "get_attribute")
    element_id = get_attribute("id")
    if element_id:
        return f"[id={json.dumps(element_id)}]"
    name = get_attribute("name")
    if name:
        return f"[name={json.dumps(name)}]"
    href = get_attribute("href")
    if href:
        return f"[href={json.dumps(href)}]"
    tag_name = getattr(element, "tag_name", "button") or "button"
    return f"{tag_name}:nth-of-type({index + 1})"


def _javascript_navigation_targets(driver: object, *, start_index: int) -> list[BrowserNavigationTarget]:
    execute_script = getattr(driver, "execute_script", None)
    if execute_script is None:
        return []
    try:
        raw_targets = execute_script(
            """
            const candidates = Array.from(document.querySelectorAll(
              '[role="button"],[onclick],[tabindex],summary,[data-testid],[data-qa]'
            ));
            const results = [];
            for (const element of candidates) {
              if (!(element instanceof HTMLElement)) {
                continue;
              }
              const rect = element.getBoundingClientRect();
              const style = window.getComputedStyle(element);
              if (
                rect.width <= 0 ||
                rect.height <= 0 ||
                style.visibility === 'hidden' ||
                style.display === 'none' ||
                element.closest('script,style,noscript')
              ) {
                continue;
              }
              const text = [
                element.innerText,
                element.textContent,
                element.getAttribute('aria-label'),
                element.getAttribute('title'),
                element.getAttribute('data-testid'),
                element.getAttribute('data-qa')
              ].filter(Boolean).join(' ').trim();
              if (!text) {
                continue;
              }
              const hrefElement = element.closest('a[href]');
              const href = hrefElement ? hrefElement.href : '';
              results.push({element, text, href});
            }
            return results.slice(0, 80).map((item, index) => {
              const token = `fjc-nav-${index + arguments[0]}`;
              item.element.setAttribute('data-fjc-browser-nav', token);
              return {
                selector: `[data-fjc-browser-nav="${token}"]`,
                label: item.text,
                url: item.href || null
              };
            });
            """,
            start_index,
        )
    except Exception:
        return []
    targets: list[BrowserNavigationTarget] = []
    if not isinstance(raw_targets, list):
        return targets
    seen: set[tuple[str, str | None]] = set()
    for item in raw_targets:
        if not isinstance(item, dict):
            continue
        selector = _clean(item.get("selector"))
        label = _clean(item.get("label"))
        url = _clean(item.get("url"))
        if not selector or not label:
            continue
        key = (label, url)
        if key in seen:
            continue
        seen.add(key)
        targets.append(BrowserNavigationTarget(selector=selector, label=label, url=url))
    return targets


def _accessible_label_for_element(driver: object, element: object) -> str | None:
    get_attribute = getattr(element, "get_attribute")
    texts: list[str] = []
    aria_labelledby = _clean(get_attribute("aria-labelledby"))
    if aria_labelledby:
        for label_id in aria_labelledby.split():
            try:
                label_element = driver.find_element("css selector", f"[id={json.dumps(label_id)}]")
                text = _clean(getattr(label_element, "text", None))
                if text:
                    texts.append(text)
            except Exception:
                continue
    element_id = _clean(get_attribute("id"))
    if element_id:
        try:
            label_element = driver.find_element("css selector", f"label[for={json.dumps(element_id)}]")
            text = _clean(getattr(label_element, "text", None))
            if text:
                texts.append(text)
        except Exception:
            pass
    if not texts:
        return None
    return " ".join(texts)


def _contextual_label_for_element(driver: object, element: object) -> str | None:
    execute_script = getattr(driver, "execute_script", None)
    if execute_script is None:
        return None
    try:
        text = execute_script(
            """
            const element = arguments[0];
            const choiceTypes = ['checkbox', 'radio'];
            const isChoice = choiceTypes.includes((element.getAttribute('type') || '').toLowerCase());
            const container = isChoice
              ? element.closest('.application-question,.custom-question,.form-group,.field,[role="group"]')
              : element.closest('label,.application-question,.custom-question,.form-group,.field,[role="group"],li');
            if (!container) {
              return '';
            }
            const clone = container.cloneNode(true);
            clone.querySelectorAll('input,textarea,select,option,script,style').forEach((node) => {
              node.remove();
            });
            return clone.innerText || clone.textContent || '';
            """,
            element,
        )
    except Exception:
        return None
    return _clean(text)


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _select_value_candidates(value: str) -> tuple[str, ...]:
    if value == "DECLINE_TO_SELF_IDENTIFY":
        return (
            "Decline to self-identify",
            "I don't wish to answer",
            "I do not wish to answer",
            "Prefer not to say",
            "Prefer not to answer",
            "No answer",
        )
    return (value,)


def _load_application_context(
    connection: sqlite3.Connection,
    application_id: int,
) -> dict[str, object] | None:
    row = connection.execute(
        """
        SELECT
            a.id,
            a.company_id,
            a.job_opening_id,
            a.cover_letter_body,
            at.apply_url,
            c.name AS company_name,
            jo.raw_title,
            jo.normalized_title
        FROM applications a
        JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        LEFT JOIN application_targets at ON at.id = a.application_target_id
        WHERE a.id = ?;
        """,
        (application_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "application_id": int(row[0]),
        "company_id": int(row[1]),
        "job_opening_id": row[2],
        "cover_letter_body": _clean(row[3]),
        "apply_url": _clean(row[4]),
        "company_name": _clean(row[5]),
        "raw_title": _clean(row[6]),
        "normalized_title": _clean(row[7]),
    }


def _field_value(
    field: BrowserField,
    *,
    profile: object,
    context: dict[str, object],
    cv_file_path: str | None,
    cover_letter_file_path: str | None,
) -> tuple[str | None, str | None]:
    label = field.label.lower()
    first_name = _clean(getattr(profile, "first_name", None))
    last_name = _clean(getattr(profile, "last_name", None))
    email = _clean(getattr(profile, "email", None))
    phone = _clean(getattr(profile, "phone", None))
    address = _clean(getattr(profile, "address", None))
    onsite_zones = list(getattr(profile, "onsite_zones", None) or [])
    full_name = " ".join(part for part in (first_name, last_name) if part) or None

    if field.field_type == "file":
        if "cover" in label or "motivation" in label or "letter" in label:
            if cover_letter_file_path:
                return cover_letter_file_path, None
            return None, "missing_cover_letter_file"
        if cv_file_path:
            return cv_file_path, None
        return None, "missing_cv_file"
    if any(token in label for token in ("resume", "cv")):
        if cv_file_path:
            return cv_file_path, None
        return None, "missing_cv_file"
    if "email" in label:
        return email, None if email else "missing_email"
    if "first" in label and "name" in label:
        return first_name, None if first_name else "missing_first_name"
    if "last" in label and "name" in label:
        return last_name, None if last_name else "missing_last_name"
    if "name" in label:
        return full_name, None if full_name else "missing_name"
    if "phone" in label or "mobile" in label:
        return phone, None if phone else "missing_phone"
    if _is_work_authorization_question(label):
        return "Yes", None
    if _is_visa_sponsorship_question(label):
        return "No", None
    if _is_salary_expectation_question(label):
        return "Open to discussion", None
    if "country" in label:
        country = _profile_country(onsite_zones, address)
        return country, None if country else "missing_country"
    if "city" in label:
        city = _profile_city(onsite_zones, address)
        return city, None if city else "missing_location"
    if "location" in label:
        location = address or _profile_city(onsite_zones, address) or _profile_country(onsite_zones, address)
        return location, None if location else "missing_location"
    if _is_eeo_or_demographic_field(label):
        return "DECLINE_TO_SELF_IDENTIFY", None
    if "cover" in label or "motivation" in label or "message" in label:
        value = _clean(context.get("cover_letter_body"))
        return value, None if value else "missing_cover_letter"
    if _is_agentic_ai_experience_question(label):
        value = _agentic_ai_experience_answer(context)
        return value, None if value else "manual_required"
    if "linkedin" in label:
        value = _clean(getattr(profile, "linkedin_url", None))
        return value, None if value else "missing_linkedin"
    if "github" in label:
        value = _clean(getattr(profile, "github_url", None)) or _github_url_from_profile(profile)
        return value, None if value else "missing_github"
    if "portfolio" in label or "website" in label:
        value = _clean(getattr(profile, "portfolio_url", None))
        return value, None if value else "missing_portfolio"
    if field.field_type == "checkbox":
        return None, "manual_required"
    return None, "manual_required"


def _strict_safety_blocker(field: BrowserField, blocker: str | None) -> str | None:
    label = field.label.lower()
    field_type = field.field_type.lower()
    if field_type == "password" or "password" in label:
        return "account_password_required"
    if any(token in label for token in ("captcha", "recaptcha", "verification", "otp", "2fa")):
        return "captcha_or_verification_required"
    if any(token in label for token in ("payment", "billing", "card number")):
        return "payment_required"
    if any(token in label for token in ("create account", "sign up", "signup", "login", "log in")):
        return "account_required"
    if blocker == "manual_required" and field.required:
        return "manual_required"
    return None


def _profile_country(onsite_zones: list[str], address: str | None) -> str | None:
    values = [*(onsite_zones or []), address or ""]
    if any("france" in value.lower() for value in values):
        return "France"
    return None


def _profile_city(onsite_zones: list[str], address: str | None) -> str | None:
    for value in onsite_zones:
        cleaned = _clean(value)
        if cleaned and cleaned.lower() not in {"france", "remote", "worldwide"}:
            return cleaned
    if address:
        return address
    return None


def _github_url_from_profile(profile: object) -> str | None:
    username = _clean(getattr(profile, "github_username", None))
    if not username:
        return None
    if username.startswith(("http://", "https://")):
        return username
    return f"https://github.com/{username}"


def _is_eeo_or_demographic_field(label: str) -> bool:
    return any(
        token in label
        for token in (
            "disability",
            "ethnicity",
            "gender",
            "hispanic",
            "race",
            "veteran",
        )
    )


def _is_agentic_ai_experience_question(label: str) -> bool:
    return (
        "agentic ai" in label
        or ("ai experience" in label and "scratch" in label)
        or ("ai agent" in label and "scratch" in label)
    )


def _is_work_authorization_question(label: str) -> bool:
    return (
        "legal right to work" in label
        or "authorized to work" in label
        or "authorised to work" in label
        or "work authorization" in label
        or "work authorisation" in label
    )


def _is_visa_sponsorship_question(label: str) -> bool:
    return (
        "visa sponsorship" in label
        or "require sponsorship" in label
        or "requires sponsorship" in label
        or "need sponsorship" in label
    )


def _is_salary_expectation_question(label: str) -> bool:
    return "salary expectation" in label or "salary expectations" in label


def _agentic_ai_experience_answer(context: dict[str, object]) -> str | None:
    cover_letter = _clean(context.get("cover_letter_body")) or ""
    evidence = cover_letter.lower()
    if not any(token in evidence for token in ("agent", "ai", "llm", "automation")):
        return None
    return (
        "Yes. My application materials describe hands-on AI automation work, "
        "including agentic workflows with LLM/tool orchestration built from scratch."
    )


def _artifact_path(output_dir: Path, name: str) -> str:
    return str((output_dir / name).resolve())


REQUIRED_PROOF_ARTIFACTS = (
    "dom_before",
    "screenshot_before",
    "dom_after",
    "screenshot_after",
    "action_log",
    "proof_result",
)
BLOCKING_UNFILLED_DETAILS = (
    "manual_required",
    "missing_cv_file",
    "missing_email",
    "missing_first_name",
    "missing_last_name",
    "missing_name",
    "missing_phone",
    "missing_country",
    "missing_location",
    "missing_cover_letter",
    "missing_cover_letter_file",
    "missing_linkedin",
    "missing_github",
    "missing_portfolio",
)
MAX_NAVIGATION_STEPS = 2
BROWSER_PROOF_MAX_ATTEMPTS = 2
NAVIGATION_ACCEPT_TOKENS = (
    "apply",
    "application",
    "candidature",
    "candidater",
    "postuler",
    "submit",
    "job",
    "jobs",
    "position",
    "positions",
    "role",
    "career",
    "careers",
    "openings",
    "recruit",
    "vaga",
    "vagas",
)
NAVIGATION_REJECT_TOKENS = (
    "account",
    "captcha",
    "cookie",
    "login",
    "log in",
    "privacy",
    "sign in",
    "signin",
    "signup",
    "terms",
)
KNOWN_ATS_HOST_TOKENS = (
    "ashbyhq.com",
    "greenhouse.io",
    "lever.co",
    "personio.com",
    "smartrecruiters.com",
    "teamtailor.com",
    "welcomekit.co",
    "workable.com",
    "inhire.app",
)
KNOWN_APPLICATION_FORM_HOST_TOKENS = (
    "docs.google.com",
    "forms.gle",
)
FIELD_DISCOVERY_WAIT_SECONDS = 2.0
FIELD_DISCOVERY_POLL_SECONDS = 0.25


def is_browser_agent_ready(result: BrowserAgentProofResult) -> bool:
    """Return True only when the proof can count as browser-agent-ready."""

    if result.status != "pre_submit_ready":
        return False
    if not result.submit_withheld:
        return False
    if result.blockers:
        return False
    if result.fields_seen <= 0 or result.fields_filled <= 0:
        return False
    if any(action.action == "submit" and action.status != "withheld" for action in result.actions):
        return False
    if any(
        action.status == "skipped" and action.detail in BLOCKING_UNFILLED_DETAILS
        for action in result.actions
    ):
        return False
    return all(
        key in result.artifacts and Path(result.artifacts[key]).exists()
        for key in REQUIRED_PROOF_ARTIFACTS
    )


def _browser_proof_candidate_ids(
    connection: sqlite3.Connection,
    *,
    limit: int | None,
) -> list[int]:
    sql = """
        SELECT a.id
        FROM applications a
        JOIN application_targets at ON at.id = a.application_target_id
        WHERE a.status = 'draft'
          AND a.cover_letter_body IS NOT NULL
          AND a.cover_letter_body != ''
          AND at.apply_url IS NOT NULL
          AND at.apply_url != ''
        ORDER BY a.id ASC
    """
    parameters: tuple[object, ...] = ()
    if limit is not None:
        sql += " LIMIT ?"
        parameters = (limit,)
    return [int(row[0]) for row in connection.execute(sql, parameters).fetchall()]


def run_browser_application_proof_batch(
    connection: sqlite3.Connection,
    *,
    output_dir: str | Path,
    browser_factory: BrowserFactory,
    limit: int | None = None,
    cv_file_path: str | None = None,
    letter_dir: str | Path | None = None,
) -> BrowserAgentBatchResult:
    """Run browser-agent proofs across draft applications with apply URLs."""

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    results: list[BrowserAgentProofResult] = []
    blocker_counts: Counter[str] = Counter()
    profile_completion_missing: Counter[str] = Counter()
    failed = 0

    for application_id in _browser_proof_candidate_ids(connection, limit=limit):
        result: BrowserAgentProofResult | None = None
        last_exception: Exception | None = None
        for attempt in range(1, BROWSER_PROOF_MAX_ATTEMPTS + 1):
            try:
                result = run_browser_application_proof(
                    connection,
                    application_id,
                    output_dir=output / str(application_id),
                    browser=browser_factory(application_id),
                    cv_file_path=cv_file_path,
                    cover_letter_file_path=_cover_letter_file_for_application(
                        letter_dir,
                        application_id,
                    ),
                    allow_submit=False,
                )
                break
            except Exception as exc:
                last_exception = exc
                if attempt < BROWSER_PROOF_MAX_ATTEMPTS:
                    continue
        if result is None:
            failed += 1
            error_name = last_exception.__class__.__name__ if last_exception else "UnknownError"
            result = BrowserAgentProofResult(
                application_id=application_id,
                apply_url=None,
                status="blocked",
                submit_withheld=True,
                fields_seen=0,
                fields_filled=0,
                blockers=[f"browser_proof_failed:{error_name}"],
                artifacts={},
                actions=[],
            )
        results.append(result)
        if not is_browser_agent_ready(result):
            if result.blockers:
                for blocker in result.blockers:
                    reason = _blocker_reason(blocker)
                    blocker_counts[reason] += 1
                    if _is_profile_completion_reason(reason):
                        profile_completion_missing[reason] += 1
            elif _unfilled_blocker_reasons(result):
                for reason in _unfilled_blocker_reasons(result):
                    blocker_counts[reason] += 1
                    if _is_profile_completion_reason(reason):
                        profile_completion_missing[reason] += 1
            elif result.status != "pre_submit_ready":
                blocker_counts[result.status] += 1
            else:
                blocker_counts["not_browser_agent_ready"] += 1

    ready = sum(1 for result in results if is_browser_agent_ready(result))
    return BrowserAgentBatchResult(
        scanned=len(results),
        browser_agent_ready=ready,
        blocked=len(results) - ready,
        failed=failed,
        blocker_counts=dict(blocker_counts),
        profile_completion_missing=dict(profile_completion_missing),
        results=results,
    )


def _blocker_reason(blocker: str) -> str:
    if ":" not in blocker:
        return blocker
    return blocker.rsplit(":", 1)[1]


def _is_profile_completion_reason(reason: str) -> bool:
    return reason in {
        "missing_country",
        "missing_github",
        "missing_linkedin",
        "missing_location",
        "missing_portfolio",
    }


def _unfilled_blocker_reasons(result: BrowserAgentProofResult) -> list[str]:
    return [
        action.detail
        for action in result.actions
        if action.status == "skipped" and action.detail in BLOCKING_UNFILLED_DETAILS
    ]


def _cover_letter_file_for_application(
    letter_dir: str | Path | None,
    application_id: int,
) -> str | None:
    if letter_dir is None:
        return None
    directory = Path(letter_dir)
    if not directory.exists():
        return None
    matches = sorted(directory.glob(f"application-{application_id:04d}-*.txt"))
    if not matches:
        return None
    return str(matches[0].resolve())


def _collect_fields_after_controlled_navigation(
    browser: BrowserSession,
    *,
    start_url: str,
    actions: list[BrowserAgentAction],
) -> list[BrowserField]:
    fields = _wait_for_visible_fields(browser)
    if fields:
        return fields
    for _step in range(MAX_NAVIGATION_STEPS):
        target, rejected = _select_navigation_target(
            browser.visible_navigation_targets(),
            current_url=browser.current_url() or start_url,
            start_url=start_url,
        )
        for rejected_target, reason in rejected:
            actions.append(
                BrowserAgentAction(
                    "navigation_reject",
                    rejected_target.selector,
                    "skipped",
                    reason,
                )
            )
        if target is None:
            return fields
        detail = _absolute_navigation_url(target.url, browser.current_url() or start_url) or target.label
        try:
            if target.url:
                browser.open(detail)
            else:
                browser.click(target.selector)
        except Exception as exc:
            actions.append(
                BrowserAgentAction(
                    "navigate",
                    target.selector,
                    "blocked",
                    f"browser_navigation_failed:{exc.__class__.__name__}",
                )
            )
            return fields
        actions.append(
            BrowserAgentAction(
                "navigate",
                target.selector,
                "ok",
                detail,
            )
        )
        fields = _wait_for_visible_fields(browser)
        if fields:
            return fields
    return fields


def _wait_for_visible_fields(
    browser: BrowserSession,
    *,
    timeout_seconds: float = FIELD_DISCOVERY_WAIT_SECONDS,
    poll_seconds: float = FIELD_DISCOVERY_POLL_SECONDS,
) -> list[BrowserField]:
    deadline = time.monotonic() + timeout_seconds
    while True:
        fields = browser.visible_fields()
        if fields:
            return fields
        if time.monotonic() >= deadline:
            return fields
        time.sleep(poll_seconds)


def _select_navigation_target(
    targets: list[BrowserNavigationTarget],
    *,
    current_url: str,
    start_url: str,
) -> tuple[BrowserNavigationTarget | None, list[tuple[BrowserNavigationTarget, str]]]:
    rejected: list[tuple[BrowserNavigationTarget, str]] = []
    accepted: list[tuple[int, BrowserNavigationTarget]] = []
    for target in targets:
        reason = _navigation_reject_reason(target, current_url=current_url, start_url=start_url)
        if reason:
            rejected.append((target, reason))
            continue
        accepted.append((_navigation_score(target), target))
    if not accepted:
        return None, rejected
    accepted.sort(key=lambda item: item[0], reverse=True)
    return accepted[0][1], rejected


def _navigation_reject_reason(
    target: BrowserNavigationTarget,
    *,
    current_url: str,
    start_url: str,
) -> str | None:
    label = target.label.lower()
    absolute_url = _absolute_navigation_url(target.url, current_url)
    parsed = urlparse(absolute_url or current_url)
    start_host = (urlparse(start_url).hostname or "").lower()
    current_host = (urlparse(current_url).hostname or "").lower()
    target_host = (parsed.hostname or "").lower()
    haystack = f"{label} {parsed.path.lower()} {parsed.netloc.lower()}"
    if _is_known_application_form_host(target_host):
        return None
    if any(token in haystack for token in NAVIGATION_REJECT_TOKENS):
        return "navigation_rejected_account_or_policy"
    if not any(token in haystack for token in NAVIGATION_ACCEPT_TOKENS):
        return "navigation_rejected_no_apply_intent"
    same_navigation_context = target_host in {start_host, current_host}
    if target_host and not same_navigation_context and not _is_known_ats_host(target_host):
        return "navigation_rejected_external_host"
    return None


def _navigation_score(target: BrowserNavigationTarget) -> int:
    haystack = f"{target.label} {target.url or ''}".lower()
    score = 0
    for token in ("apply", "postuler", "candidature", "application"):
        if token in haystack:
            score += 10
    if any(token in haystack for token in KNOWN_APPLICATION_FORM_HOST_TOKENS):
        score += 9
    for token in ("job", "jobs", "career", "careers", "opening"):
        if token in haystack:
            score += 3
    return score


def _absolute_navigation_url(url: str | None, current_url: str) -> str | None:
    if not url:
        return None
    return urljoin(current_url, url)


def _is_known_ats_host(host: str) -> bool:
    return any(host == token or host.endswith(f".{token}") for token in KNOWN_ATS_HOST_TOKENS)


def _is_known_application_form_host(host: str) -> bool:
    return any(
        host == token or host.endswith(f".{token}")
        for token in KNOWN_APPLICATION_FORM_HOST_TOKENS
    )


def run_browser_application_proof(
    connection: sqlite3.Connection,
    application_id: int,
    *,
    output_dir: str | Path,
    browser: BrowserSession,
    cv_file_path: str | None = None,
    cover_letter_file_path: str | None = None,
    allow_submit: bool = False,
) -> BrowserAgentProofResult:
    """Run a browser-agent dry proof for one application.

    The harness never clicks final submit. ``allow_submit`` is recorded for
    future wiring but currently still results in a pre-submit proof only.
    """

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    actions: list[BrowserAgentAction] = []
    artifacts: dict[str, str] = {}
    blockers: list[str] = []

    context = _load_application_context(connection, application_id)
    if context is None:
        return BrowserAgentProofResult(
            application_id=application_id,
            apply_url=None,
            status="blocked",
            submit_withheld=True,
            fields_seen=0,
            fields_filled=0,
            blockers=["application_not_found"],
            artifacts={},
            actions=[],
        )

    apply_url = _clean(context.get("apply_url"))
    if not apply_url:
        return BrowserAgentProofResult(
            application_id=application_id,
            apply_url=None,
            status="blocked",
            submit_withheld=True,
            fields_seen=0,
            fields_filled=0,
            blockers=["missing_apply_url"],
            artifacts={},
            actions=[],
        )

    profile = get_profile(connection)
    normalized_cv_file_path = (
        str(Path(cv_file_path).resolve()) if cv_file_path else None
    )
    normalized_cover_letter_file_path = (
        str(Path(cover_letter_file_path).resolve()) if cover_letter_file_path else None
    )
    fields_filled = 0
    final_url = apply_url
    try:
        browser.open(apply_url)
        actions.append(BrowserAgentAction("open", None, "ok", apply_url))

        before_dom_path = _artifact_path(output, "dom_before.html")
        Path(before_dom_path).write_text(browser.snapshot_dom(), encoding="utf-8")
        artifacts["dom_before"] = before_dom_path
        before_screenshot = _artifact_path(output, "screenshot_before.png")
        browser.screenshot(before_screenshot)
        artifacts["screenshot_before"] = before_screenshot

        fields = _collect_fields_after_controlled_navigation(
            browser,
            start_url=apply_url,
            actions=actions,
        )
        if not fields:
            blockers.append("no_visible_fields")
        for field in fields:
            value, blocker = _field_value(
                field,
                profile=profile,
                context=context,
                cv_file_path=normalized_cv_file_path,
                cover_letter_file_path=normalized_cover_letter_file_path,
            )
            strict_blocker = _strict_safety_blocker(field, blocker)
            if strict_blocker:
                blockers.append(f"{field.selector}:{strict_blocker}")
                actions.append(
                    BrowserAgentAction("fill", field.selector, "blocked", strict_blocker)
                )
                continue
            if blocker and field.required:
                blockers.append(f"{field.selector}:{blocker}")
                actions.append(
                    BrowserAgentAction("fill", field.selector, "blocked", blocker)
                )
                continue
            if not value:
                if blocker in {"missing_cv_file", "missing_cover_letter_file"}:
                    blockers.append(f"{field.selector}:{blocker}")
                    detail = blocker
                elif blocker in BLOCKING_UNFILLED_DETAILS and field.required:
                    blockers.append(f"{field.selector}:{blocker}")
                    detail = blocker
                elif blocker in BLOCKING_UNFILLED_DETAILS:
                    detail = f"optional_unfilled:{blocker}"
                else:
                    detail = blocker or "no_value"
                actions.append(
                    BrowserAgentAction("fill", field.selector, "skipped", detail)
                )
                continue
            if field.field_type in {"checkbox", "radio"} and field.options and value not in field.options:
                actions.append(
                    BrowserAgentAction(
                        "fill",
                        field.selector,
                        "skipped",
                        f"non_matching_option:{value}",
                    )
                )
                continue
            if field.field_type == "file":
                try:
                    browser.attach_file(field.selector, value)
                except Exception as exc:
                    blocker = f"browser_attach_failed:{exc.__class__.__name__}"
                    blockers.append(f"{field.selector}:{blocker}")
                    actions.append(
                        BrowserAgentAction("attach_file", field.selector, "blocked", blocker)
                    )
                    continue
                actions.append(BrowserAgentAction("attach_file", field.selector, "ok", value))
            else:
                try:
                    browser.fill(field.selector, value)
                except Exception as exc:
                    blocker = f"browser_fill_failed:{exc.__class__.__name__}"
                    blockers.append(f"{field.selector}:{blocker}")
                    actions.append(
                        BrowserAgentAction("fill", field.selector, "blocked", blocker)
                    )
                    continue
                actions.append(BrowserAgentAction("fill", field.selector, "ok", _redact(value)))
            fields_filled += 1

        after_dom_path = _artifact_path(output, "dom_after.html")
        Path(after_dom_path).write_text(browser.snapshot_dom(), encoding="utf-8")
        artifacts["dom_after"] = after_dom_path
        after_screenshot = _artifact_path(output, "screenshot_after.png")
        browser.screenshot(after_screenshot)
        artifacts["screenshot_after"] = after_screenshot
        final_url = browser.current_url() or apply_url
    finally:
        browser.close()

    actions.append(
        BrowserAgentAction(
            "submit",
            None,
            "withheld",
            "explicit submission is not executed by the proof harness"
            if not allow_submit
            else "allow_submit recorded; execution still withheld in proof harness",
        )
    )
    action_log_path = _artifact_path(output, "action_log.json")
    Path(action_log_path).write_text(
        json.dumps([action.to_dict() for action in actions], ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    artifacts["action_log"] = action_log_path

    status = "pre_submit_ready" if not blockers else "blocked"
    result = BrowserAgentProofResult(
        application_id=application_id,
        apply_url=apply_url,
        status=status,
        submit_withheld=True,
        fields_seen=len(fields),
        fields_filled=fields_filled,
        blockers=blockers,
        artifacts=artifacts,
        actions=actions,
        final_url=final_url,
    )
    result_path = _artifact_path(output, "proof_result.json")
    Path(result_path).write_text(
        json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    artifacts["proof_result"] = result_path
    return result


def _redact(value: str) -> str:
    if "@" in value:
        return re.sub(r"(^.).*(@.*$)", r"\1***\2", value)
    if len(value) > 80:
        return value[:77] + "..."
    return value
