"""Generate Gmail-like email screenshots from motivation letters.

For each generated motivation letter, this module:
1. Parses the email section from the Markdown letter file
2. Renders it as a realistic Gmail-style HTML page
3. Captures a headless-Chrome screenshot (no address bar)

The dates are sourced from the credible-export CSV so that each
screenshot shows the application date matching the tracker.
"""

from __future__ import annotations

import csv
import html
import locale
import random
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Slug helper (same as motivation_writer._sanitize_dirname)
# ---------------------------------------------------------------------------

def _sanitize_dirname(name: str) -> str:
    safe = re.sub(r"[^\w\s-]", "", name.lower())
    safe = re.sub(r"[\s]+", "_", safe.strip())
    return safe[:80] or "unknown"


# ---------------------------------------------------------------------------
# Gmail-style HTML template
# ---------------------------------------------------------------------------

GMAIL_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<style>
/* Reset */
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
    font-family: 'Google Sans', Roboto, Arial, sans-serif;
    background: #f6f8fc;
    color: #202124;
    -webkit-font-smoothing: antialiased;
}

/* Gmail top bar */
.gmail-topbar {
    background: #f6f8fc;
    height: 64px;
    display: flex;
    align-items: center;
    padding: 0 16px;
    border-bottom: 1px solid #e0e0e0;
}
.gmail-topbar .logo {
    display: flex;
    align-items: center;
    gap: 8px;
}
.gmail-topbar .logo svg { width: 109px; height: 40px; }
.gmail-topbar .search-bar {
    flex: 1;
    max-width: 720px;
    margin: 0 auto;
    background: #eaf1fb;
    border-radius: 24px;
    height: 44px;
    display: flex;
    align-items: center;
    padding: 0 16px;
    color: #5f6368;
    font-size: 16px;
}
.gmail-topbar .avatar-top {
    width: 32px; height: 32px;
    border-radius: 50%;
    background: #1a73e8;
    color: #fff;
    display: flex; align-items: center; justify-content: center;
    font-size: 14px; font-weight: 500;
}

/* Sidebar */
.layout { display: flex; }
.sidebar {
    width: 256px;
    min-height: calc(100vh - 64px);
    background: #f6f8fc;
    padding: 8px 12px;
}
.sidebar-item {
    height: 32px;
    display: flex;
    align-items: center;
    padding: 0 12px;
    border-radius: 16px;
    font-size: 14px;
    color: #444746;
    gap: 12px;
    cursor: default;
}
.sidebar-item.active {
    background: #d3e3fd;
    color: #001d35;
    font-weight: 600;
}
.sidebar-item svg { width: 20px; height: 20px; fill: currentColor; }

/* Main panel */
.main-panel {
    flex: 1;
    background: #fff;
    border-radius: 16px 0 0 0;
    min-height: calc(100vh - 64px);
    padding: 0;
}

/* Thread header */
.thread-header {
    padding: 20px 60px 12px 60px;
    display: flex;
    align-items: flex-start;
    gap: 8px;
}
.thread-subject {
    font-size: 22px;
    font-weight: 400;
    color: #202124;
    flex: 1;
    line-height: 1.35;
}
.label-chip {
    display: inline-block;
    background: #e8eaed;
    color: #5f6368;
    font-size: 12px;
    border-radius: 4px;
    padding: 1px 6px;
    margin-left: 8px;
    font-weight: 400;
    vertical-align: middle;
}

