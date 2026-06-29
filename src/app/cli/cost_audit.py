from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.cost_audit import run_cost_audit


def handle_cost_audit_run(args: argparse.Namespace) -> int:
    report = run_cost_audit(
        scenario_path=Path(args.scenario_file),
        output_dir=Path(args.output_dir),
        mode=args.mode,
        model=args.model,
        cost_profile_id=args.cost_profile_id,
    )
    print(json.dumps({"status": "ok", "data": report}, ensure_ascii=False, indent=2, sort_keys=True))
    return 0
