"""Unit tests verifying Kirana10 configuration loading and schema invariants."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kirana10.config import load_config  # noqa: E402


def test_load_config_resolves_all_raw_csvs() -> None:
    """Verify configs/kirana10.yaml parses cleanly and all six raw CSVs exist."""
    config = load_config(REPO_ROOT / "configs" / "kirana10.yaml")
    assert config.project.timezone == "Asia/Kolkata"
    assert config.cost_model.cogs_rate_of_gmv == 0.76
    for table_key in (
        "orders",
        "customers",
        "refunds",
        "stores",
        "marketing_spend",
        "app_sessions",
    ):
        assert config.resolve_raw_path(REPO_ROOT, table_key).is_file()
