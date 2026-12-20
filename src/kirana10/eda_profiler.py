"""Reusable forensic EDA profiler for the six raw Kirana10 CSV tables."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from kirana10.config import KiranaConfig

TABLE_KEYS: tuple[str, ...] = (
    "orders",
    "customers",
    "refunds",
    "stores",
    "marketing_spend",
    "app_sessions",
)
CRORE_DIVISOR = 10_000_000.0
GMV_QUANTILES: tuple[float, ...] = (0.0, 0.01, 0.25, 0.5, 0.75, 0.90, 0.95, 0.99, 1.0)
ROUND_2 = 2
ROUND_4 = 4
ROUND_5 = 5
ROUND_6 = 6
TOP_RIDERS_LIMIT = 15
TOP_STORES_LIMIT = 10
REFUND_OVER_GMV_TOLERANCE = 1.001
YEAR_MONTH_PREFIX_LEN = 7
NOV_TARGET_MONTH = "2026-11"


@dataclass(frozen=True)
class RawTables:
    """Container holding all six raw Kirana10 dataframes."""

    orders: pd.DataFrame
    customers: pd.DataFrame
    refunds: pd.DataFrame
    stores: pd.DataFrame
    marketing_spend: pd.DataFrame
    app_sessions: pd.DataFrame


def to_ist_series(utc_series: pd.Series, timezone: str) -> pd.Series:
    """Parse a UTC timestamp column and convert it to IST.

    Args:
        utc_series: Raw UTC timestamp string series.
        timezone: Target IANA timezone name (e.g., ``Asia/Kolkata``).

    Returns:
        Timezone-aware ``datetime64`` series in the target timezone.
    """
    parsed = pd.to_datetime(utc_series, utc=True, format="mixed")
    return parsed.dt.tz_convert(timezone)


class RawDatasetProfiler:
    """Audits schema, duplicates, timezones, POS scaling, refunds, stores, and channels."""

    def __init__(self, config: KiranaConfig, repo_root: Path) -> None:
        """Initialize the profiler with validated config and workspace root.

        Args:
            config: Frozen ``KiranaConfig`` instance.
            repo_root: Project root directory.
        """
        self.config = config
        self.repo_root = repo_root

    def load_raw_tables(self) -> RawTables:
        """Load all six raw CSV files without altering raw values.

        Returns:
            ``RawTables`` holding unmodified raw dataframes.
        """
        loaded: dict[str, pd.DataFrame] = {}
        for key in TABLE_KEYS:
            csv_path = self.config.resolve_raw_path(self.repo_root, key)
            loaded[key] = pd.read_csv(csv_path)
        return RawTables(**loaded)

    def run_full_audit(self) -> dict[str, Any]:
        """Execute all forensic profiling checks and return a JSON-serializable report.

        Returns:
            Nested dictionary of verified raw statistics and anomaly diagnostics.
        """
        tables = self.load_raw_tables()
        return {
            "table_summaries": self._profile_table_basics(tables),
            "orders_anomalies": self._profile_orders_anomalies(tables),
            "pos_migration_audit": self._profile_pos_migration(tables),
            "dashboard_reconciliation": self._reconcile_dashboard_headline(tables),
            "refunds_audit": self._profile_refunds(tables),
            "customers_and_devices_audit": self._profile_customers_and_devices(tables),
            "stores_audit": self._profile_stores(tables),
            "app_sessions_audit": self._profile_app_sessions(tables),
            "marketing_spend_audit": self._profile_marketing_spend(tables),
        }

    def _profile_table_basics(self, tables: RawTables) -> dict[str, Any]:
        """Compute row counts, columns, null counts, and exact duplicate counts."""
        id_columns = {
            "orders": "order_id",
            "customers": "customer_id",
            "refunds": "refund_id",
            "stores": "store_id",
        }
        summaries: dict[str, Any] = {}
        for key in TABLE_KEYS:
            frame: pd.DataFrame = getattr(tables, key)
            id_col = id_columns.get(key)
            id_dups = int(frame[id_col].duplicated().sum()) if id_col else None
            summaries[key] = {
                "rows": int(len(frame)),
                "cols": int(frame.shape[1]),
                "columns": list(frame.columns),
                "dtypes": {col: str(dtype) for col, dtype in frame.dtypes.items()},
                "null_counts": {
                    col: int(cnt) for col, cnt in frame.isna().sum().items() if cnt > 0
                },
                "exact_duplicate_rows": int(frame.duplicated().sum()),
                "id_column": id_col,
                "id_duplicate_rows": id_dups,
            }
        return summaries

    def _compute_order_integrity_checks(self, orders: pd.DataFrame) -> dict[str, int]:
        """Validate non-negativity and delivered/cancelled field completeness."""
        cfg = self.config.cleaning
        return {
            "gmv_le_0": int((orders["gmv"] <= 0).sum()),
            "discount_lt_0": int((orders["discount"] < 0).sum()),
            "discount_gt_gmv": int((orders["discount"] > orders["gmv"]).sum()),
            "delivery_fee_lt_0": int((orders["delivery_fee"] < 0).sum()),
            "items_le_0": int((orders["items"] <= 0).sum()),
            "delivered_minutes_le_0": int((orders["delivered_minutes"] <= 0).sum()),
            "delivered_missing_minutes": int(
                ((orders["status"] == cfg.delivered_status) & orders["delivered_minutes"].isna()).sum()
            ),
            "cancelled_with_minutes": int(
                ((orders["status"] == cfg.cancelled_status) & orders["delivered_minutes"].notna()).sum()
            ),
        }

    def _profile_orders_anomalies(self, tables: RawTables) -> dict[str, Any]:
        """Inspect duplicate semantics, QA/S000 rows, UTC vs IST bounds, and status/coupons."""
        orders = tables.orders
        cfg = self.config
        order_ts_utc = pd.to_datetime(orders["order_ts_utc"], utc=True, format="mixed")
        order_ts_ist = order_ts_utc.dt.tz_convert(cfg.project.timezone)

        dup_id_frame = orders.loc[orders["order_id"].duplicated(keep=False)]
        conflicting_ids = (
            int(dup_id_frame.drop_duplicates()["order_id"].duplicated().sum())
            if not dup_id_frame.empty
            else 0
        )
        qa_mask = orders["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
        s000_mask = orders["store_id"].astype(str) == cfg.cleaning.lab_store_id

        return {
            "total_raw_rows": int(len(orders)),
            "unique_order_ids": int(orders["order_id"].nunique()),
            "exact_duplicate_rows": int(orders.duplicated().sum()),
            "duplicate_order_id_rows": int(orders["order_id"].duplicated().sum()),
            "conflicting_duplicate_order_ids": conflicting_ids,
            "qa_rows": int(qa_mask.sum()),
            "s000_rows": int(s000_mask.sum()),
            "qa_and_s000_overlap_rows": int((qa_mask & s000_mask).sum()),
            "qa_or_s000_rows": int((qa_mask | s000_mask).sum()),
            "status_counts_raw": orders["status"].value_counts(dropna=False).to_dict(),
            "payment_method_counts_raw": orders["payment_method"].value_counts(dropna=False).to_dict(),
            "promised_minutes_counts_raw": {
                str(k): int(v) for k, v in orders["promised_minutes"].value_counts(dropna=False).items()
            },
            "coupon_counts_raw": {
                str(k): int(v) for k, v in orders["coupon_code"].value_counts(dropna=False).items()
            },
            "utc_min_ts": str(order_ts_utc.min()),
            "utc_max_ts": str(order_ts_utc.max()),
            "ist_min_ts": str(order_ts_ist.min()),
            "ist_max_ts": str(order_ts_ist.max()),
            "monthly_rows_utc": {
                str(k): int(v) for k, v in order_ts_utc.dt.strftime("%Y-%m").value_counts().sort_index().items()
            },
            "monthly_rows_ist": {
                str(k): int(v) for k, v in order_ts_ist.dt.strftime("%Y-%m").value_counts().sort_index().items()
            },
            "negative_or_zero_checks": self._compute_order_integrity_checks(orders),
        }

    def _summarize_store_cutovers(
        self, orders: pd.DataFrame, high_orders: pd.DataFrame, threshold: float
    ) -> list[dict[str, Any]]:
        """Summarize first/last high-GMV timestamps per store to locate POS cutovers."""
        store_cutovers: list[dict[str, Any]] = []
        for store_id, grp in high_orders.groupby("store_id"):
            store_all = orders.loc[orders["store_id"] == store_id]
            first_high_ts = grp["order_ts_ist"].min()
            post_cutover = store_all.loc[store_all["order_ts_ist"] >= first_high_ts]
            store_cutovers.append(
                {
                    "store_id": str(store_id),
                    "high_gmv_rows": int(len(grp)),
                    "total_store_rows": int(len(store_all)),
                    "first_high_ist": str(first_high_ts),
                    "last_high_ist": str(grp["order_ts_ist"].max()),
                    "first_high_utc": str(grp["order_ts_utc"].min()),
                    "low_gmv_rows_on_or_after_first_high": int((post_cutover["gmv"] <= threshold).sum()),
                    "median_gmv_high": float(grp["gmv"].median()),
                    "min_gmv_high": float(grp["gmv"].min()),
                    "max_gmv_high": float(grp["gmv"].max()),
                    "median_discount_nonzero_high": float(
                        grp.loc[grp["discount"] > 0, "discount"].median()
                    )
                    if (grp["discount"] > 0).any()
                    else 0.0,
                    "median_delivery_fee_nonzero_high": float(
                        grp.loc[grp["delivery_fee"] > 0, "delivery_fee"].median()
                    )
                    if (grp["delivery_fee"] > 0).any()
                    else 0.0,
                }
            )
        return sorted(store_cutovers, key=lambda item: item["first_high_ist"])

    def _profile_pos_migration(self, tables: RawTables) -> dict[str, Any]:
        """Detect POS currency-scaling anomalies by store, date, and currency column."""
        cfg = self.config
        orders = tables.orders.drop_duplicates().copy()
        orders["order_ts_ist"] = to_ist_series(orders["order_ts_utc"], cfg.project.timezone)
        threshold = cfg.cleaning.pos_outlier_gmv_threshold_inr
        high_orders = orders.loc[orders["gmv"] > threshold]
        normal_orders = orders.loc[orders["gmv"] <= threshold]

        refund_totals = (
            tables.refunds.drop_duplicates().groupby("order_id", as_index=False)["amount_inr"].sum()
        )
        merged = orders.merge(refund_totals, on="order_id", how="inner")
        high_merged = merged.loc[merged["gmv"] > threshold]
        norm_merged = merged.loc[merged["gmv"] <= threshold]

        return {
            "gmv_quantiles_dedup": {
                str(q): float(v) for q, v in orders["gmv"].quantile(list(GMV_QUANTILES)).items()
            },
            "normal_gmv_summary": {
                "rows": int(len(normal_orders)),
                "median_gmv": float(normal_orders["gmv"].median()),
                "max_gmv": float(normal_orders["gmv"].max()),
                "median_discount_nonzero": float(
                    normal_orders.loc[normal_orders["discount"] > 0, "discount"].median()
                ),
                "median_delivery_fee_nonzero": float(
                    normal_orders.loc[normal_orders["delivery_fee"] > 0, "delivery_fee"].median()
                ),
            },
            "high_gmv_summary": {
                "rows": int(len(high_orders)),
                "min_gmv": float(high_orders["gmv"].min()) if not high_orders.empty else None,
                "median_gmv": float(high_orders["gmv"].median()) if not high_orders.empty else None,
            },
            "refund_to_gmv_ratio_normal_median": float(
                (norm_merged["amount_inr"] / norm_merged["gmv"]).median()
            )
            if not norm_merged.empty
            else None,
            "refund_to_gmv_ratio_high_median": float(
                (high_merged["amount_inr"] / high_merged["gmv"]).median()
            )
            if not high_merged.empty
            else None,
            "affected_stores": self._summarize_store_cutovers(orders, high_orders, threshold),
        }

    def _monthly_crore(self, frame: pd.DataFrame, month_col: str) -> dict[str, float]:
        """Aggregate monthly GMV in crores rounded to 4 decimal places."""
        grouped = frame.groupby(month_col)["gmv"].sum() / CRORE_DIVISOR
        return {str(k): round(float(v), ROUND_4) for k, v in grouped.items()}

    def _reconcile_dashboard_headline(self, tables: RawTables) -> dict[str, Any]:
        """Test candidate raw/semi-clean GMV aggregations against CEO's ₹2.04Cr / ₹3.70Cr."""
        cfg = self.config
        orders = tables.orders.copy()
        orders["ts_utc"] = pd.to_datetime(orders["order_ts_utc"], utc=True, format="mixed")
        orders["ts_ist"] = orders["ts_utc"].dt.tz_convert(cfg.project.timezone)
        orders["month_utc"] = orders["ts_utc"].dt.strftime("%Y-%m")
        orders["month_ist"] = orders["ts_ist"].dt.strftime("%Y-%m")

        delivered_raw = orders.loc[orders["status"] == cfg.cleaning.delivered_status]
        dedup_deliv = orders.drop_duplicates()
        dedup_deliv = dedup_deliv.loc[dedup_deliv["status"] == cfg.cleaning.delivered_status]
        prov_clean = dedup_deliv.loc[
            ~dedup_deliv["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
            & (dedup_deliv["store_id"].astype(str) != cfg.cleaning.lab_store_id)
        ].copy()
        high_mask = prov_clean["gmv"] > cfg.cleaning.pos_outlier_gmv_threshold_inr
        prov_clean.loc[high_mask, "gmv"] = prov_clean.loc[high_mask, "gmv"] / cfg.cleaning.paise_divisor

        return {
            "ceo_benchmark_crore": {
                "2026-04": cfg.dashboard_benchmark.april_reported_gmv_crore,
                "2026-11": cfg.dashboard_benchmark.november_reported_gmv_crore,
            },
            "raw_all_orders_utc_crore": self._monthly_crore(orders, "month_utc"),
            "raw_all_orders_ist_crore": self._monthly_crore(orders, "month_ist"),
            "raw_delivered_utc_crore": self._monthly_crore(delivered_raw, "month_utc"),
            "raw_delivered_ist_crore": self._monthly_crore(delivered_raw, "month_ist"),
            "dedup_delivered_ist_crore": self._monthly_crore(dedup_deliv, "month_ist"),
            "provisional_clean_delivered_ist_crore": self._monthly_crore(prov_clean, "month_ist"),
        }

    def _compute_top_refund_riders(
        self, deliv: pd.DataFrame, joined_refunds: pd.DataFrame
    ) -> list[dict[str, Any]]:
        """Rank riders with minimum refund volume by refund order rate."""
        rider_orders = deliv.groupby(["city", "rider_id"])["order_id"].count().rename("delivered_orders")
        rider_refunds = joined_refunds.groupby(["city", "rider_id"]).agg(
            refund_rows=("refund_id", "count"),
            refunded_orders=("order_id", "nunique"),
            unique_customers_refunded=("customer_id", "nunique"),
            refund_inr=("amount_inr", "sum"),
        )
        rider_stats = rider_orders.to_frame().join(rider_refunds, how="left").fillna(0)
        rider_stats["refund_rate"] = rider_stats["refunded_orders"] / rider_stats["delivered_orders"]
        min_ref = self.config.eda.fraud_min_refunds_per_rider
        top_riders = (
            rider_stats.loc[rider_stats["refunded_orders"] >= min_ref]
            .sort_values("refund_rate", ascending=False)
            .head(TOP_RIDERS_LIMIT)
            .reset_index()
        )
        return top_riders.to_dict(orient="records")

    def _profile_refunds(self, tables: RawTables) -> dict[str, Any]:
        """Inspect refund integrity, city concentration, reasons, and top outlier riders."""
        cfg = self.config
        refunds = tables.refunds.drop_duplicates().copy()
        orders = tables.orders.drop_duplicates().copy()
        orders = orders.loc[
            ~orders["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
            & (orders["store_id"].astype(str) != cfg.cleaning.lab_store_id)
        ]
        high_mask = orders["gmv"] > cfg.cleaning.pos_outlier_gmv_threshold_inr
        orders.loc[high_mask, "gmv"] = orders.loc[high_mask, "gmv"] / cfg.cleaning.paise_divisor

        joined = refunds.merge(
            orders[["order_id", "customer_id", "store_id", "rider_id", "status", "gmv", "payment_method"]],
            on="order_id",
            how="left",
        ).merge(tables.stores[["store_id", "city"]], on="store_id", how="left")
        deliv = orders.loc[orders["status"] == cfg.cleaning.delivered_status].merge(
            tables.stores[["store_id", "city"]], on="store_id", how="left"
        )
        city_orders = deliv.groupby("city")["order_id"].count()
        city_refund_orders = joined.groupby("city")["order_id"].nunique()
        city_refund_amt = joined.groupby("city")["amount_inr"].sum()

        return {
            "raw_refund_rows": int(len(tables.refunds)),
            "exact_duplicate_refund_rows": int(tables.refunds.duplicated().sum()),
            "unique_refund_ids": int(tables.refunds["refund_id"].nunique()),
            "unique_refunded_order_ids": int(refunds["order_id"].nunique()),
            "orders_with_multiple_refund_rows": int((refunds.groupby("order_id")["refund_id"].count() > 1).sum()),
            "refunds_missing_clean_order": int(joined["status"].isna().sum()),
            "refunds_on_cancelled_orders": int((joined["status"] == cfg.cleaning.cancelled_status).sum()),
            "refund_amount_gt_order_gmv": int(
                (joined["amount_inr"] > joined["gmv"] * REFUND_OVER_GMV_TOLERANCE).sum()
            ),
            "reason_counts": refunds["reason"].value_counts(dropna=False).to_dict(),
            "city_refund_summary": {
                str(city): {
                    "delivered_orders": int(city_orders.get(city, 0)),
                    "refunded_orders": int(city_refund_orders.get(city, 0)),
                    "refund_order_rate": round(
                        float(city_refund_orders.get(city, 0) / max(city_orders.get(city, 1), 1)),
                        ROUND_5,
                    ),
                    "total_refund_inr": round(float(city_refund_amt.get(city, 0.0)), ROUND_2),
                }
                for city in sorted(city_orders.index)
            },
            "top_refund_rate_riders": self._compute_top_refund_riders(deliv, joined),
        }

    def _profile_customers_and_devices(self, tables: RawTables) -> dict[str, Any]:
        """Inspect customer signups, QA accounts, channels, and shared-device clusters."""
        cfg = self.config
        customers = tables.customers.copy()
        qa_mask = customers["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
        non_qa = customers.loc[~qa_mask].copy()
        non_qa["signup_ist"] = to_ist_series(non_qa["signup_ts_utc"], cfg.project.timezone)

        device_counts = non_qa.groupby("device_id")["customer_id"].count()
        multi_threshold = cfg.eda.device_sharing_min_accounts
        multi_devices = device_counts.loc[device_counts >= multi_threshold]
        non_qa["is_multi_account_device"] = non_qa["device_id"].isin(multi_devices.index)

        channel_device_summary = (
            non_qa.groupby("acquisition_channel")
            .agg(
                accounts=("customer_id", "count"),
                unique_devices=("device_id", "nunique"),
                accounts_on_shared_devices=("is_multi_account_device", "sum"),
            )
            .reset_index()
        )
        channel_device_summary["accounts_per_device"] = (
            channel_device_summary["accounts"] / channel_device_summary["unique_devices"]
        ).round(ROUND_4)

        return {
            "total_customers_raw": int(len(customers)),
            "qa_customers": int(qa_mask.sum()),
            "non_qa_customers": int(len(non_qa)),
            "unique_devices_non_qa": int(non_qa["device_id"].nunique()),
            "devices_with_ge_threshold_accounts": {
                "threshold": multi_threshold,
                "device_count": int(len(multi_devices)),
                "accounts_covered": int(multi_devices.sum()),
                "max_accounts_per_device": int(device_counts.max()),
            },
            "signup_min_ist": str(non_qa["signup_ist"].min()),
            "signup_max_ist": str(non_qa["signup_ist"].max()),
            "channel_device_summary": channel_device_summary.to_dict(orient="records"),
            "city_counts_non_qa": non_qa["city"].value_counts(dropna=False).to_dict(),
        }

    def _profile_stores(self, tables: RawTables) -> dict[str, Any]:
        """Inspect store metadata, late rates, and November worst-performing stores."""
        cfg = self.config
        stores = tables.stores.copy()
        orders = tables.orders.drop_duplicates().copy()
        orders = orders.loc[
            ~orders["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
            & (orders["store_id"].astype(str) != cfg.cleaning.lab_store_id)
            & (orders["status"] == cfg.cleaning.delivered_status)
        ].copy()
        orders["order_ts_ist"] = to_ist_series(orders["order_ts_utc"], cfg.project.timezone)
        orders["month_ist"] = orders["order_ts_ist"].dt.strftime("%Y-%m")
        orders["is_late"] = (
            orders["delivered_minutes"] > orders["promised_minutes"] + cfg.sla.late_grace_minutes
        )

        nov = orders.loc[orders["month_ist"] == NOV_TARGET_MONTH]
        nov_store = (
            nov.groupby("store_id")
            .agg(
                nov_orders=("order_id", "count"),
                nov_late_share=("is_late", "mean"),
                nov_avg_delivered_min=("delivered_minutes", "mean"),
            )
            .reset_index()
            .merge(stores, on="store_id", how="left")
            .sort_values("nov_late_share", ascending=False)
        )
        nov_store["nov_orders_per_picker"] = (
            nov_store["nov_orders"] / nov_store["current_pickers"].replace(0, np.nan)
        ).round(ROUND_2)

        return {
            "stores_table": stores.to_dict(orient="records"),
            "november_store_performance_top10_late": nov_store.head(TOP_STORES_LIMIT).to_dict(
                orient="records"
            ),
        }

    def _profile_app_sessions(self, tables: RawTables) -> dict[str, Any]:
        """Inspect app_sessions_daily coverage, versions, and city rollout skew."""
        cfg = self.config
        sessions = tables.app_sessions.copy()
        in_window = sessions.loc[
            (sessions["date_ist"] >= cfg.app_experiment.start_date_ist)
            & (sessions["date_ist"] <= cfg.app_experiment.end_date_ist)
        ].copy()
        in_window["app_version"] = in_window["app_version"].astype(str)

        pooled = (
            in_window.groupby("app_version")
            .agg(sessions=("sessions", "sum"), orders_placed=("orders_placed", "sum"))
            .reset_index()
        )
        pooled["conversion_rate"] = (pooled["orders_placed"] / pooled["sessions"]).round(ROUND_6)

        by_city = (
            in_window.groupby(["city", "app_version"])
            .agg(sessions=("sessions", "sum"), orders_placed=("orders_placed", "sum"))
            .reset_index()
        )
        by_city["conversion_rate"] = (by_city["orders_placed"] / by_city["sessions"]).round(ROUND_6)

        return {
            "date_min": str(sessions["date_ist"].min()),
            "date_max": str(sessions["date_ist"].max()),
            "versions_present": sorted(sessions["app_version"].astype(str).unique().tolist()),
            "pooled_sep_nov": pooled.to_dict(orient="records"),
            "by_city_sep_nov": by_city.to_dict(orient="records"),
        }

    def _profile_marketing_spend(self, tables: RawTables) -> dict[str, Any]:
        """Inspect marketing_spend coverage, channels, and monthly spend trajectory."""
        spend = tables.marketing_spend.copy()
        spend["month_ist"] = spend["date_ist"].astype(str).str.slice(0, YEAR_MONTH_PREFIX_LEN)
        by_month_channel = (
            spend.groupby(["month_ist", "channel"])["spend_inr"]
            .sum()
            .unstack(fill_value=0)
            .round(ROUND_2)
        )
        return {
            "date_min": str(spend["date_ist"].min()),
            "date_max": str(spend["date_ist"].max()),
            "channels": sorted(spend["channel"].unique().tolist()),
            "cities": sorted(spend["city"].unique().tolist()),
            "negative_spend_rows": int((spend["spend_inr"] < 0).sum()),
            "monthly_spend_by_channel_inr": by_month_channel.to_dict(orient="index"),
        }
