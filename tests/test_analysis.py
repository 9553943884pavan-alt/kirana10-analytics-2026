"""End-to-end invariant tests for Kirana10 cleaning, Part A answers, and margin bridge."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kirana10.cleaner import KiranaDataCleaner  # noqa: E402
from kirana10.config import load_config  # noqa: E402
from kirana10.margin_bridge import MarginBridgeAnalyzer  # noqa: E402
from kirana10.part_a_solver import PartASolver  # noqa: E402

WATERFALL_EPS = 1e-6


@pytest.fixture(scope="module")
def analysis_bundle() -> dict:
    """Run cleaning, Part A solver, and Part B bridge once per test module."""
    config = load_config(REPO_ROOT / "configs" / "kirana10.yaml")
    cleaner = KiranaDataCleaner(config=config, repo_root=REPO_ROOT)
    raw, clean = cleaner.build_clean_dataset()
    part_a = PartASolver(dataset=clean, config=config).solve_all()
    part_b = MarginBridgeAnalyzer(
        raw=raw, dataset=clean, part_a=part_a, config=config
    ).run_all_diagnostics()
    return {"config": config, "clean": clean, "part_a": part_a, "part_b": part_b}


def test_cleaning_invariants(analysis_bundle: dict) -> None:
    """Ensure clean delivered orders have no duplicates, no QA/S000, and valid INR scale."""
    clean = analysis_bundle["clean"]
    deliv = clean.delivered_orders
    assert deliv["order_id"].is_unique
    assert not deliv["customer_id"].astype(str).str.startswith("QA").any()
    assert not (deliv["store_id"].astype(str) == "S000").any()
    assert deliv["gmv"].max() < 5000.0
    assert deliv["delivery_fee"].max() <= 40.0
    assert deliv["date_ist"].min() >= "2026-04-01"
    assert deliv["date_ist"].max() <= "2026-11-30"


def test_margin_bridge_exact_zero_residual(analysis_bundle: dict) -> None:
    """Verify Sep->Nov CM/order waterfall bars sum identically to Nov - Sep."""
    bridge = analysis_bundle["part_b"]["sep_to_nov_margin_bridge"]
    assert abs(bridge["residual_exact"]) < WATERFALL_EPS
    total_bars = sum(bar["delta_inr"] for bar in bridge["bars"])
    assert abs((bridge["sep_cm_per_order"] + total_bars) - bridge["nov_cm_per_order"]) < 1e-3


def test_a7_refund_ring_bijection(analysis_bundle: dict) -> None:
    """Confirm all three independent ring detectors converge to the exact same account set."""
    a7 = analysis_bundle["part_a"]["A7"]
    assert a7["three_method_exact_bijection"] is True
    assert len(a7["rider_ids"]) == 4
    assert a7["customer_accounts"] == 126
    assert a7["unique_devices"] == 9


def test_a8_simpsons_paradox_direction(analysis_bundle: dict) -> None:
    """Confirm pooled v5.0 looks worse while every individual city is positive."""
    a8 = analysis_bundle["part_a"]["A8"]
    assert a8["pooled_diff_pp"] < 0
    assert a8["within_city_weighted_diff_pp"] > 0
    assert a8["verdict"] == "better"
    for city_stats in a8["city_breakdown"].values():
        assert city_stats["diff_pp"] > 0


def test_90_day_plan_disjoint_and_mean_shift_rider_savings(analysis_bundle: dict) -> None:
    """Ensure 90-day plan removes FEST50/ring double-counting and uses true mean-shift rider excess."""
    plan = {item["rank"]: item for item in analysis_bundle["part_b"]["action_plan_90_day_sizing"]}
    assert plan[1]["estimated_monthly_impact_lakh"] < plan[1]["nov_raw_negative_cm_lakh"]
    assert plan[4]["estimated_monthly_impact_lakh"] <= 1.70
    assert plan[5]["estimated_monthly_impact_lakh"] <= 0.80