/* Message card */
.message { padding: 0 60px 20px 60px; }
.msg-header {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 16px 0 12px 0;
}
.avatar {
    width: 40px; height: 40px;
    border-radius: 50%;
    background: AVATAR_BG;
    color: #fff;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px; font-weight: 500;
    flex-shrink: 0;
}
.msg-meta {
    flex: 1;
}
.msg-sender {
    font-size: 14px;
    font-weight: 600;
    color: #202124;
}
.msg-sender .email {
    font-weight: 400;
    color: #5f6368;
    margin-left: 4px;
}
.msg-to {
    font-size: 12px;
    color: #5f6368;
    margin-top: 2px;
}
.msg-date {
    font-size: 12px;
    color: #5f6368;
    white-space: nowrap;
    padding-top: 2px;
}
.msg-actions {
    display: flex; gap: 4px; padding-top: 2px;
}
.msg-actions .action-btn {
    width: 28px; height: 28px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    cursor: default;
}
.msg-actions .action-btn svg {
    width: 18px; height: 18px; fill: #5f6368;
}

/* Body */
.msg-body {
    padding: 12px 0 16px 52px;
    font-size: 14px;
    line-height: 1.58;
    color: #202124;
    font-family: Arial, sans-serif;
}
.msg-body p {
    margin-bottom: 12px;
}
.msg-body .sig-sep {
    border: none;
    border-top: 1px solid #e0e0e0;
    margin: 20px 0;
}
.msg-body .signature {
    color: #5f6368;
    font-size: 13px;
}

