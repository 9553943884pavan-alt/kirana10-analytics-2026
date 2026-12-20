"""Exact solver for Part A (A1–A10) of the Hack4Hack Kirana10 Analytics Challenge."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from kirana10.cleaner import CleanDataset
from kirana10.config import KiranaConfig

SECONDS_PER_HOUR = 3600.0
PCT_SCALE = 100.0
ROUND_2 = 2
ROUND_3 = 3
SEP_MONTH = "2026-09"
OCT_MONTH = "2026-10"
NOV_MONTH = "2026-11"
HYDERABAD_CITY = "Hyderabad"


def _build_first_and_second_order_table(
    delivered: pd.DataFrame, customers: pd.DataFrame, config: KiranaConfig
) -> pd.DataFrame:
    """Compute first and second clean delivered order timestamps per post-April customer.

    Args:
        delivered: Clean delivered orders with IST timestamps and ``is_late``.
        customers: Non-QA customers with ``signup_date_ist``.
        config: Frozen ``KiranaConfig``.

    Returns:
        DataFrame with one row per qualifying customer and 30-day repeat boolean.
    """
    ordered = delivered.sort_values(["customer_id", "order_ts_utc_dt", "order_id"]).copy()
    ordered["order_rank"] = ordered.groupby("customer_id").cumcount() + 1

    first = ordered.loc[
        ordered["order_rank"] == 1,
        ["customer_id", "order_ts_utc_dt", "date_ist", "month_ist", "is_late", "city", "store_id"],
    ].rename(
        columns={
            "order_ts_utc_dt": "first_ts",
            "date_ist": "first_date_ist",
            "month_ist": "first_month_ist",
            "is_late": "first_is_late",
        }
    )
    second = ordered.loc[
        ordered["order_rank"] == 2, ["customer_id", "order_ts_utc_dt"]
    ].rename(columns={"order_ts_utc_dt": "second_ts"})

    eligible_custs = customers.loc[
        customers["signup_date_ist"] >= config.cohorts.signup_cutoff_ist,
        ["customer_id", "signup_date_ist", "acquisition_channel"],
    ]
    cohort = eligible_custs.merge(first, on="customer_id", how="inner").merge(
        second, on="customer_id", how="left"
    )
    hours_to_second = (cohort["second_ts"] - cohort["first_ts"]).dt.total_seconds() / SECONDS_PER_HOUR
    cohort["repeated_30d"] = hours_to_second.notna() & (
        hours_to_second <= config.cohorts.repeat_window_hours
    )
    return cohort


class PartASolver:
    """Computes exact Part A answers (A1–A10) with cross-checks and formatting."""

    def __init__(self, dataset: CleanDataset, config: KiranaConfig) -> None:
        """Initialize solver with clean tables and validated configuration.

        Args:
            dataset: Cleaned ``CleanDataset`` bundle.
            config: Frozen ``KiranaConfig``.
        """
        self.dataset = dataset
        self.config = config
        self._cohort_table = _build_first_and_second_order_table(
            dataset.delivered_orders, dataset.customers_clean, config
        )

    def solve_all(self) -> dict[str, Any]:
        """Compute all ten Part A answers and diagnostic cross-checks.

        Returns:
            Dictionary keyed by ``A1`` through ``A10`` with structured numeric values
            and exact display strings matching the official Answer Sheet precision.
        """
        return {
            "A1": self._solve_a1(),
            "A2": self._solve_a2(),
            "A3": self._solve_a3(),
            "A4": self._solve_a4(),
            "A5": self._solve_a5(),
            "A6": self._solve_a6(),
            "A7": self._solve_a7(),
            "A8": self._solve_a8(),
            "A9": self._solve_a9(),
            "A10": self._solve_a10(),
        }

    def _solve_a1(self) -> dict[str, Any]:
        """A1: Total clean delivered orders between 1 Apr and 30 Nov 2026 (IST)."""
        count = int(len(self.dataset.delivered_orders))
        return {"clean_delivered_orders": count, "display": f"{count:,}"}

    def _solve_a2(self) -> dict[str, Any]:
        """A2: Total net revenue of clean delivered orders placed in October 2026 (IST)."""
        oct_df = self.dataset.delivered_orders.loc[
            self.dataset.delivered_orders["month_ist"] == OCT_MONTH
        ]
        exact = float(oct_df["net_revenue"].sum())
        rounded = int(round(exact))
        return {
            "october_net_revenue_exact": round(exact, ROUND_2),
            "october_net_revenue_rounded": rounded,
            "october_delivered_orders": int(len(oct_df)),
            "display": f"₹{rounded:,}",
        }

    def _solve_a3(self) -> dict[str, Any]:
        """A3: Average CM per delivered order for September 2026 and November 2026 (IST)."""
        deliv = self.dataset.delivered_orders
        sep_cm = float(deliv.loc[deliv["month_ist"] == SEP_MONTH, "cm"].mean())
        nov_cm = float(deliv.loc[deliv["month_ist"] == NOV_MONTH, "cm"].mean())
        return {
            "sep_2026_avg_cm": round(sep_cm, ROUND_2),
            "nov_2026_avg_cm": round(nov_cm, ROUND_2),
            "delta_sep_to_nov": round(nov_cm - sep_cm, ROUND_2),
            "display": f"Sep: ₹{sep_cm:.2f} · Nov: ₹{nov_cm:.2f}",
        }

    def _solve_a4(self) -> dict[str, Any]:
        """A4: July 2026 first-delivered-order cohort size and 30-day repeat %."""
        july = self._cohort_table.loc[
            self._cohort_table["first_month_ist"] == self.config.cohorts.a4_first_order_month
        ]
        size = int(len(july))
        repeat_pct = float(july["repeated_30d"].mean() * PCT_SCALE)
        return {
            "july_cohort_size": size,
            "repeat_30d_pct": round(repeat_pct, ROUND_2),
            "repeat_30d_customers": int(july["repeated_30d"].sum()),
            "display": f"{size:,} · {repeat_pct:.2f}%",
        }

    def _solve_a5(self) -> dict[str, Any]:
        """A5: Apr–Aug 2026 30-day repeat % split by late vs on-time first delivered order."""
        cfg = self.config.cohorts
        window = self._cohort_table.loc[
            self._cohort_table["first_date_ist"].between(
                cfg.a5_first_order_start_ist, cfg.a5_first_order_end_ist
            )
        ]
        late_grp = window.loc[window["first_is_late"]]
        ontime_grp = window.loc[~window["first_is_late"]]
        late_pct = float(late_grp["repeated_30d"].mean() * PCT_SCALE)
        ontime_pct = float(ontime_grp["repeated_30d"].mean() * PCT_SCALE)
        return {
            "cohort_size": int(len(window)),
            "late_first_order_customers": int(len(late_grp)),
            "ontime_first_order_customers": int(len(ontime_grp)),
            "late_repeat_30d_pct": round(late_pct, ROUND_2),
            "ontime_repeat_30d_pct": round(ontime_pct, ROUND_2),
            "repeat_penalty_pp": round(late_pct - ontime_pct, ROUND_2),
            "display": f"Late: {late_pct:.2f}% · On-time: {ontime_pct:.2f}%",
        }

    def _solve_a6(self) -> dict[str, Any]:
        """A6: Worst November late-delivery store and first IST Monday week > 25% late."""
        deliv = self.dataset.delivered_orders
        nov = deliv.loc[deliv["month_ist"] == NOV_MONTH]
        nov_by_store = nov.groupby("store_id")["is_late"].mean().sort_values(ascending=False)
        worst_store = str(nov_by_store.index[0])
        worst_nov_rate = float(nov_by_store.iloc[0] * PCT_SCALE)

        store_weekly = (
            deliv.loc[deliv["store_id"] == worst_store]
            .groupby("week_monday_ist")
            .agg(orders=("order_id", "count"), late_share=("is_late", "mean"))
            .sort_index()
        )
        above = store_weekly.loc[
            store_weekly["late_share"] > self.config.sla.broken_store_late_threshold
        ]
        first_monday = str(above.index[0])
        first_week_pct = float(above.iloc[0]["late_share"] * PCT_SCALE)

        return {
            "store_id": worst_store,
            "november_late_share_pct": round(worst_nov_rate, ROUND_2),
            "first_week_above_25pct_monday": first_monday,
            "first_week_late_share_pct": round(first_week_pct, ROUND_2),
            "weekly_late_series": {
                str(wk): round(float(val * PCT_SCALE), ROUND_2)
                for wk, val in store_weekly["late_share"].items()
            },
            "display": f"{worst_store} · {first_monday}",
        }

    def _detect_ring_sets(self, deliv: pd.DataFrame) -> tuple[list[str], set[str], set[str], set[str], set[str]]:
        """Detect collusive riders and cross-verify ring accounts across 3 independent rules."""
        rider_stats = (
            deliv.groupby("rider_id")
            .agg(orders=("order_id", "count"), refunded=("has_refund", "sum"))
            .reset_index()
        )
        rider_stats["refund_rate"] = rider_stats["refunded"] / rider_stats["orders"]
        ring_riders = sorted(
            rider_stats.loc[
                (rider_stats["refunded"] >= self.config.eda.fraud_min_refunds_per_rider)
                & (rider_stats["refund_rate"] >= self.config.eda.fraud_rider_min_rate),
                "rider_id",
            ].tolist()
        )
        rr_refunds = deliv.loc[deliv["rider_id"].isin(ring_riders) & deliv["has_refund"]]
        cust_rr_counts = rr_refunds.groupby("customer_id")["order_id"].count()
        accts_by_riders = set(
            cust_rr_counts.loc[
                cust_rr_counts >= self.config.eda.fraud_customer_min_ring_refunds
            ].index
        )
        custs = self.dataset.customers_clean
        ring_devices = set(custs.loc[custs["customer_id"].isin(accts_by_riders), "device_id"])
        accts_by_devices = set(custs.loc[custs["device_id"].isin(ring_devices), "customer_id"])
        hyd_ref_counts = (
            deliv.loc[(deliv["city"] == HYDERABAD_CITY) & deliv["has_refund"]]
            .groupby("customer_id")["order_id"]
            .count()
        )
        accts_by_hyd = set(
            hyd_ref_counts.loc[
                hyd_ref_counts >= self.config.eda.fraud_hyd_min_total_refunds
            ].index
        )
        return ring_riders, accts_by_riders, accts_by_devices, accts_by_hyd, ring_devices

    def _solve_a7(self) -> dict[str, Any]:
        """A7: Identify collusive refund riders, customer accounts, and total ₹ refunded."""
        deliv = self.dataset.delivered_orders
        ring_riders, accts_riders, accts_devices, accts_hyd, ring_devices = self._detect_ring_sets(
            deliv
        )
        ring_orders_all = deliv.loc[deliv["customer_id"].isin(accts_riders)]
        total_refund_exact = float(ring_orders_all["refund_inr"].sum())
        ring_rider_only = float(
            ring_orders_all.loc[ring_orders_all["rider_id"].isin(ring_riders), "refund_inr"].sum()
        )
        total_refund_rounded = int(round(total_refund_exact))

        return {
            "rider_ids": ring_riders,
            "customer_accounts": len(accts_riders),
            "unique_devices": len(ring_devices),
            "total_refunded_inr_exact": round(total_refund_exact, ROUND_2),
            "total_refunded_inr_rounded": total_refund_rounded,
            "refunded_via_ring_riders_only_inr": round(ring_rider_only, ROUND_2),
            "three_method_exact_bijection": accts_riders == accts_devices == accts_hyd,
            "display": f"{', '.join(ring_riders)} · {len(accts_riders)} · ₹{total_refund_rounded:,}",
        }

    def _build_city_conversion_map(
        self, city_piv: pd.DataFrame, c49: pd.Series, c50: pd.Series, w50: pd.Series
    ) -> dict[str, dict[str, float | int]]:
        """Format per-city v4.9 vs v5.0 conversion breakdown for A8."""
        ctrl = self.config.app_experiment.control_version
        return {
            str(city): {
                "conv_49_pct": round(float(c49.loc[city] * PCT_SCALE), ROUND_3),
                "conv_50_pct": round(float(c50.loc[city] * PCT_SCALE), ROUND_3),
                "diff_pp": round(float((c50.loc[city] - c49.loc[city]) * PCT_SCALE), ROUND_3),
                "sessions_49": int(city_piv.loc[city, ("sessions", ctrl)]),
                "sessions_50": int(w50.loc[city]),
            }
            for city in sorted(city_piv.index)
        }

    def _solve_a8(self) -> dict[str, Any]:
        """A8: Sep–Nov pooled vs city-stratified (5.0-session-weighted) conversion diff."""
        cfg = self.config.app_experiment
        sess = self.dataset.app_sessions
        win = sess.loc[sess["date_ist"].between(cfg.start_date_ist, cfg.end_date_ist)]
        pooled = win.groupby("app_version").agg(
            sessions=("sessions", "sum"), orders_placed=("orders_placed", "sum")
        )
        conv_49 = float(
            pooled.loc[cfg.control_version, "orders_placed"]
            / pooled.loc[cfg.control_version, "sessions"]
        )
        conv_50 = float(
            pooled.loc[cfg.treatment_version, "orders_placed"]
            / pooled.loc[cfg.treatment_version, "sessions"]
        )
        city_piv = (
            win.groupby(["city", "app_version"])
            .agg(sessions=("sessions", "sum"), orders_placed=("orders_placed", "sum"))
            .unstack("app_version")
        )
        c49 = city_piv[("orders_placed", cfg.control_version)] / city_piv[("sessions", cfg.control_version)]
        c50 = city_piv[("orders_placed", cfg.treatment_version)] / city_piv[("sessions", cfg.treatment_version)]
        w50 = city_piv[("sessions", cfg.treatment_version)]
        diff_pp = float(np.average((c50 - c49) * PCT_SCALE, weights=w50))
        verdict = "better" if diff_pp > 0 else "worse"

        return {
            "conv_49_pct": round(conv_49 * PCT_SCALE, ROUND_3),
            "conv_50_pct": round(conv_50 * PCT_SCALE, ROUND_3),
            "pooled_diff_pp": round((conv_50 - conv_49) * PCT_SCALE, ROUND_3),
            "within_city_weighted_diff_pp": round(diff_pp, ROUND_3),
            "verdict": verdict,
            "city_breakdown": self._build_city_conversion_map(city_piv, c49, c50, w50),
            "display": (
                f"v4.9: {conv_49 * PCT_SCALE:.3f}% · v5.0: {conv_50 * PCT_SCALE:.3f}% · "
                f"{diff_pp:+.3f} pp · {verdict}"
            ),
        }

    def _mean_gmv_for_months(self, frame: pd.DataFrame, months: list[str]) -> float:
        """Compute rounded mean GMV for a subset of IST months."""
        return round(float(frame.loc[frame["month_ist"].isin(months), "gmv"].mean()), ROUND_2)

    def _solve_a9(self) -> dict[str, Any]:
        """A9: FEST50 share by pre-Oct existing customers and their Aug–Sep vs Oct–Nov avg GMV."""
        cfg = self.config.campaigns
        deliv = self.dataset.delivered_orders
        pre_oct_customers = set(
            deliv.loc[deliv["date_ist"] < cfg.festive_launch_date_ist, "customer_id"].unique()
        )
        fest_orders = deliv.loc[deliv["coupon_code"] == cfg.festive_coupon_code]
        fest_existing_mask = fest_orders["customer_id"].isin(pre_oct_customers)
        existing_share_pct = float(fest_existing_mask.mean() * PCT_SCALE)

        existing_fest_users = set(fest_orders.loc[fest_existing_mask, "customer_id"].unique())
        existing_fest_deliv = deliv.loc[deliv["customer_id"].isin(existing_fest_users)]
        aug_sep_fest = self._mean_gmv_for_months(existing_fest_deliv, cfg.pre_festive_months)
        oct_nov_fest = self._mean_gmv_for_months(existing_fest_deliv, cfg.festive_months)

        all_existing = deliv.loc[deliv["customer_id"].isin(pre_oct_customers)]
        non_fest_existing = deliv.loc[
            deliv["customer_id"].isin(pre_oct_customers - existing_fest_users)
        ]

        return {
            "fest50_delivered_orders": int(len(fest_orders)),
            "fest50_orders_by_existing_customers": int(fest_existing_mask.sum()),
            "pct_by_existing_customers": round(existing_share_pct, ROUND_2),
            "existing_fest50_customer_count": len(existing_fest_users),
            "avg_gmv_aug_sep_existing_fest_users": aug_sep_fest,
            "avg_gmv_oct_nov_existing_fest_users": oct_nov_fest,
            "cross_check_all_pre_oct_customers_aug_sep_gmv": self._mean_gmv_for_months(
                all_existing, cfg.pre_festive_months
            ),
            "cross_check_all_pre_oct_customers_oct_nov_gmv": self._mean_gmv_for_months(
                all_existing, cfg.festive_months
            ),
            "cross_check_non_fest_existing_aug_sep_gmv": self._mean_gmv_for_months(
                non_fest_existing, cfg.pre_festive_months
            ),
            "cross_check_non_fest_existing_oct_nov_gmv": self._mean_gmv_for_months(
                non_fest_existing, cfg.festive_months
            ),
            "display": (
                f"{existing_share_pct:.2f}% · Aug–Sep: ₹{aug_sep_fest:.2f} · "
                f"Oct–Nov: ₹{oct_nov_fest:.2f}"
            ),
        }

    def _solve_a10(self) -> dict[str, Any]:
        """A10: October 2026 CAC per paid channel, cheapest and most expensive."""
        cfg = self.config.marketing
        oct_spend = (
            self.dataset.marketing_spend.loc[
                self.dataset.marketing_spend["month_ist"] == cfg.target_month
            ]
            .groupby("channel")["spend_inr"]
            .sum()
        )
        oct_signups = (
            self.dataset.customers_clean.loc[
                self.dataset.customers_clean["signup_month_ist"] == cfg.target_month
            ]
            .groupby("acquisition_channel")["customer_id"]
            .count()
        )

        cac_by_channel: dict[str, float] = {}
        details: dict[str, dict[str, float | int]] = {}
        for channel in cfg.paid_channels:
            spend = float(oct_spend.get(channel, 0.0))
            signups = int(oct_signups.get(channel, 0))
            cac = spend / signups
            cac_by_channel[channel] = round(cac, ROUND_2)
            details[channel] = {
                "spend_inr": round(spend, ROUND_2),
                "signups": signups,
                "cac_inr": round(cac, ROUND_2),
            }

        cheapest = min(cac_by_channel, key=lambda ch: cac_by_channel[ch])
        most_expensive = max(cac_by_channel, key=lambda ch: cac_by_channel[ch])
        return {
            "cac_by_channel": cac_by_channel,
            "channel_details": details,
            "cheapest": cheapest,
            "most_expensive": most_expensive,
            "display": (
                f"google: ₹{cac_by_channel['google_ads']:.2f} · "
                f"meta: ₹{cac_by_channel['meta_ads']:.2f} · "
                f"referral: ₹{cac_by_channel['referral']:.2f} · "
                f"influencer: ₹{cac_by_channel['influencer']:.2f} · "
                f"{cheapest} · {most_expensive}"
            ),
        }
