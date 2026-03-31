from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    get_application_by_id,
    create_application,
    update_application,
    get_application_target_by_id,
    get_application_target_by_lookup_key,
    upsert_application_target,
    ApplicationRecord,
    ApplicationTargetRecord,
)
from app.db.persistence import (
    get_application_target_by_id,
)
from app.db.persistence import (
    get_application_by_id,
)
from app.db.persistence import (
    get_application_target_by_lookup_key,
)
from app.db.persistence import (
    upsert_application_target,
)
from app.db.persistence import (
    create_application,
)
from app.db.persistence import (
    update_application,
)
from app.db.persistence import (
    ApplicationRecord,
)
from app.db.persistence import (
    ApplicationTargetRecord,
)

ALLOWED_STATUSES = {"draft", "sent", "interview", "offer", "rejected", "accepted", "withdrawn"}


def handle_applications_upsert(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        opening_id = args.opening_id
        company_id = args.company_id
        status = args.status
        application_date = args.application_date
        channel = args.channel
        notes = args.notes

        # Validation
        if (opening_id is not None and company_id is not None) or (opening_id is None and company_id is None):
            print("Exactly one of --opening-id or --company-id must be provided.", file=sys.stderr)
            return 1
        if status is None:
            print("--status is required.", file=sys.stderr)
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
                print(f"Opening id {opening_id} does not exist.", file=sys.stderr)
                return 1
            company_id = opening[1]
        else:
            company = connection.execute(
                "SELECT id FROM companies WHERE id = ?;", (company_id,)
            ).fetchone()
            if company is None:
                print(f"Company id {company_id} does not exist.", file=sys.stderr)
                return 1

        # Upsert application_target
        if opening_id is not None:
            target = get_application_target_by_lookup_key(
                connection,
                company_id=company_id,
                apply_type="opening",
                job_opening_id=opening_id,
                apply_url=None,
                contact_email=None,
            )
            if target is None:
                target = upsert_application_target(
                    connection,
                    company_id=company_id,
                    apply_type="opening",
                    job_opening_id=opening_id,
                )
            application_target_id = target.id
        else:
            target = get_application_target_by_lookup_key(
                connection,
                company_id=company_id,
                apply_type="company",
                job_opening_id=None,
                apply_url=None,
                contact_email=None,
            )
            if target is None:
                target = upsert_application_target(
                    connection,
                    company_id=company_id,
                    apply_type="company",
                    job_opening_id=None,
                )
            application_target_id = target.id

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
            mode_out = mode

        # Output JSON
        output = {
            "application_id": app.id,
            "company_id": app.company_id,
            "opening_id": app.job_opening_id,
            "status": app.status,
            "application_date": app.applied_at,
            "channel": app.contact_used,
            "notes": app.notes,
            "created_at": app.applied_at or application_date,
            "updated_at": now,
            "mode": mode_out,
        }
        print(json.dumps(output, sort_keys=True))
        return 0
    finally:
        connection.close()
