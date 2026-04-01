# Applications list CLI command for INIT-0028
# Registered by main.py, implements deterministic JSON listing with filters

import json
import sys
from app.db import connect_database
from app.db.persistence.applications_management import list_applications as list_applications_db

def list_applications(args):
    """Handler for 'applications list' CLI command (argparse-compatible)."""
    try:
        # Use root-dir if provided, else default
        from app.config import load_config
        from app.db import bootstrap_from_config
        if hasattr(args, 'root_dir') and args.root_dir:
            config = load_config(args.root_dir)
            sqlite_path = bootstrap_from_config(config)
            connection = connect_database(sqlite_path)
        else:
            connection = connect_database()
        results = list_applications_db(
            connection,
            status=getattr(args, 'status', None),
            company_id=getattr(args, 'company_id', None),
            opening_id=getattr(args, 'opening_id', None),
            limit=getattr(args, 'limit', None)
        )
        def map_fields(app):
            mapped = dict(app)
            # Ensure all expected test fields are present and mapped
            mapped["application_id"] = mapped.pop("id", None)
            mapped["application_date"] = mapped.pop("applied_at", None)
            mapped["mode"] = mapped.pop("application_type", None)
            # For compatibility, also keep 'status' as-is
            return mapped
        mapped_results = [map_fields(app) for app in results]
        print(json.dumps(mapped_results, ensure_ascii=False, sort_keys=True))
        # Always return 0, even if the result is empty
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    finally:
        try:
            connection.close()
        except Exception:
            pass
