"""CLI handler for ``workflow screenshot-emails``."""

from __future__ import annotations

import argparse
import json
import sys


def _progress_printer(current: int, total: int, name: str, status: str) -> None:
    if status == "start":
        print(f"Generating screenshots for {total} letter(s)…", file=sys.stderr, flush=True)
        return
    tag = {"ok": "OK", "skipped": "SKIP", "no_email_section": "SKIP"}.get(status, "ERR")
    print(f"  [{current}/{total}] {tag}  {name}", file=sys.stderr, flush=True)


def handle_workflow_screenshot_emails(args: argparse.Namespace) -> int:
    """Generate Gmail-style email screenshots for motivation letters."""
    from pathlib import Path
    from app.config import load_config
    from app.reporting.email_screenshot import generate_email_screenshots

    config = load_config()
    letters_dir = config.paths.data_dir / "letters"
    csv_path = Path(args.csv)
    output_dir = Path(args.output_dir) if args.output_dir else config.paths.data_dir / "email_screenshots"

    if not letters_dir.exists():
        print(json.dumps({"status": "skipped", "reason": "no letters directory"}))
        return 0

    if not csv_path.exists():
        print(json.dumps({"status": "error", "reason": f"CSV not found: {csv_path}"}))
        return 1

    # Load user data for sender identity
    user_data_dir = config.paths.root_dir / "user_data"
    sender_name = args.sender_name
    sender_email = args.sender_email
    sender_title = args.sender_title or "Ingénieur IA"
    sender_city = args.sender_city or "Toulouse"

    if not sender_name or not sender_email:
        # Try loading from user_data JSON
        json_files = sorted(user_data_dir.glob("*.json"), reverse=True)
        if json_files:
            import json as json_mod
            user_data = json_mod.loads(json_files[0].read_text(encoding="utf-8"))
            account = user_data.get("account", {})
            if not sender_name:
                sender_name = account.get("display_name", "Candidat")
            if not sender_email:
                sender_email = account.get("email", "candidat@example.com")

    result = generate_email_screenshots(
        letters_dir=letters_dir,
        csv_path=csv_path,
        output_dir=output_dir,
        sender_name=sender_name,
        sender_email=sender_email,
        sender_title=sender_title,
        sender_city=sender_city,
        cv_filename=args.cv_filename,
        limit=args.limit,
        on_progress=_progress_printer,
    )

    print(file=sys.stderr)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0 if result["errors"] == 0 else 1
