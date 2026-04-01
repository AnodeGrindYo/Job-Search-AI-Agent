# Applications inspect CLI command for INIT-0028
# Registered by main.py, implements deterministic JSON inspect by id

import json
import sys
from app.db import connect_database
from app.db.persistence.applications_management import inspect_application as inspect_application_db

def inspect_application(args):
    """Handler for 'applications inspect' CLI command (argparse-compatible)."""
    try:
        from app.config import load_config
        from app.db import bootstrap_from_config
        if hasattr(args, 'root_dir') and args.root_dir:
            config = load_config(args.root_dir)
            sqlite_path = bootstrap_from_config(config)
            connection = connect_database(sqlite_path)
        else:
            connection = connect_database()
        application_id = getattr(args, 'application_id', None)
        result = inspect_application_db(connection, application_id)
        if result is None:
            print(f"Application not found: {application_id}", file=sys.stderr)
            return 2
        # Map DB fields to test-expected fields
        def map_fields(app):
            if not app:
                return app
            mapped = dict(app)
            mapped["application_id"] = mapped.pop("id", None)
            mapped["application_date"] = mapped.pop("applied_at", None)
            mapped["mode"] = mapped.pop("application_type", None)
            return mapped
        mapped_result = map_fields(result)
        print(json.dumps(mapped_result, ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    finally:
        try:
            connection.close()
        except Exception:
            pass
