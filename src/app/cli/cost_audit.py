from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.cost_audit import run_token_audit


def handle_cost_audit_run(args: argparse.Namespace) -> int:
    mode = args.mode
    if mode == "fake":
        mode = "tokenizer_only"
    elif mode == "real":
        mode = "real_llm"
    report = run_token_audit(
        scenario_path=Path(args.scenario_file),
        output_dir=Path(args.output_dir),
        mode=mode,
        model=args.model,
    )
    print(json.dumps({"status": "ok", "data": report}, ensure_ascii=False, indent=2, sort_keys=True))
    return 0
