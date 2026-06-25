"""Validate essential optimizer scenarios against partner benchmarks.

Examples:
    uv run python scripts/validate_partner_benchmarks.py
    uv run python scripts/validate_partner_benchmarks.py --scenario-id modelagem_csv_teste
    uv run python scripts/validate_partner_benchmarks.py --manifest benchmarks.json
"""

import argparse
import json
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.otimizador.benchmark_validation import (  # noqa: E402
    load_scenarios_manifest,
    validate_essential_benchmarks,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run benchmark validation for essential optimizer scenarios.",
    )
    parser.add_argument(
        "--scenario-id",
        action="append",
        dest="scenario_ids",
        help="Run only this built-in scenario id. Can be passed multiple times.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        help="JSON manifest with custom benchmark scenarios.",
    )
    parser.add_argument(
        "--objective-tolerance",
        type=float,
        default=None,
        help="Absolute FO tolerance. Defaults to each scenario tolerance.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory used to persist the validation report.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    scenarios = load_scenarios_manifest(args.manifest) if args.manifest else None
    report = validate_essential_benchmarks(
        scenario_ids=args.scenario_ids,
        objective_tolerance=args.objective_tolerance,
        storage_dir=args.output_dir,
        scenarios=scenarios,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] != "PASSED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
