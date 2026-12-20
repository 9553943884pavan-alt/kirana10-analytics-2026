"""Deterministic, auditable data cleaner and Finance CM enricher for Kirana10."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from kirana10.config import KiranaConfig
from kirana10.eda_profiler import RawDatasetProfiler, RawTables, to_ist_series

YEAR_MONTH_PREFIX_LEN = 7


@dataclass(frozen=True)
class CleanDataset:
    """Cleaned Kirana10 relational tables plus a step-by-step audit ledger."""

    orders_all_clean: pd.DataFrame
    delivered_orders: pd.DataFrame
    customers_clean: pd.DataFrame
    refunds_clean: pd.DataFrame
    stores_clean: pd.DataFrame
    marketing_spend: pd.DataFrame
    app_sessions: pd.DataFrame
    cleaning_ledger: dict[str, Any]


def attach_finance_cost_model(
    delivered: pd.DataFrame, refunds: pd.DataFrame, config: KiranaConfig
) -> pd.DataFrame:
    """Attach exact Finance contribution margin line items to clean delivered orders.

    Args:
        delivered: Clean delivered orders in INR with IST columns attached.
        refunds: Deduplicated refunds table.
        config: Frozen ``KiranaConfig`` holding Finance cost-model rules.

    Returns:
        Copy of ``delivered`` enriched with ``net_revenue``, ``cogs``, ``gross_margin``,
        ``rider_payout``, ``packaging``, ``pg_fee``, ``refund_inr``, ``cm``, and ``is_late``.
    """
    cm_cfg = config.cost_model
    frame = delivered.copy()
    refund_totals = refunds.groupby("order_id")["amount_inr"].sum()
    refund_reasons = refunds.groupby("order_id")["reason"].first()

    frame["refund_inr"] = frame["order_id"].map(refund_totals).fillna(0.0)
    frame["refund_reason"] = frame["order_id"].map(refund_reasons)
    frame["has_refund"] = frame["refund_inr"] > 0.0

    # Why: exact Finance formula per official PDF Section 04 (strictly linear per order).
    frame["net_revenue"] = frame["gmv"] - frame["discount"] + frame["delivery_fee"]
    frame["cogs"] = cm_cfg.cogs_rate_of_gmv * frame["gmv"]
    frame["gross_margin"] = frame["gmv"] - frame["cogs"]
    frame["rider_payout"] = (
        cm_cfg.rider_base_payout_inr + cm_cfg.rider_per_minute_inr * frame["delivered_minutes"]
    )
    frame["packaging"] = cm_cfg.packaging_cost_inr
    is_digital = frame["payment_method"].isin(cm_cfg.payment_gateway_methods)
    frame["pg_fee"] = np.where(is_digital, cm_cfg.payment_gateway_rate * frame["net_revenue"], 0.0)
    frame["cm"] = (
        frame["net_revenue"]
        - frame["cogs"]
        - frame["rider_payout"]
        - frame["packaging"]
        - frame["pg_fee"]
        - frame["refund_inr"]
    )
    frame["is_late"] = (
        frame["delivered_minutes"] > frame["promised_minutes"] + config.sla.late_grace_minutes
    )
    return frame


class KiranaDataCleaner:
    """Applies verified cleaning transformations from raw CSVs to Finance-ready tables."""

    def __init__(self, config: KiranaConfig, repo_root: Path) -> None:
        """Initialize cleaner with validated config and project root.

        Args:
            config: Frozen ``KiranaConfig``.
            repo_root: Workspace root directory.
        """
        self.config = config
        self.repo_root = repo_root
        self.profiler = RawDatasetProfiler(config=config, repo_root=repo_root)

    def _enrich_orders(
        self, orders: pd.DataFrame, stores: pd.DataFrame, customers: pd.DataFrame
    ) -> pd.DataFrame:
        """Join store metadata and customer attributes onto cleaned orders."""
        return orders.merge(
            stores[["store_id", "city", "open_date", "area_sqft", "current_pickers"]],
            on="store_id",
            how="left",
        ).merge(
            customers[["customer_id", "signup_ts_ist", "acquisition_channel", "device_id", "pincode"]],
            on="customer_id",
            how="left",
        )

    def build_clean_dataset(self) -> tuple[RawTables, CleanDataset]:
        """Load raw tables, execute all cleaning steps, and return raw + clean bundles.

        Returns:
            Tuple of ``(raw_tables, clean_dataset)``.
        """
        raw = self.profiler.load_raw_tables()
        orders_clean, ledger = self._clean_orders(raw.orders)
        customers_clean = self._clean_customers(raw.customers)
        stores_clean = raw.stores.loc[
            raw.stores["store_id"].astype(str) != self.config.cleaning.lab_store_id
        ].copy()
        refunds_clean = raw.refunds.drop_duplicates().copy()

        orders_clean = self._enrich_orders(orders_clean, stores_clean, customers_clean)
        delivered = attach_finance_cost_model(
            orders_clean.loc[orders_clean["status"] == self.config.cleaning.delivered_status].copy(),
            refunds_clean,
            self.config,
        )
        ledger["clean_delivered_orders"] = int(len(delivered))
        ledger["clean_cancelled_orders"] = int(len(orders_clean) - len(delivered))
        ledger["clean_customers"] = int(len(customers_clean))
        ledger["clean_stores"] = int(len(stores_clean))

        marketing = raw.marketing_spend.drop_duplicates().copy()
        marketing["month_ist"] = marketing["date_ist"].astype(str).str.slice(0, YEAR_MONTH_PREFIX_LEN)
        sessions = raw.app_sessions.drop_duplicates().copy()
        sessions["app_version"] = sessions["app_version"].astype(str)
        sessions["month_ist"] = sessions["date_ist"].astype(str).str.slice(0, YEAR_MONTH_PREFIX_LEN)

        return raw, CleanDataset(
            orders_all_clean=orders_clean,
            delivered_orders=delivered,
            customers_clean=customers_clean,
            refunds_clean=refunds_clean,
            stores_clean=stores_clean,
            marketing_spend=marketing,
            app_sessions=sessions,
            cleaning_ledger=ledger,
        )

    def _clean_orders(self, raw_orders: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
        """Deduplicate, remove QA/S000, convert UTC->IST, and convert Pune paise to INR."""
        cfg = self.config
        raw_count = len(raw_orders)
        dedup = raw_orders.drop_duplicates().copy()
        dedup_removed = raw_count - len(dedup)

        qa_mask = dedup["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
        s000_mask = dedup["store_id"].astype(str) == cfg.cleaning.lab_store_id
        real = dedup.loc[~(qa_mask | s000_mask)].copy()
        test_removed = len(dedup) - len(real)

        real["order_ts_utc_dt"] = pd.to_datetime(real["order_ts_utc"], utc=True, format="mixed")
        real["order_ts_ist"] = real["order_ts_utc_dt"].dt.tz_convert(cfg.project.timezone)
        real["date_ist"] = real["order_ts_ist"].dt.strftime("%Y-%m-%d")
        real["month_ist"] = real["order_ts_ist"].dt.strftime("%Y-%m")
        # Why: official calendar rule states IST weeks start on Monday.
        monday_offset = pd.to_timedelta(real["order_ts_ist"].dt.weekday, unit="D")
        real["week_monday_ist"] = (real["order_ts_ist"].dt.normalize() - monday_offset).dt.strftime(
            "%Y-%m-%d"
        )

        # Why: verified 100% cutover for P01/P02/P03 starting 2026-09-15 00:00 IST (all integer paise).
        paise_mask = real["store_id"].isin(cfg.cleaning.pos_paise_stores) & (
            real["date_ist"] >= cfg.cleaning.pos_cutover_date_ist
        )
        divisor = cfg.cleaning.paise_divisor
        for col in cfg.cleaning.monitored_currency_columns:
            real.loc[paise_mask, col] = real.loc[paise_mask, col] / divisor
        real["was_paise_converted"] = paise_mask

        in_window = real["date_ist"].between(
            cfg.project.analysis_start_date_ist, cfg.project.analysis_end_date_ist
        )
        real = real.loc[in_window].copy()

        ledger: dict[str, Any] = {
            "raw_order_rows": int(raw_count),
            "exact_duplicates_removed": int(dedup_removed),
            "qa_and_s000_removed": int(test_removed),
            "pune_paise_rows_converted": int(paise_mask.sum()),
            "out_of_window_ist_removed": int((~in_window).sum()),
            "clean_all_orders": int(len(real)),
        }
        return real, ledger

    def _clean_customers(self, raw_customers: pd.DataFrame) -> pd.DataFrame:
        """Drop duplicates and QA accounts, attaching IST signup timestamps and months."""
        cfg = self.config
        dedup_custs = raw_customers.drop_duplicates()
        non_qa = dedup_custs.loc[
            ~dedup_custs["customer_id"].astype(str).str.startswith(cfg.cleaning.qa_customer_prefix)
        ].copy()
        non_qa["signup_ts_ist"] = to_ist_series(non_qa["signup_ts_utc"], cfg.project.timezone)
        non_qa["signup_date_ist"] = non_qa["signup_ts_ist"].dt.strftime("%Y-%m-%d")
        non_qa["signup_month_ist"] = non_qa["signup_ts_ist"].dt.strftime("%Y-%m")
        return non_qa
