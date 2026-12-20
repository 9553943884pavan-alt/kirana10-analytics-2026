"""CLI entrypoint to run forensic raw-data EDA and persist verified diagnostics."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Why: allow direct execution via `python scripts/run_eda.py` without requiring editable install.
REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kirana10.config import load_config  # noqa: E402
from kirana10.eda_profiler import RawDatasetProfiler  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the raw-data EDA runner.

    Returns:
        Parsed argument namespace with config path and output JSON path.
    """
    parser = argparse.ArgumentParser(description="Run Kirana10 raw data forensic EDA.")
    parser.add_argument(
        "--config",
        type=Path,
        default=REPO_ROOT / "configs" / "kirana10.yaml",
        help="Path to kirana10.yaml config file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "experiments" / "eda_raw_audit.json",
        help="Destination path for JSON audit report.",
    )
    return parser.parse_args()


def main() -> None:
    """Execute full raw-data audit and write JSON diagnostics."""
    args = parse_args()
    config = load_config(args.config)
    profiler = RawDatasetProfiler(config=config, repo_root=REPO_ROOT)
    audit = profiler.run_full_audit()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(audit, indent=2, default=str), encoding="utf-8")

    # Save resolved config snapshot beside experiment artifact for reproducibility.
    resolved_cfg_path = args.output.with_name("eda_resolved_config.json")
    resolved_cfg_path.write_text(config.model_dump_json(indent=2), encoding="utf-8")
    print(f"Wrote raw EDA audit to {args.output}")


if __name__ == "__main__":
    main()
