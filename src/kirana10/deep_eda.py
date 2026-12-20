"""Deep forensic EDA probing POS cutover, dashboard gap, refund ring, and hidden patterns."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from kirana10.config import KiranaConfig
from kirana10.eda_profiler import RawDatasetProfiler, RawTables, to_ist_series

CRORE_DIVISOR = 10_000_000.0
LAKH_DIVISOR = 100_000.0
ROUND_2 = 2
ROUND_4 = 4
TOP_PREVIEW = 10
SMALL_PAISE_PREVIEW_LIMIT = 15
HIGH_REFUND_RATE_MIN = 0.15
PROMISED_15_MIN = 15
PUNE_STORES: tuple[str, ...] = ("P01", "P02", "P03")
POS_CUTOVER_DATE_IST = "2026-09-15"
RING_MIN_REFUNDS_SUSPECT = 3
RING_MIN_REFUNDS_ANY = 2


def apply_provisional_clean(
    tables: RawTables, config: KiranaConfig
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build provisional deduplicated orders and refunds for deep diagnostic inspection.

    Args:
        tables: Unmodified six raw dataframes.
        config: Validated ``KiranaConfig``.

    Returns:
        Tuple of ``(orders_dedup_no_qa, refunds_dedup)`` with IST timestamps attached.
    """
    tz = config.project.timezone
    orders = tables.orders.drop_duplicates().copy()
    orders["order_ts_utc_dt"] = pd.to_datetime(orders["order_ts_utc"], utc=True, format="mixed")
    orders["order_ts_ist"] = orders["order_ts_utc_dt"].dt.tz_convert(tz)
    orders["date_ist"] = orders["order_ts_ist"].dt.strftime("%Y-%m-%d")
    orders["month_ist"] = orders["order_ts_ist"].dt.strftime("%Y-%m")

    qa_prefix = config.cleaning.qa_customer_prefix
    lab_store = config.cleaning.lab_store_id
    mask_real = ~orders["customer_id"].astype(str).str.startswith(qa_prefix) & (
        orders["store_id"].astype(str) != lab_store
    )
    orders_real = orders.loc[mask_real].copy()
    refunds = tables.refunds.drop_duplicates().copy()
    return orders_real, refunds


def _apr_nov_crore(frame: pd.DataFrame, month_col: str) -> dict[str, float]:
    """Compute April and November GMV in crores and implied growth percentage."""
    series = frame.groupby(month_col)["gmv"].sum() / CRORE_DIVISOR
    apr = float(series.get("2026-04", 0.0))
    nov = float(series.get("2026-11", 0.0))
    growth = ((nov / apr) - 1.0) * 100.0 if apr else 0.0
    return {
        "apr_cr": round(apr, ROUND_4),
        "nov_cr": round(nov, ROUND_4),
        "growth_pct": round(growth, ROUND_2),
    }


