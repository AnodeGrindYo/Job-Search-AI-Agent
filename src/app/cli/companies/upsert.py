from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.companies import upsert_company


def _parse_bool_flag(value: str | None) -> bool | None:
    if value is None:
        return None
    lowered = value.lower()
    if lowered in ("1", "true", "yes"):
        return True
    if lowered in ("0", "false", "no"):
        return False
    return None


def handle_companies_upsert(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        name = getattr(args, "name", None)
        canonical_name = getattr(args, "canonical_name", None)

        if not name:
            print(json.dumps({"error": "Missing required argument: --name"}), file=sys.stderr)
            return 2
        if not canonical_name:
            print(json.dumps({"error": "Missing required argument: --canonical-name"}), file=sys.stderr)
            return 2

        # Optional fields
        domain = getattr(args, "domain", None)
        headquarters_city = getattr(args, "headquarters_city", None)
        careers_url = getattr(args, "careers_url", None)
        notes = getattr(args, "notes", None)
        company_type = getattr(args, "company_type", None)
        sector = getattr(args, "sector", None)
        size_band = getattr(args, "size_band", None)

        # Boolean flag with explicit validation
        raw_toulouse = getattr(args, "has_toulouse_presence", None)
        if raw_toulouse is not None:
            parsed = _parse_bool_flag(raw_toulouse)
            if parsed is None:
                print(
                    json.dumps({"error": f"Invalid value for --has-toulouse-presence: {raw_toulouse!r}. Use true/false/1/0/yes/no."}),
                    file=sys.stderr,
                )
                return 2
            has_toulouse_presence = parsed
        else:
            has_toulouse_presence = False

        company = upsert_company(
            connection,
            name=name,
            canonical_name=canonical_name,
            domain=domain,
            headquarters_city=headquarters_city,
            has_toulouse_presence=has_toulouse_presence,
            careers_url=careers_url,
            notes=notes,
            company_type=company_type,
            sector=sector,
            size_band=size_band,
        )
        connection.commit()

        print(json.dumps(asdict(company), ensure_ascii=False, sort_keys=True))
        return 0
    finally:
        connection.close()