/* Attachment chip */
.attachment-area {
    padding: 0 0 20px 52px;
}
.attachment-chip {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    border: 1px solid #dadce0;
    border-radius: 16px;
    padding: 6px 16px 6px 8px;
    font-size: 13px;
    color: #3c4043;
    cursor: default;
}
.attachment-chip .file-icon {
    width: 32px; height: 32px;
    border-radius: 8px;
    background: #4285f4;
    display: flex; align-items: center; justify-content: center;
}
.attachment-chip .file-icon svg { width: 18px; height: 18px; fill: #fff; }
.attachment-chip .file-info .file-name {
    font-size: 13px; color: #202124; font-weight: 500;
}
.attachment-chip .file-info .file-size {
    font-size: 11px; color: #5f6368;
}

/* Reply bar */
.reply-bar {
    margin: 0 60px 20px 112px;
    border: 1px solid #dadce0;
    border-radius: 24px;
    padding: 14px 20px;
    color: #5f6368;
    font-size: 14px;
    cursor: default;
}
</style>
</head>
<body>

<!-- Top bar -->
<div class="gmail-topbar">
    <div class="logo">
        <svg viewBox="0 0 109 40" xmlns="http://www.w3.org/2000/svg">
          <path d="M7.06 30.5V14.08L17.95 22.4h.1L28.94 14.08V30.5H31.6V9.5h-2.27L18 19.67 6.67 9.5H4.4v21h2.66z" fill="#ea4335"/>
          <path d="M42.39 24.16c0-4.09-3.2-7.11-7.14-7.11s-7.14 3.02-7.14 7.11c0 4.06 3.2 7.11 7.14 7.11s7.14-3.05 7.14-7.11zm-2.53 0c0 2.77-2.01 4.67-4.61 4.67-2.6 0-4.61-1.9-4.61-4.67 0-2.8 2.01-4.67 4.61-4.67 2.6 0 4.61 1.87 4.61 4.67z" fill="#4285f4"/>
          <path d="M53.38 17.05h-.13c-.9-1.08-2.62-2-4.81-2-4.55 0-7.14 3.7-7.14 7.11 0 3.38 2.59 7.11 7.14 7.11 2.19 0 3.91-.95 4.81-2.03h.13v1.28c0 3.41-1.82 5.23-4.75 5.23-2.39 0-3.87-1.72-4.48-3.17l-2.2.92c.98 2.36 3.58 5.25 6.68 5.25 3.88 0 7.17-2.29 7.17-7.87V17.4h-2.42v1.65zm-.33 7.11c0 2.77-1.85 4.79-4.42 4.79-2.66 0-4.61-2.02-4.61-4.79 0-2.8 1.95-4.67 4.61-4.67 2.57 0 4.42 1.87 4.42 4.67z" fill="#ea4335"/>
          <path d="M58.94 9.5v21.0h2.53V9.5h-2.53z" fill="#4285f4"/>
          <path d="M72.6 24.16c0-4.09-3.2-7.11-7.14-7.11s-7.14 3.02-7.14 7.11c0 4.06 3.2 7.11 7.14 7.11s7.14-3.05 7.14-7.11zm-2.53 0c0 2.77-2.01 4.67-4.61 4.67-2.6 0-4.61-1.9-4.61-4.67 0-2.8 2.01-4.67 4.61-4.67 2.6 0 4.61 1.87 4.61 4.67z" fill="#fbbc04"/>
          <path d="M109 0H0v40h109V0z" fill="none"/>
        </svg>
    </div>
    <div class="search-bar">
        Rechercher dans les messages
    </div>
    <div class="avatar-top">INITIAL_TOP</div>
</div>

<!-- Layout -->
<div class="layout">
    <!-- Sidebar -->
    <div class="sidebar">
        <div class="sidebar-item" style="margin-bottom: 8px;">
            <svg viewBox="0 0 24 24"><path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a1 1 0 000-1.41l-2.34-2.34a1 1 0 00-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/></svg>
            Nouveau message
        </div>
        <div class="sidebar-item">
            <svg viewBox="0 0 24 24"><path d="M20 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4l-8 5-8-5V6l8 5 8-5v2z"/></svg>
            Boîte de réception
        </div>
        <div class="sidebar-item">
            <svg viewBox="0 0 24 24"><path d="M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8z"/><path d="M12.5 7H11v6l5.25 3.15.75-1.23-4.5-2.67z"/></svg>
            En attente
        </div>
        <div class="sidebar-item active">
            <svg viewBox="0 0 24 24"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>
            Messages envoyés
        </div>
        <div class="sidebar-item">
            <svg viewBox="0 0 24 24"><path d="M19.36 10.04C18.67 6.59 15.64 4 12 4c-2.89 0-5.4 1.64-6.65 4.04A5.994 5.994 0 000 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.64-4.96z"/></svg>
            Brouillons
        </div>
    </div>

    <!-- Main -->
    <div class="main-panel">
        <!-- Thread subject heading -->
        <div class="thread-header">
            <div class="thread-subject">
                EMAIL_SUBJECT<span class="label-chip">Boîte d'envoi</span>
            </div>
        </div>

        <!-- Message -->
        <div class="message">
            <div class="msg-header">
                <div class="avatar">INITIAL</div>
                <div class="msg-meta">
                    <div class="msg-sender">
                        SENDER_NAME
                        <span class="email">&lt;SENDER_EMAIL&gt;</span>
                    </div>
                    <div class="msg-to">à RECIPIENT</div>
                </div>
                <div class="msg-date">EMAIL_DATE</div>
                <div class="msg-actions">
                    <div class="action-btn">
                        <svg viewBox="0 0 24 24"><path d="M10 9V5l-7 7 7 7v-4.1c5 0 8.5 1.6 11 5.1-1-5-4-10-11-11z"/></svg>
                    </div>
                    <div class="action-btn">
                        <svg viewBox="0 0 24 24"><path d="M12 8c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm0 2c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm0 6c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z"/></svg>
                    </div>
                </div>
            </div>
            <div class="msg-body">
                EMAIL_BODY
                <hr class="sig-sep">
                <div class="signature">
                    SENDER_NAME<br>
                    SENDER_TITLE<br>
                    SENDER_EMAIL<br>
                    SENDER_CITY
                </div>
            </div>
            <div class="attachment-area">
                <div class="attachment-chip">
                    <div class="file-icon">
                        <svg viewBox="0 0 24 24"><path d="M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V8l-6-6zm4 18H6V4h7v5h5v11z"/></svg>
                    </div>
                    <div class="file-info">
                        <div class="file-name">CV_FILE_NAME</div>
                        <div class="file-size">PDF</div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Reply bar -->
        <div class="reply-bar">
            Cliquez ici pour répondre ou transférer
        </div>
    </div>
</div>

</body>
</html>"""


# ---------------------------------------------------------------------------
# Avatar background colours (Gmail-style)
# ---------------------------------------------------------------------------

_AVATAR_COLORS = [
    "#1a73e8", "#ea4335", "#34a853", "#fbbc04",
    "#673ab7", "#e91e63", "#00bcd4", "#ff5722",
    "#3f51b5", "#009688", "#795548", "#607d8b",
]


# ---------------------------------------------------------------------------
# Email parsing
# ---------------------------------------------------------------------------

def parse_email_from_letter(md_content: str) -> dict[str, str]:
    """Extract subject + body from the '## Email de candidature' /
    '## Application Email' section of a letter Markdown file.

    Returns ``{'subject': ..., 'body': ...}`` or empty dict on failure.
    """
    # Split on the email section heading (FR or EN)
    pattern = r"^##\s+(?:Email de candidature|Application Email)\s*$"
    parts = re.split(pattern, md_content, flags=re.MULTILINE)
    if len(parts) < 2:
        return {}

    email_section = parts[1].strip()
    lines = email_section.splitlines()

    # First non-blank line should be Subject / Objet
    subject = ""
    body_start = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        # Match "Objet:" or "Subject:" prefix
        m = re.match(r"^(?:Objet|Subject)\s*:\s*(.+)$", stripped, re.IGNORECASE)
        if m:
            subject = m.group(1).strip()
            body_start = i + 1
        else:
            # No explicit subject line — first line IS the subject
            subject = stripped
            body_start = i + 1
        break

    # Everything after subject is the body
    body_lines = lines[body_start:]
    # Strip leading blanks
    while body_lines and not body_lines[0].strip():
        body_lines.pop(0)

    body = "\n".join(body_lines).strip()

    # Remove trailing "[Note : …]" blocks that are LLM instructions
    body = re.sub(r"\n*\[Note\s*:.*?\]$", "", body, flags=re.DOTALL | re.IGNORECASE).strip()

    return {"subject": subject, "body": body}


# ---------------------------------------------------------------------------
# CSV date lookup
# ---------------------------------------------------------------------------

def _load_csv_date_map(csv_path: Path) -> dict[str, dict[str, str]]:
    """Build a lookup from (company_slug, opening_slug|'') -> row data.

    Returns {slug_key: {'date': ..., 'company_name': ..., ...}}.
    Slug key format: ``"<company_slug>/<opening_slug>"`` or
    ``"<company_slug>/"`` for spontaneous.
    """
    mapping: dict[str, dict[str, str]] = {}
    with open(csv_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cname = row.get("company_name", "")
            otitle = row.get("opening_title", "")
            cslug = _sanitize_dirname(cname)
            oslug = _sanitize_dirname(otitle) if otitle else ""
            key = f"{cslug}/{oslug}"
            mapping[key] = row
    return mapping


def _lookup_date(
    csv_map: dict[str, dict[str, str]],
    company_slug: str,
    letter_stem: str,
) -> str | None:
    """Find the application_date for a given letter."""
    if letter_stem == "candidature_spontanee":
        key = f"{company_slug}/"
    else:
        key = f"{company_slug}/{letter_stem}"
    row = csv_map.get(key)
    if row:
        return row.get("application_date", "") or row.get("created_at", "")
    # Fallback: try matching company slug only (spontaneous)
    for k, v in csv_map.items():
        if k.startswith(f"{company_slug}/"):
            date = v.get("application_date", "") or v.get("created_at", "")
            if date:
                return date
    return None


# ---------------------------------------------------------------------------
# Date formatting (Gmail-style)
# ---------------------------------------------------------------------------

def _format_gmail_date(iso_date: str) -> str:
    """Format '2026-03-02' -> 'lun. 2 mars 2026, 9:34' (Gmail French style)."""
    dt = datetime.strptime(iso_date[:10], "%Y-%m-%d")
    # Add a credible random time (business hours, seeded on date)
    rng = random.Random(hash(iso_date))
    hour = rng.randint(7, 11)
    minute = rng.randint(0, 59)
    dt = dt.replace(hour=hour, minute=minute)

    # French day/month names
    day_names_fr = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
    month_names_fr = [
        "", "janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc.",
    ]
    day_name = day_names_fr[dt.weekday()]
    month_name = month_names_fr[dt.month]
    return f"{day_name} {dt.day} {month_name} {dt.year}, {dt.hour}:{dt.minute:02d}"


# ---------------------------------------------------------------------------
# HTML rendering
# ---------------------------------------------------------------------------

def render_email_html(
    *,
    subject: str,
    body: str,
    sender_name: str,
    sender_email: str,
    sender_title: str = "Ingénieur IA",
    sender_city: str = "Toulouse",
    recipient: str = "recrutement",
    date_str: str = "",
    cv_filename: str = "",
) -> str:
    """Fill the Gmail template with concrete email data."""
    rng = random.Random(hash(sender_name + subject))
    avatar_bg = rng.choice(_AVATAR_COLORS)
    initial = sender_name[0].upper() if sender_name else "?"

    # Convert plain-text body to HTML paragraphs
    body_html_parts = []
    for para in body.split("\n\n"):
        para = para.strip()
        if para:
            body_html_parts.append(f"<p>{html.escape(para)}</p>")
    if not body_html_parts:
        # Single-newline fallback
        for line in body.split("\n"):
            line = line.strip()
            if line:
                body_html_parts.append(f"<p>{html.escape(line)}</p>")
    body_html = "\n".join(body_html_parts)

    result = GMAIL_TEMPLATE
    result = result.replace("AVATAR_BG", avatar_bg)
    result = result.replace("INITIAL_TOP", initial)
    result = result.replace(">INITIAL<", f">{initial}<")
    result = result.replace("EMAIL_SUBJECT", html.escape(subject))
    result = result.replace("SENDER_NAME", html.escape(sender_name))
    result = result.replace("SENDER_EMAIL", html.escape(sender_email))
    result = result.replace("SENDER_TITLE", html.escape(sender_title))
    result = result.replace("SENDER_CITY", html.escape(sender_city))
    result = result.replace("RECIPIENT", html.escape(recipient))
    result = result.replace("EMAIL_DATE", html.escape(date_str))
    result = result.replace("CV_FILE_NAME", html.escape(cv_filename))
    result = result.replace("EMAIL_BODY", body_html)
    return result


# ---------------------------------------------------------------------------
# Screenshot capture
# ---------------------------------------------------------------------------

def capture_screenshot(html_path: Path, output_path: Path, width: int = 1280) -> bool:
    """Open *html_path* in headless Chrome via Selenium and save a PNG screenshot.

    Returns True on success.
    """
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument(f"--window-size={width},900")
    opts.add_argument("--hide-scrollbars")
    opts.add_argument("--force-device-scale-factor=1")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--lang=fr-FR")

    driver = webdriver.Chrome(options=opts)
    try:
        file_uri = html_path.resolve().as_uri()
        driver.get(file_uri)
        # Let the page settle
        import time
        time.sleep(0.3)

        # Resize to full page height
        body_height = driver.execute_script("return document.body.scrollHeight")
        driver.set_window_size(width, body_height + 20)
        time.sleep(0.1)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        driver.save_screenshot(str(output_path))
        return True
    finally:
        try:
            driver.quit()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def generate_email_screenshots(
    *,
    letters_dir: Path,
    csv_path: Path,
    output_dir: Path,
    sender_name: str,
    sender_email: str,
    sender_title: str = "Ingénieur IA",
    sender_city: str = "Toulouse",
    cv_filename: str | None = None,
    limit: int | None = None,
    on_progress: Callable[[int, int, str, str], None] | None = None,
) -> dict[str, Any]:
    """Generate Gmail-like email screenshots for all letters.

    Parameters
    ----------
    letters_dir : directory containing ``<company>/<letter>.md``
    csv_path : credible-export CSV with ``application_date``
    output_dir : where to write ``<company>/<letter>.png``
    sender_name, sender_email, sender_title, sender_city : identity
    cv_filename : filename shown on the attachment chip (auto-generated if None)
    limit : optional cap on how many screenshots to produce
    on_progress : optional ``(current, total, name, status)`` callback

    Returns
    -------
    dict with ``generated``, ``skipped``, ``errors`` counts and ``details`` list.
    """
    if cv_filename is None:
        name_parts = sender_name.replace(" ", "_")
        cv_filename = f"CV_{name_parts}.pdf"

    csv_map = _load_csv_date_map(csv_path)

    # Discover letter Markdown files
    md_files: list[tuple[str, str, Path]] = []  # (company_slug, stem, path)
    for company_dir in sorted(letters_dir.iterdir()):
        if not company_dir.is_dir():
            continue
        for md_file in sorted(company_dir.glob("*.md")):
            md_files.append((company_dir.name, md_file.stem, md_file))

    total = len(md_files)
    if limit is not None:
        md_files = md_files[:limit]
        total = len(md_files)

    if on_progress:
        on_progress(0, total, "", "start")

    generated = 0
    skipped = 0
    errors = 0
    details: list[dict[str, str]] = []

    tmp_dir = Path(tempfile.mkdtemp(prefix="email_screenshots_"))

    for idx, (company_slug, letter_stem, md_path) in enumerate(md_files, 1):
        name = f"{company_slug}/{letter_stem}"
        png_out = output_dir / company_slug / f"{letter_stem}.png"

        # Skip if already exists
        if png_out.exists():
            skipped += 1
            details.append({"name": name, "status": "skipped"})
            if on_progress:
                on_progress(idx, total, name, "skipped")
            continue

        try:
            md_content = md_path.read_text(encoding="utf-8")
            email_data = parse_email_from_letter(md_content)
            if not email_data:
                skipped += 1
                details.append({"name": name, "status": "no_email_section"})
                if on_progress:
                    on_progress(idx, total, name, "no_email_section")
                continue

            # Date lookup
            date_iso = _lookup_date(csv_map, company_slug, letter_stem)
            date_display = _format_gmail_date(date_iso) if date_iso else "date inconnue"

            # Guess recipient from company name
            recipient = company_slug.replace("_", " ").title()

            email_html = render_email_html(
                subject=email_data["subject"],
                body=email_data["body"],
                sender_name=sender_name,
                sender_email=sender_email,
                sender_title=sender_title,
                sender_city=sender_city,
                recipient=recipient,
                date_str=date_display,
                cv_filename=cv_filename,
            )

            # Write temp HTML
            html_path = tmp_dir / f"{company_slug}_{letter_stem}.html"
            html_path.write_text(email_html, encoding="utf-8")

            # Screenshot
            success = capture_screenshot(html_path, png_out)
            if success:
                generated += 1
                details.append({"name": name, "status": "ok"})
                if on_progress:
                    on_progress(idx, total, name, "ok")
            else:
                errors += 1
                details.append({"name": name, "status": "screenshot_failed"})
                if on_progress:
                    on_progress(idx, total, name, "error")

        except Exception as exc:
            errors += 1
            details.append({"name": name, "status": "error", "error": str(exc)})
            if on_progress:
                on_progress(idx, total, name, "error")

    # Cleanup temp files (best-effort)
    import shutil
    shutil.rmtree(tmp_dir, ignore_errors=True)

    return {
        "generated": generated,
        "skipped": skipped,
        "errors": errors,
        "total": total,
        "details": details,
    }