class DeepForensicAnalyzer:
    """Investigates subtle anomalies, hidden patterns, and exact cleaning boundaries."""

    def __init__(self, config: KiranaConfig, repo_root: Path) -> None:
        """Initialize analyzer with validated configuration and repository root.

        Args:
            config: Frozen ``KiranaConfig``.
            repo_root: Workspace root directory.
        """
        self.config = config
        self.repo_root = repo_root
        self.profiler = RawDatasetProfiler(config=config, repo_root=repo_root)

    def run_all_probes(self) -> dict[str, Any]:
        """Run all deep forensic probes and return JSON-serializable findings.

        Returns:
            Dictionary covering POS cutover, dashboard math, refund ring, devices,
            marketing attribution, store trends, coupons, and monthly CM lines.
        """
        tables = self.profiler.load_raw_tables()
        orders_real, refunds = apply_provisional_clean(tables, self.config)
        pos_probe = self._probe_pos_cutover_exact(orders_real)
        orders_inr = self._fix_pune_paise(orders_real, pos_probe)
        return {
            "pos_cutover_exact": pos_probe,
            "dashboard_exact_match": self._probe_dashboard_exact(tables),
            "hyderabad_refund_ring": self._probe_refund_ring(
                orders_inr, refunds, tables.customers, tables.stores
            ),
            "device_clusters_and_abuse": self._probe_device_clusters(
                orders_inr, refunds, tables.customers
            ),
            "marketing_and_signups": self._probe_marketing_and_signups(tables, orders_inr),
            "coupon_and_fest50_anatomy": self._probe_coupons(orders_inr),
            "store_dynamics": self._probe_store_dynamics(orders_inr, tables.stores),
            "monthly_cm_decomposition": self._probe_monthly_cm(orders_inr, refunds),
        }

    def _probe_pos_cutover_exact(self, orders_real: pd.DataFrame) -> dict[str, Any]:
        """Inspect exact POS cutover date/rows for P01/P02/P03 and check all other stores."""
        pune = orders_real.loc[orders_real["store_id"].isin(PUNE_STORES)].copy()
        other = orders_real.loc[~orders_real["store_id"].isin(PUNE_STORES)]

        pune_sep = pune.loc[pune["date_ist"].between("2026-09-12", "2026-09-18")]
        daily_stats = (
            pune_sep.groupby(["store_id", "date_ist"])
            .agg(
                rows=("gmv", "count"),
                min_gmv=("gmv", "min"),
                median_gmv=("gmv", "median"),
                max_gmv=("gmv", "max"),
                min_delivery_fee_pos=(
                    "delivery_fee",
                    lambda s: float(s[s > 0].min()) if (s > 0).any() else 0.0,
                ),
            )
            .reset_index()
        )
        post_cut = pune.loc[pune["date_ist"] >= POS_CUTOVER_DATE_IST]
        small_post = post_cut.loc[post_cut["gmv"] <= self.config.cleaning.pos_outlier_gmv_threshold_inr]
        pre_cut = pune.loc[pune["date_ist"] < POS_CUTOVER_DATE_IST]

        return {
            "pune_stores": list(PUNE_STORES),
            "other_stores_max_gmv": float(other["gmv"].max()),
            "other_stores_max_delivery_fee": float(other["delivery_fee"].max()),
            "pune_pre_2026_09_15_max_gmv": float(pre_cut["gmv"].max()),
            "pune_pre_2026_09_15_fractional_gmv_rows": int((pre_cut["gmv"] % 1 != 0).sum()),
            "pune_post_2026_09_15_rows": int(len(post_cut)),
            "pune_post_2026_09_15_min_gmv": float(post_cut["gmv"].min()),
            "pune_post_2026_09_15_fractional_gmv_rows": int((post_cut["gmv"] % 1 != 0).sum()),
            "pune_post_2026_09_15_small_gmv_rows": small_post[
                ["order_id", "store_id", "order_ts_ist", "items", "gmv", "discount", "delivery_fee"]
            ]
            .head(SMALL_PAISE_PREVIEW_LIMIT)
            .to_dict(orient="records"),
            "pune_daily_around_cutover": daily_stats.to_dict(orient="records"),
        }

    def _fix_pune_paise(self, orders_real: pd.DataFrame, pos_probe: dict[str, Any]) -> pd.DataFrame:
        """Convert Pune post-cutover paise amounts to rupees for downstream EDA probes."""
        cleaned = orders_real.copy()
        divisor = self.config.cleaning.paise_divisor
        paise_mask = cleaned["store_id"].isin(pos_probe["pune_stores"]) & (
            cleaned["date_ist"] >= POS_CUTOVER_DATE_IST
        )
        for col in self.config.cleaning.monitored_currency_columns:
            cleaned.loc[paise_mask, col] = cleaned.loc[paise_mask, col] / divisor
        return cleaned

    def _probe_dashboard_exact(self, tables: RawTables) -> dict[str, Any]:
        """Reproduce the exact BI dashboard ₹2.04 Cr (Apr) & ₹3.70 Cr (Nov) calculation."""
        cfg = self.config
        raw = tables.orders.copy()
        raw["ts_utc"] = pd.to_datetime(raw["order_ts_utc"], utc=True, format="mixed")
        raw["ts_ist"] = raw["ts_utc"].dt.tz_convert(cfg.project.timezone)
        raw["month_utc"] = raw["ts_utc"].dt.strftime("%Y-%m")
        raw["month_ist"] = raw["ts_ist"].dt.strftime("%Y-%m")
        raw["date_ist"] = raw["ts_ist"].dt.strftime("%Y-%m-%d")

        paise_mask = raw["store_id"].isin(PUNE_STORES) & (raw["date_ist"] >= POS_CUTOVER_DATE_IST)
        raw_fixed_pos = raw.copy()
        raw_fixed_pos.loc[paise_mask, "gmv"] = (
            raw_fixed_pos.loc[paise_mask, "gmv"] / cfg.cleaning.paise_divisor
        )
        deliv_fixed = raw_fixed_pos.loc[raw_fixed_pos["status"] == cfg.cleaning.delivered_status]
        dedup_all_fixed = raw_fixed_pos.drop_duplicates()
        clean_deliv = dedup_all_fixed.loc[
            (dedup_all_fixed["status"] == cfg.cleaning.delivered_status)
            & ~dedup_all_fixed["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
            & (dedup_all_fixed["store_id"].astype(str) != cfg.cleaning.lab_store_id)
        ]

        return {
            "raw_all_utc_unfixed_pos": _apr_nov_crore(raw, "month_utc"),
            "raw_all_utc_fixed_pos": _apr_nov_crore(raw_fixed_pos, "month_utc"),
            "raw_all_ist_fixed_pos": _apr_nov_crore(raw_fixed_pos, "month_ist"),
            "raw_deliv_ist_fixed_pos": _apr_nov_crore(deliv_fixed, "month_ist"),
            "dedup_all_ist_fixed_pos": _apr_nov_crore(dedup_all_fixed, "month_ist"),
            "clean_deliv_ist_fixed_pos": _apr_nov_crore(clean_deliv, "month_ist"),
            "raw_all_ist_no_pune": _apr_nov_crore(
                raw.loc[~raw["store_id"].isin(PUNE_STORES)], "month_ist"
            ),
        }

    def _build_enriched_delivered(
        self,
        orders_inr: pd.DataFrame,
        refunds: pd.DataFrame,
        customers: pd.DataFrame,
        stores: pd.DataFrame,
    ) -> pd.DataFrame:
        """Join delivered orders with store city, customer metadata, and refund totals."""
        deliv = orders_inr.loc[orders_inr["status"] == self.config.cleaning.delivered_status].copy()
        deliv = deliv.merge(stores[["store_id", "city"]], on="store_id", how="left")
        deliv = deliv.merge(
            customers[["customer_id", "device_id", "pincode", "acquisition_channel", "signup_ts_utc"]],
            on="customer_id",
            how="left",
        )
        ref_agg = refunds.groupby("order_id", as_index=False).agg(
            refund_inr=("amount_inr", "sum"),
            refund_reason=("reason", "first"),
            refund_ts_utc=("refund_ts_utc", "first"),
        )
        deliv = deliv.merge(ref_agg, on="order_id", how="left")
        deliv["has_refund"] = deliv["refund_inr"].notna()
        deliv["refund_inr"] = deliv["refund_inr"].fillna(0.0)
        return deliv

    def _summarize_ring_suspects(
        self, deliv: pd.DataFrame, merged_cust: pd.DataFrame
    ) -> dict[str, Any]:
        """Summarize volume, devices, reasons, payments, and monthly trend of ring suspects."""
        ring_suspect_ids = set(
            merged_cust.loc[
                merged_cust["ring_rider_refunds"] >= RING_MIN_REFUNDS_SUSPECT, "customer_id"
            ].tolist()
        )
        ring_orders = deliv.loc[deliv["customer_id"].isin(ring_suspect_ids)]
        ring_monthly = (
            ring_orders.groupby("month_ist")
            .agg(orders=("order_id", "count"), refunds=("has_refund", "sum"), refund_inr=("refund_inr", "sum"))
            .reset_index()
        )
        return {
            "accounts": len(ring_suspect_ids),
            "unique_devices": int(ring_orders["device_id"].nunique()),
            "unique_pincodes": int(ring_orders["pincode"].nunique()),
            "total_refund_inr": round(float(ring_orders["refund_inr"].sum()), ROUND_2),
            "refund_reasons": ring_orders.loc[ring_orders["has_refund"], "refund_reason"]
            .value_counts()
            .to_dict(),
            "payment_methods": ring_orders["payment_method"].value_counts().to_dict(),
            "monthly_trend": ring_monthly.to_dict(orient="records"),
        }

    def _find_ring_riders(self, deliv: pd.DataFrame) -> list[str]:
        """Identify riders exceeding minimum volume and refund-rate anomaly bounds."""
        rider_tbl = (
            deliv.groupby(["city", "rider_id"])
            .agg(orders=("order_id", "count"), refunded=("has_refund", "sum"))
            .reset_index()
        )
        rider_tbl["rate"] = rider_tbl["refunded"] / rider_tbl["orders"]
        return sorted(
            rider_tbl.loc[
                (rider_tbl["orders"] >= self.config.eda.fraud_min_refunds_per_rider)
                & (rider_tbl["rate"] >= HIGH_REFUND_RATE_MIN),
                "rider_id",
            ].tolist()
        )

    def _build_customer_ring_table(
        self, deliv: pd.DataFrame, ring_rider_orders: pd.DataFrame
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Compute per-customer refund stats overall and on anomalous ring riders."""
        cust_ring = (
            ring_rider_orders.groupby("customer_id")
            .agg(
                ring_rider_orders=("order_id", "count"),
                ring_rider_refunds=("has_refund", "sum"),
                ring_rider_refund_inr=("refund_inr", "sum"),
                distinct_ring_riders=("rider_id", "nunique"),
            )
            .reset_index()
        )
        cust_all = (
            deliv.groupby("customer_id")
            .agg(
                total_orders=("order_id", "count"),
                total_refunds=("has_refund", "sum"),
                total_refund_inr=("refund_inr", "sum"),
                avg_gmv=("gmv", "mean"),
                device_id=("device_id", "first"),
                city=("city", "first"),
            )
            .reset_index()
        )
        merged_cust = cust_all.merge(cust_ring, on="customer_id", how="inner")
        merged_cust["all_refund_rate"] = merged_cust["total_refunds"] / merged_cust["total_orders"]
        return cust_all, merged_cust

    def _probe_refund_ring(
        self,
        orders_inr: pd.DataFrame,
        refunds: pd.DataFrame,
        customers: pd.DataFrame,
        stores: pd.DataFrame,
    ) -> dict[str, Any]:
        """Characterize the Hyderabad insider refund ring across riders, accounts, and devices."""
        deliv = self._build_enriched_delivered(orders_inr, refunds, customers, stores)
        ring_riders = self._find_ring_riders(deliv)
        ring_rider_orders = deliv.loc[deliv["rider_id"].isin(ring_riders)]
        cust_all, merged_cust = self._build_customer_ring_table(deliv, ring_rider_orders)

        dist = (
            merged_cust.groupby("ring_rider_refunds")
            .agg(
                customers=("customer_id", "count"),
                median_all_refund_rate=("all_refund_rate", "median"),
                median_total_orders=("total_orders", "median"),
                median_avg_gmv=("avg_gmv", "median"),
                total_refund_inr=("total_refund_inr", "sum"),
                unique_devices=("device_id", "nunique"),
            )
            .reset_index()
        )
        high_ref_all = cust_all.loc[cust_all["total_refunds"] >= RING_MIN_REFUNDS_SUSPECT].copy()
        high_ref_all["in_ring_riders"] = high_ref_all["customer_id"].isin(
            merged_cust.loc[merged_cust["ring_rider_refunds"] >= RING_MIN_REFUNDS_ANY, "customer_id"]
        )

        return {
            "ring_riders": ring_riders,
            "ring_riders_stores": {
                f"{r}:{s}": int(cnt)
                for (r, s), cnt in ring_rider_orders.groupby(["rider_id", "store_id"])["order_id"]
                .count()
                .items()
            },
            "customers_by_ring_rider_refund_count": dist.to_dict(orient="records"),
            "high_refund_customers_ge3_by_city": high_ref_all.groupby(["city", "in_ring_riders"])
            .agg(customers=("customer_id", "count"), refund_inr=("total_refund_inr", "sum"))
            .reset_index()
            .to_dict(orient="records"),
            "ring_suspect_ge3_summary": self._summarize_ring_suspects(deliv, merged_cust),
        }

    def _probe_device_clusters(
        self,
        orders_inr: pd.DataFrame,
        refunds: pd.DataFrame,
        customers: pd.DataFrame,
    ) -> dict[str, Any]:
        """Analyze shared-device accounts (multi-account farming vs refund ring)."""
        non_qa = customers.loc[
            ~customers["customer_id"].astype(str).str.startswith(self.config.cleaning.qa_customer_prefix)
        ].copy()
        dev_counts = non_qa.groupby("device_id")["customer_id"].count()
        shared_devs = dev_counts.loc[dev_counts >= self.config.eda.device_sharing_min_accounts]
        shared_custs = non_qa.loc[non_qa["device_id"].isin(shared_devs.index)].copy()

        deliv = orders_inr.loc[orders_inr["status"] == self.config.cleaning.delivered_status]
        ref_by_order = refunds.groupby("order_id")["amount_inr"].sum()
        shared_orders = deliv.loc[deliv["customer_id"].isin(shared_custs["customer_id"])].copy()
        shared_orders["refund_inr"] = shared_orders["order_id"].map(ref_by_order).fillna(0.0)

        return {
            "shared_device_count": int(len(shared_devs)),
            "shared_account_count": int(len(shared_custs)),
            "shared_accounts_by_city": shared_custs["city"].value_counts().to_dict(),
            "shared_accounts_by_channel": shared_custs["acquisition_channel"].value_counts().to_dict(),
            "shared_orders_count": int(len(shared_orders)),
            "shared_orders_coupons": shared_orders["coupon_code"].value_counts(dropna=False).to_dict(),
            "shared_orders_total_refund_inr": round(float(shared_orders["refund_inr"].sum()), ROUND_2),
            "shared_orders_total_discount_inr": round(float(shared_orders["discount"].sum()), ROUND_2),
            "top_10_devices": (
                shared_custs.groupby("device_id")
                .agg(
                    accounts=("customer_id", "count"),
                    cities=("city", lambda s: list(s.unique())),
                    channels=("acquisition_channel", lambda s: dict(s.value_counts())),
                )
                .sort_values("accounts", ascending=False)
                .head(TOP_PREVIEW)
                .reset_index()
                .to_dict(orient="records")
            ),
        }

    def _compute_channel_quality(
        self, non_qa: pd.DataFrame, orders_inr: pd.DataFrame
    ) -> list[dict[str, Any]]:
        """Evaluate downstream ordering and repeat conversion by acquisition channel."""
        deliv = orders_inr.loc[orders_inr["status"] == self.config.cleaning.delivered_status]
        cust_ord = (
            deliv.groupby("customer_id")
            .agg(delivered_orders=("order_id", "count"), total_gmv=("gmv", "sum"))
            .reset_index()
        )
        post_apr = non_qa.loc[
            non_qa["signup_ist"] >= self.config.cohorts.signup_cutoff_ist
        ].merge(cust_ord, on="customer_id", how="left")
        post_apr["delivered_orders"] = post_apr["delivered_orders"].fillna(0)
        post_apr["total_gmv"] = post_apr["total_gmv"].fillna(0.0)
        ch_quality = (
            post_apr.groupby("acquisition_channel")
            .agg(
                signups=("customer_id", "count"),
                ordered_pct=("delivered_orders", lambda s: round(float((s > 0).mean() * 100.0), ROUND_2)),
                repeat_pct=("delivered_orders", lambda s: round(float((s >= 2).mean() * 100.0), ROUND_2)),
                avg_orders=("delivered_orders", lambda s: round(float(s.mean()), ROUND_4)),
                avg_gmv=("total_gmv", lambda s: round(float(s.mean()), ROUND_2)),
            )
            .reset_index()
        )
        return ch_quality.to_dict(orient="records")

    def _probe_marketing_and_signups(
        self, tables: RawTables, orders_inr: pd.DataFrame
    ) -> dict[str, Any]:
        """Inspect monthly signups by channel, Oct CAC, and downstream order quality."""
        cfg = self.config
        non_qa = tables.customers.loc[
            ~tables.customers["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
        ].copy()
        non_qa["signup_ist"] = to_ist_series(non_qa["signup_ts_utc"], cfg.project.timezone)
        non_qa["signup_month_ist"] = non_qa["signup_ist"].dt.strftime("%Y-%m")

        monthly_signups = (
            non_qa.groupby(["signup_month_ist", "acquisition_channel"])["customer_id"]
            .count()
            .unstack(fill_value=0)
        )
        oct_signups = non_qa.loc[non_qa["signup_month_ist"] == cfg.marketing.target_month]
        oct_spend = tables.marketing_spend.loc[
            tables.marketing_spend["date_ist"].astype(str).str.startswith(cfg.marketing.target_month)
        ]
        spend_by_ch = oct_spend.groupby("channel")["spend_inr"].sum()
        signups_by_ch = oct_signups.groupby("acquisition_channel")["customer_id"].count()

        return {
            "monthly_signups_by_channel": monthly_signups.to_dict(orient="index"),
            "october_cac_preview": {
                ch: {
                    "spend_inr": round(float(spend_by_ch.get(ch, 0.0)), ROUND_2),
                    "signups": int(signups_by_ch.get(ch, 0)),
                    "cac_inr": round(
                        float(spend_by_ch.get(ch, 0.0) / max(int(signups_by_ch.get(ch, 0)), 1)),
                        ROUND_2,
                    ),
                }
                for ch in cfg.marketing.paid_channels
            },
            "channel_quality_apr_nov_signups": self._compute_channel_quality(non_qa, orders_inr),
        }

    def _probe_coupons(self, orders_inr: pd.DataFrame) -> dict[str, Any]:
        """Inspect coupon usage, discount mechanics, and AOV by month and coupon code."""
        deliv = orders_inr.loc[orders_inr["status"] == self.config.cleaning.delivered_status].copy()
        deliv["coupon_clean"] = deliv["coupon_code"].fillna("NONE")
        by_coupon = (
            deliv.groupby("coupon_clean")
            .agg(
                orders=("order_id", "count"),
                avg_gmv=("gmv", "mean"),
                avg_discount=("discount", "mean"),
                min_gmv=("gmv", "min"),
                max_discount=("discount", "max"),
                total_discount_inr=("discount", "sum"),
            )
            .round(ROUND_2)
            .reset_index()
        )
        by_month_coupon = (
            deliv.groupby(["month_ist", "coupon_clean"])["order_id"].count().unstack(fill_value=0)
        )
        return {
            "by_coupon": by_coupon.to_dict(orient="records"),
            "monthly_orders_by_coupon": by_month_coupon.to_dict(orient="index"),
        }

    def _compute_b03_monthly(self, deliv_only: pd.DataFrame) -> list[dict[str, Any]]:
        """Summarize monthly order volume, late rate, and delivery minutes for store B03."""
        b03 = deliv_only.loc[deliv_only["store_id"] == "B03"]
        return (
            b03.groupby("month_ist")
            .agg(
                orders=("order_id", "count"),
                late_rate=("is_late", lambda s: round(float(s.mean()), ROUND_4)),
                avg_min=("delivered_minutes", lambda s: round(float(s.mean()), ROUND_2)),
            )
            .reset_index()
            .to_dict(orient="records")
        )

    def _probe_store_dynamics(
        self, orders_inr: pd.DataFrame, stores: pd.DataFrame
    ) -> dict[str, Any]:
        """Inspect monthly late rates, cancellations, and delivery times across stores."""
        cfg = self.config
        merged = orders_inr.merge(
            stores[["store_id", "city", "open_date", "current_pickers"]], on="store_id", how="left"
        )
        merged["is_delivered"] = merged["status"] == cfg.cleaning.delivered_status
        merged["is_late"] = (
            merged["delivered_minutes"] > merged["promised_minutes"] + cfg.sla.late_grace_minutes
        )
        monthly_ops = (
            merged.groupby("month_ist")
            .agg(
                total_orders=("order_id", "count"),
                cancel_rate=("is_delivered", lambda s: round(float(1.0 - s.mean()), ROUND_4)),
                promised_15_share=(
                    "promised_minutes",
                    lambda s: round(float((s == PROMISED_15_MIN).mean()), ROUND_4),
                ),
            )
            .reset_index()
        )
        deliv_only = merged.loc[merged["is_delivered"]]
        monthly_deliv = (
            deliv_only.groupby("month_ist")
            .agg(
                delivered_orders=("order_id", "count"),
                late_rate=("is_late", lambda s: round(float(s.mean()), ROUND_4)),
                avg_delivered_min=("delivered_minutes", lambda s: round(float(s.mean()), ROUND_2)),
                late_rate_excl_b03=(
                    "is_late",
                    lambda s: round(
                        float(s.loc[deliv_only.loc[s.index, "store_id"] != "B03"].mean()), ROUND_4
                    ),
                ),
            )
            .reset_index()
        )

        return {
            "monthly_network_ops": monthly_ops.merge(monthly_deliv, on="month_ist").to_dict(
                orient="records"
            ),
            "b03_monthly_trend": self._compute_b03_monthly(deliv_only),
        }

    def _probe_monthly_cm(self, orders_inr: pd.DataFrame, refunds: pd.DataFrame) -> dict[str, Any]:
        """Compute exact monthly Finance CM line items per clean delivered order (Apr-Nov)."""
        cm_cfg = self.config.cost_model
        deliv = orders_inr.loc[orders_inr["status"] == self.config.cleaning.delivered_status].copy()
        ref_map = refunds.groupby("order_id")["amount_inr"].sum()
        deliv["refund_inr"] = deliv["order_id"].map(ref_map).fillna(0.0)
        deliv["net_revenue"] = deliv["gmv"] - deliv["discount"] + deliv["delivery_fee"]
        deliv["cogs"] = cm_cfg.cogs_rate_of_gmv * deliv["gmv"]
        deliv["gross_margin"] = deliv["gmv"] - deliv["cogs"]
        deliv["rider_payout"] = (
            cm_cfg.rider_base_payout_inr + cm_cfg.rider_per_minute_inr * deliv["delivered_minutes"]
        )
        deliv["packaging"] = cm_cfg.packaging_cost_inr
        is_digital = deliv["payment_method"].isin(cm_cfg.payment_gateway_methods)
        deliv["pg_fee"] = np.where(is_digital, cm_cfg.payment_gateway_rate * deliv["net_revenue"], 0.0)
        deliv["cm"] = (
            deliv["net_revenue"]
            - deliv["cogs"]
            - deliv["rider_payout"]
            - deliv["packaging"]
            - deliv["pg_fee"]
            - deliv["refund_inr"]
        )

        monthly = (
            deliv.groupby("month_ist")
            .agg(
                orders=("order_id", "count"),
                avg_items=("items", "mean"),
                avg_gmv=("gmv", "mean"),
                avg_gross_margin=("gross_margin", "mean"),
                avg_discount=("discount", "mean"),
                avg_delivery_fee=("delivery_fee", "mean"),
                avg_net_revenue=("net_revenue", "mean"),
                avg_rider_payout=("rider_payout", "mean"),
                avg_packaging=("packaging", "mean"),
                avg_pg_fee=("pg_fee", "mean"),
                avg_refund=("refund_inr", "mean"),
                avg_cm=("cm", "mean"),
                pct_orders_negative_cm=("cm", lambda s: float((s < 0).mean() * 100.0)),
                total_cm_lakh=("cm", lambda s: float(s.sum() / LAKH_DIVISOR)),
            )
            .round(ROUND_2)
            .reset_index()
        )
        return {"monthly_unit_economics": monthly.to_dict(orient="records")}
