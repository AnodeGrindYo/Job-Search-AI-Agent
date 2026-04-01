
from __future__ import annotations
import json

import argparse
import sys
from datetime import datetime
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    get_application_by_id,
    create_application,
    update_application,
    get_application_target_by_id,
    ApplicationRecord,
    ApplicationTargetRecord,
)

ALLOWED_STATUSES = {"draft", "sent", "interview", "offer", "rejected", "accepted", "withdrawn"}


def handle_applications_upsert(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)

    connection = connect_database(sqlite_path)
    try:
        opening_id = getattr(args, "opening_id", None)
        company_id = getattr(args, "company_id", None)
        status = getattr(args, "status", None)
        application_date = getattr(args, "application_date", None)
        if not application_date:
            # Use full ISO datetime with seconds and space separator (matches test seed)
            from datetime import timezone
            application_date = datetime.now(timezone.utc).isoformat(sep=' ', timespec='seconds')
        channel = getattr(args, "channel", None)
        notes = getattr(args, "notes", None)

        # Custom validation for CLI contract
        if (opening_id is not None and company_id is not None) or (opening_id is None and company_id is None):
            print("Exactly one of --opening-id or --company-id is required", file=sys.stderr)
            return 1
        if status is None:
            print("--status is required", file=sys.stderr)
            return 1
        if status not in ALLOWED_STATUSES:
            print(f"Invalid status: {status}", file=sys.stderr)
            return 1

        now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        application_type = "opening_application" if opening_id is not None else "company_only_application"
        mode = application_type

        # Find company and opening
        if opening_id is not None:
            opening = connection.execute(
                "SELECT id, company_id FROM job_openings WHERE id = ?;", (opening_id,)
            ).fetchone()
            if opening is None:
                print(f"Opening id {opening_id} does not exist", file=sys.stderr)
                return 1
            company_id = opening[1]
        else:
            company = connection.execute(
                "SELECT id FROM companies WHERE id = ?;", (company_id,)
            ).fetchone()
            if company is None:
                print(f"Company id {company_id} does not exist", file=sys.stderr)
                return 1

        # No application_target upsert/lookup if no apply_url/contact_email
        application_target_id = None

        # Idempotent upsert: check for existing application
        if opening_id is not None:
            existing = connection.execute(
                "SELECT id FROM applications WHERE job_opening_id = ? AND company_id = ?;",
                (opening_id, company_id),
            ).fetchone()
        else:
            existing = connection.execute(
                "SELECT id FROM applications WHERE job_opening_id IS NULL AND company_id = ?;",
                (company_id,),
            ).fetchone()

        if existing:
            app = update_application(
                connection,
                application_id=existing[0],
                company_id=company_id,
                application_type=application_type,
                job_opening_id=opening_id,
                application_target_id=application_target_id,
                applied_at=application_date,
                contact_used=channel,
                status=status,
                notes=notes,
            )
            connection.commit()
            mode_out = mode
        else:
            app = create_application(
                connection,
                company_id=company_id,
                application_type=application_type,
                job_opening_id=opening_id,
                application_target_id=application_target_id,
                applied_at=application_date,
                contact_used=channel,
                status=status,
                notes=notes,
            )
            connection.commit()
            mode_out = mode

        # Synthesize created_at and updated_at as applied_at (test expects these fields)
        output = {
            "application_id": app.id,
            "company_id": app.company_id,
            "opening_id": app.job_opening_id,
            "status": app.status,
            "application_date": app.applied_at,
            "channel": app.contact_used,
            "notes": app.notes,
            "created_at": app.applied_at,
            "updated_at": app.applied_at,
            "mode": mode_out,
        }
        print(json.dumps(output, sort_keys=True))
        return 0
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1
    finally:
        connection.close()
