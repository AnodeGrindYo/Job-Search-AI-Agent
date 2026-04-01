"""Handler for 'applications create-from-company' CLI command (INIT-0040)."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.applications import (
    create_application,
    update_application,
)
from app.db.persistence.companies import get_company_by_id

ALLOWED_STATUSES = {"draft", "sent", "interview", "offer", "rejected", "accepted", "withdrawn"}


def handle_applications_create_from_company(args: argparse.Namespace) -> int:
    """Create an application from an existing company (spontaneous). Idempotent."""
    company_id = args.company_id
    status = args.status
    notes = getattr(args, "notes", None)
    channel = getattr(args, "channel", None)
    application_date = getattr(args, "application_date", None)

    if status not in ALLOWED_STATUSES:
        print(f"Invalid status: {status}", file=sys.stderr)
        return 2

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        company = get_company_by_id(connection, company_id)
        if company is None:
            print(f"Company not found: {company_id}", file=sys.stderr)
            return 2

        application_type = "spontaneous_application"

        if not application_date:
            application_date = datetime.now(timezone.utc).isoformat(sep=" ", timespec="seconds")

        # Idempotent: check for existing spontaneous application for this company
        existing = connection.execute(
            "SELECT id FROM applications "
            "WHERE company_id = ? AND job_opening_id IS NULL AND application_type = ?;",
            (company_id, application_type),
        ).fetchone()

        if existing:
            app = update_application(
                connection,
                application_id=existing[0],
                company_id=company_id,
                application_type=application_type,
                job_opening_id=None,
                applied_at=application_date,
                contact_used=channel,
                status=status,
                notes=notes,
            )
        else:
            app = create_application(
                connection,
                company_id=company_id,
                application_type=application_type,
                job_opening_id=None,
                applied_at=application_date,
                contact_used=channel,
                status=status,
                notes=notes,
            )
        connection.commit()

        output = {
            "application_id": app.id,
            "company_id": app.company_id,
            "opening_id": app.job_opening_id,
            "status": app.status,
            "application_date": app.applied_at,
            "channel": app.contact_used,
            "notes": app.notes,
            "mode": application_type,
        }
        print(json.dumps(output, sort_keys=True))
        return 0
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1
    finally:
        connection.close()
