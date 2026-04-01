import json
import sys
from dataclasses import asdict
from app.db import connect_database, bootstrap_from_config
from app.config import load_config
from app.db.persistence.companies import COMPANY_SELECT, CompanyRecord

def handle_companies_list(args):
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        query = f"SELECT {COMPANY_SELECT} FROM companies"
        filters = []
        params = []
        if getattr(args, "canonical_name", None):
            filters.append("canonical_name = ?")
            params.append(args.canonical_name)
        if filters:
            query += " WHERE " + " AND ".join(filters)
        query += " ORDER BY canonical_name ASC, id ASC"
        limit = getattr(args, "limit", None)
        if limit is not None:
            try:
                limit = int(limit)
                if limit > 0:
                    query += " LIMIT ?"
                    params.append(limit)
            except Exception:
                print(json.dumps({"error": "Invalid limit: must be a positive integer"}), file=sys.stderr)
                return 2
        rows = connection.execute(query, params).fetchall()
        result = [asdict(CompanyRecord.from_row(row)) for row in rows]
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    finally:
        connection.close()
