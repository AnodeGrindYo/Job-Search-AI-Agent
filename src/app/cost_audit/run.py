from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.cost_audit.runner import DEFAULT_SCENARIO_PATH, run_token_audit


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run FastJob token audit scenarios.")
    parser.add_argument(
        "--scenarios",
        default=str(DEFAULT_SCENARIO_PATH),
        help="Scenario JSON file. A bare file name is resolved under docs/audit_scenario/.",
    )
    parser.add_argument(
        "--mode",
        choices=("tokenizer_only", "real_llm"),
        default="tokenizer_only",
        help="tokenizer_only builds real prompts and tokenizes them; real_llm calls the configured model.",
    )
    parser.add_argument(
        "--output",
        default="artifacts/token_audit",
        help="Output directory for token_audit_* artifacts.",
    )
    parser.add_argument("--model", default="qwen3:8b", help="Model name for real_llm and prompt metadata.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = run_token_audit(
        scenario_path=Path(args.scenarios),
        output_dir=Path(args.output),
        mode=args.mode,
        model=args.model,
    )
    print(json.dumps({"status": "ok", "data": report}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
