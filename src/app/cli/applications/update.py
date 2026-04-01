# Applications update CLI command for INIT-0028
# Registered by main.py, implements safe partial update

import json
import sys
from app.db import connect_database
from app.db.persistence.applications_management import update_application_partial

def update_application(args):
    """Handler for 'applications update' CLI command (argparse-compatible)."""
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
        updated = update_application_partial(
            connection,
            application_id=application_id,
            status=getattr(args, 'status', None),
            application_date=getattr(args, 'application_date', None),
            channel=getattr(args, 'channel', None),
            notes=getattr(args, 'notes', None)
        )
        if updated is None:
            print(f"Application not found: {application_id}", file=sys.stderr)
            return 2
        def map_fields(app):
            mapped = dict(app)
            mapped["application_id"] = mapped.pop("id", None)
            mapped["application_date"] = mapped.pop("applied_at", None)
            mapped["mode"] = mapped.pop("application_type", None)
            return mapped
        mapped_updated = map_fields(updated)
        print(json.dumps(mapped_updated, ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    finally:
        try:
            connection.close()
        except Exception:
            pass
