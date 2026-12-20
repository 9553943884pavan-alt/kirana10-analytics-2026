"""CLI entrypoint to run deep forensic EDA probes on Kirana10 raw data."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kirana10.config import load_config  # noqa: E402
from kirana10.deep_eda import DeepForensicAnalyzer  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the deep forensic EDA runner.

    Returns:
        Parsed namespace with ``config`` and ``output`` paths.
    """
    parser = argparse.ArgumentParser(description="Run deep forensic EDA probes on Kirana10.")
    parser.add_argument(
        "--config",
        type=Path,
        default=REPO_ROOT / "configs" / "kirana10.yaml",
        help="Path to kirana10.yaml config file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "experiments" / "eda_deep_probes.json",
        help="Destination path for deep forensic JSON report.",
    )
    return parser.parse_args()


def main() -> None:
    """Execute deep forensic probes and persist JSON output."""
    args = parse_args()
    config = load_config(args.config)
    analyzer = DeepForensicAnalyzer(config=config, repo_root=REPO_ROOT)
    report = analyzer.run_all_probes()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(f"Wrote deep forensic EDA report to {args.output}")


if __name__ == "__main__":
    main()
