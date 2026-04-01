import json
import sys
from dataclasses import asdict
from app.db import connect_database, bootstrap_from_config
from app.config import load_config
from app.db.persistence.companies import get_company_by_id

def handle_companies_inspect(args):
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        company_id = getattr(args, "company_id", None)
        if company_id is None:
            print(json.dumps({"error": "Missing required argument: --company-id"}), file=sys.stderr)
            return 2
        try:
            company_id = int(company_id)
        except Exception:
            print(json.dumps({"error": "Invalid company id: must be an integer"}), file=sys.stderr)
            return 2
        company = get_company_by_id(connection, company_id)
        if not company:
            print(json.dumps({"error": f"Company not found for id={company_id}"}), file=sys.stderr)
            return 2
        print(json.dumps(asdict(company), ensure_ascii=False, sort_keys=True))
        return 0
    finally:
        connection.close()
