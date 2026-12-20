"""CLI entrypoint to run Kirana10 cleaning, Part A exact solver, and Part B diagnostics."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kirana10.cleaner import KiranaDataCleaner  # noqa: E402
from kirana10.config import load_config  # noqa: E402
from kirana10.margin_bridge import MarginBridgeAnalyzer  # noqa: E402
from kirana10.part_a_solver import PartASolver  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the master Kirana10 analysis pipeline.

    Returns:
        Parsed namespace with ``config`` and ``output`` paths.
    """
    parser = argparse.ArgumentParser(description="Run full Kirana10 cleaning & Part A/B analysis.")
    parser.add_argument(
        "--config",
        type=Path,
        default=REPO_ROOT / "configs" / "kirana10.yaml",
        help="Path to kirana10.yaml config file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "experiments" / "kirana10_analysis.json",
        help="Destination JSON path for full analysis outputs.",
    )
    return parser.parse_args()


def main() -> None:
    """Run cleaning, solve A1–A10, compute Part B diagnostics, and export artifacts."""
    args = parse_args()
    config = load_config(args.config)
    cleaner = KiranaDataCleaner(config=config, repo_root=REPO_ROOT)
    raw, clean = cleaner.build_clean_dataset()

    part_a = PartASolver(dataset=clean, config=config).solve_all()
    part_b = MarginBridgeAnalyzer(raw=raw, dataset=clean, part_a=part_a, config=config).run_all_diagnostics()

    payload = {
        "metadata": {
            "team_name": config.project.team_name,
            "team_code": config.project.team_code,
            "github_repo_url": config.project.github_repo_url,
            "timezone": config.project.timezone,
        },
        "cleaning_ledger": clean.cleaning_ledger,
        "part_a": part_a,
        "part_b": part_b,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    part_a_path = args.output.with_name("part_a_answers.json")
    part_a_path.write_text(json.dumps(part_a, indent=2, default=str), encoding="utf-8")

    # Persist lightweight summary CSVs in data/processed/ for auditability.
    processed_dir = REPO_ROOT / config.paths.processed_dir
    processed_dir.mkdir(parents=True, exist_ok=True)
    import pandas as pd

    pd.DataFrame(part_b["monthly_pnl_summary"]).to_csv(
        processed_dir / "monthly_pnl_clean.csv", index=False
    )
    pd.DataFrame(part_b["dashboard_reconciliation_bridge"]["monthly_reconciliation"]).to_csv(
        processed_dir / "dashboard_reconciliation_bridge.csv", index=False
    )
    pd.DataFrame(part_b["sep_to_nov_margin_bridge"]["bars"]).to_csv(
        processed_dir / "sep_to_nov_margin_bridge.csv", index=False
    )

    print(f"Wrote full analysis to {args.output}")
    for q_key, q_val in part_a.items():
        print(f"  {q_key}: {q_val['display']}")


if __name__ == "__main__":
    main()
