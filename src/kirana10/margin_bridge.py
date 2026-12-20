"""Zero-residual margin bridge, dashboard reconciliation, and Part B causal diagnostics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from kirana10.cleaner import CleanDataset
from kirana10.config import KiranaConfig
from kirana10.eda_profiler import RawTables

CRORE_DIVISOR = 10_000_000.0
LAKH_DIVISOR = 100_000.0
THOUSAND_SCALE = 1000.0
PCT_SCALE = 100.0
SECONDS_PER_HOUR = 3600.0
YEAR_MONTH_PREFIX_LEN = 7
VAR_FLOOR = 1e-9
ROUND_2 = 2
ROUND_4 = 4
SEP_MONTH = "2026-09"
OCT_MONTH = "2026-10"
NOV_MONTH = "2026-11"
JUL_MONTH = "2026-07"
BROKEN_STORE_ID = "B03"
INFLUENCER_START_DATE = "2026-09-01"
WATERFALL_TOLERANCE = 1e-6
FEST_BUCKET_MIN = 299.0
FEST_BUCKET_LOW = 350.0
FEST_BUCKET_MID = 450.0
FEST_BUCKET_HIGH = 600.0
FEST_BUCKET_EPS = 0.01
TOP_LATE_DAYS = 10
INFLUENCER_TREATED_METROS: tuple[str, ...] = ("Bengaluru", "Delhi", "Mumbai")
INFLUENCER_CONTROL_CITIES: tuple[str, ...] = ("Hyderabad", "Jaipur", "Lucknow", "Pune")
TIER1_V5_CITIES: tuple[str, ...] = ("Bengaluru", "Delhi", "Hyderabad", "Mumbai")
RANK_1 = 1
RANK_2 = 2
RANK_3 = 3
RANK_4 = 4
RANK_5 = 5


def _safe_mean(series: pd.Series) -> float:
    """Return finite float mean of a numeric series, or 0.0 when empty."""
    return float(series.mean()) if len(series) else 0.0


class MarginBridgeAnalyzer:
    """Builds exact dashboard & CM waterfalls plus causal checks for Part B verdicts."""

    def __init__(
        self,
        raw: RawTables,
        dataset: CleanDataset,
        part_a: dict[str, Any],
        config: KiranaConfig,
    ) -> None:
        """Initialize analyzer with raw tables, clean dataset, Part A answers, and config.

        Args:
            raw: Unmodified raw tables for exact dashboard gap reconciliation.
            dataset: Cleaned ``CleanDataset``.
            part_a: Computed Part A results (supplies verified ring riders & accounts).
            config: Frozen ``KiranaConfig``.
        """
        self.raw = raw
        self.dataset = dataset
        self.part_a = part_a
        self.config = config
        self._ring_accounts = self._get_ring_account_set()

    def _get_ring_account_set(self) -> set[str]:
        """Recover exact verified Hyderabad refund-ring customer IDs."""
        deliv = self.dataset.delivered_orders
        ring_riders = self.part_a["A7"]["rider_ids"]
        rr = deliv.loc[deliv["rider_id"].isin(ring_riders) & deliv["has_refund"]]
        counts = rr.groupby("customer_id")["order_id"].count()
        return set(counts.loc[counts >= self.config.eda.fraud_customer_min_ring_refunds].index)

    def run_all_diagnostics(self) -> dict[str, Any]:
        """Run dashboard bridge, exact Sep->Nov waterfall, and all Part B causal checks.

        Returns:
            Comprehensive JSON-serializable dictionary for Part B report and dashboard.
        """
        return {
            "dashboard_reconciliation_bridge": self._build_dashboard_bridge(),
            "monthly_pnl_summary": self._build_monthly_pnl(),
            "sep_to_nov_margin_bridge": self._build_sep_to_nov_waterfall(),
            "fest50_deep_dive": self._analyze_fest50_behavior(),
            "influencer_halo_test": self._test_influencer_organic_halo(),
            "shared_device_audit": self._audit_non_hyd_shared_devices(),
            "july_and_oct_sla_diagnostics": self._diagnose_sla_spikes(),
            "store_profitability_and_new_stores": self._analyze_stores(),
            "channel_ltv_and_payback": self._analyze_channel_ltv(),
            "action_plan_90_day_sizing": self._size_90_day_plan(),
        }

    def _prepare_raw_orders_for_bridge(self) -> pd.DataFrame:
        """Tag raw orders with paise inflation, duplicates, test rows, and cancellations."""
        cfg = self.config
        raw = self.raw.orders.copy()
        raw["ts_utc"] = pd.to_datetime(raw["order_ts_utc"], utc=True, format="mixed")
        raw["ts_ist"] = raw["ts_utc"].dt.tz_convert(cfg.project.timezone)
        raw["date_ist"] = raw["ts_ist"].dt.strftime("%Y-%m-%d")
        raw["month_ist"] = raw["ts_ist"].dt.strftime("%Y-%m")
        raw["month_utc"] = raw["ts_utc"].dt.strftime("%Y-%m")

        paise_mask = raw["store_id"].isin(cfg.cleaning.pos_paise_stores) & (
            raw["date_ist"] >= cfg.cleaning.pos_cutover_date_ist
        )
        raw["gmv_inr"] = np.where(paise_mask, raw["gmv"] / cfg.cleaning.paise_divisor, raw["gmv"])
        raw["paise_inflation_inr"] = raw["gmv"] - raw["gmv_inr"]
        raw["is_dup"] = raw.duplicated()
        raw["is_test"] = raw["customer_id"].astype(str).str.startswith(
            cfg.cleaning.qa_customer_prefix
        ) | (raw["store_id"].astype(str) == cfg.cleaning.lab_store_id)
        raw["is_cancelled"] = raw["status"] == cfg.cleaning.cancelled_status
        return raw

    def _build_dashboard_bridge(self) -> dict[str, Any]:
        """Reconcile monthly GMV from raw CSV -> BI Dashboard -> Clean Delivered -> Net Rev."""
        raw = self._prepare_raw_orders_for_bridge()
        deliv = self.dataset.delivered_orders
        rows: list[dict[str, Any]] = []
        for month in sorted(deliv["month_ist"].unique()):
            m_raw = raw.loc[raw["month_ist"] == month]
            m_clean = deliv.loc[deliv["month_ist"] == month]
            dedup = m_raw.loc[~m_raw["is_dup"]]
            real = dedup.loc[~dedup["is_test"]]
            ring_gmv = float(
                m_clean.loc[m_clean["customer_id"].isin(self._ring_accounts), "gmv"].sum()
            )
            rows.append(
                {
                    "month_ist": month,
                    "raw_unfixed_gmv_inr": round(float(m_raw["gmv"].sum()), ROUND_2),
                    "pune_paise_inflation_inr": round(
                        float(m_raw["paise_inflation_inr"].sum()), ROUND_2
                    ),
                    "dashboard_gmv_ist_inr": round(float(m_raw["gmv_inr"].sum()), ROUND_2),
                    "dashboard_gmv_utc_inr": round(
                        float(raw.loc[raw["month_utc"] == month, "gmv_inr"].sum()), ROUND_2
                    ),
                    "less_duplicates_inr": round(
                        -float(m_raw.loc[m_raw["is_dup"], "gmv_inr"].sum()), ROUND_2
                    ),
                    "less_qa_s000_inr": round(
                        -float(dedup.loc[dedup["is_test"], "gmv_inr"].sum()), ROUND_2
                    ),
                    "less_cancelled_inr": round(
                        -float(real.loc[real["is_cancelled"], "gmv_inr"].sum()), ROUND_2
                    ),
                    "clean_delivered_gmv_inr": round(float(m_clean["gmv"].sum()), ROUND_2),
                    "clean_net_revenue_inr": round(float(m_clean["net_revenue"].sum()), ROUND_2),
                    "clean_total_cm_inr": round(float(m_clean["cm"].sum()), ROUND_2),
                    "hyd_ring_gmv_inr": round(ring_gmv, ROUND_2),
                    "raw_order_rows": int(len(m_raw)),
                    "clean_delivered_orders": int(len(m_clean)),
                }
            )
        return {"monthly_reconciliation": rows}

    def _build_monthly_pnl(self) -> list[dict[str, Any]]:
        """Compute full monthly P&L and per-order unit economics from Apr to Nov 2026."""
        deliv = self.dataset.delivered_orders
        pnl = (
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
                pct_negative_cm=("cm", lambda s: float((s < 0).mean() * PCT_SCALE)),
                total_gmv_cr=("gmv", lambda s: float(s.sum() / CRORE_DIVISOR)),
                total_net_rev_cr=("net_revenue", lambda s: float(s.sum() / CRORE_DIVISOR)),
                total_cm_lakh=("cm", lambda s: float(s.sum() / LAKH_DIVISOR)),
            )
            .round(ROUND_2)
            .reset_index()
        )
        return pnl.to_dict(orient="records")

    def _compute_waterfall_bars(
        self, sep: pd.DataFrame, nov: pd.DataFrame, base_rider: float
    ) -> list[dict[str, Any]]:
        """Compute exact additive per-order delta bars from Sep to Nov."""
        sep_b03 = float(((sep["store_id"] == BROKEN_STORE_ID) * (sep["rider_payout"] - base_rider)).mean())
        nov_b03 = float(((nov["store_id"] == BROKEN_STORE_ID) * (nov["rider_payout"] - base_rider)).mean())
        sep_net = float(sep["rider_payout"].mean()) - base_rider - sep_b03
        nov_net = float(nov["rider_payout"].mean()) - base_rider - nov_b03
        specs = [
            ("FEST50 Coupon Subsidies (flat ₹150 off)", -(float(nov["disc_fest50"].mean()) - float(sep["disc_fest50"].mean())), "commercial"),
            ("Basket Compression / Order Splitting (0.24 × ΔGMV)", float(nov["gross_margin"].mean()) - float(sep["gross_margin"].mean()), "commercial"),
            ("Non-FEST50 Coupon Shift (WELCOME100 / SAVE30)", -(float(nov["disc_other"].mean()) - float(sep["disc_other"].mean())), "commercial"),
            ("Network-Wide Delivery Congestion (excl. B03)", -(nov_net - sep_net), "operations"),
            ("Store B03 Operational Collapse (68.6% late)", -(nov_b03 - sep_b03), "operations"),
            ("Delivery Fee Realization Drop", float(nov["delivery_fee"].mean()) - float(sep["delivery_fee"].mean()), "commercial"),
            ("Payment Gateway Offset (1.8% on lower net rev)", -(float(nov["pg_fee"].mean()) - float(sep["pg_fee"].mean())), "mechanical"),
            ("Hyderabad Ring Refunds / Order (denom dilution*)", -(float(nov["ref_hyd_ring"].mean()) - float(sep["ref_hyd_ring"].mean())), "fraud"),
            ("Organic Refunds / Order", -(float(nov["ref_organic"].mean()) - float(sep["ref_organic"].mean())), "operations"),
        ]
        return [{"driver": d, "delta_inr": val, "category": cat} for d, val, cat in specs]

    def _build_sep_to_nov_waterfall(self) -> dict[str, Any]:
        """Build exact zero-residual Sep->Nov CM/order bridge split by business root cause."""
        deliv = self.dataset.delivered_orders.copy()
        fest_code = self.config.campaigns.festive_coupon_code
        deliv["disc_fest50"] = np.where(deliv["coupon_code"] == fest_code, deliv["discount"], 0.0)
        deliv["disc_other"] = deliv["discount"] - deliv["disc_fest50"]
        deliv["ref_hyd_ring"] = np.where(
            deliv["customer_id"].isin(self._ring_accounts), deliv["refund_inr"], 0.0
        )
        deliv["ref_organic"] = deliv["refund_inr"] - deliv["ref_hyd_ring"]

        sep = deliv.loc[deliv["month_ist"] == SEP_MONTH]
        nov = deliv.loc[deliv["month_ist"] == NOV_MONTH]
        base_rider = float(sep.loc[sep["store_id"] != BROKEN_STORE_ID, "rider_payout"].mean())
        bars = self._compute_waterfall_bars(sep, nov, base_rider)

        sep_cm = float(sep["cm"].mean())
        nov_cm = float(nov["cm"].mean())
        residual = (sep_cm + sum(item["delta_inr"] for item in bars)) - nov_cm
        if abs(residual) > WATERFALL_TOLERANCE:
            raise ValueError(f"Waterfall failed additivity check: residual={residual:.8f}")

        return {
            "sep_cm_per_order": round(sep_cm, ROUND_4),
            "nov_cm_per_order": round(nov_cm, ROUND_4),
            "total_delta": round(nov_cm - sep_cm, ROUND_4),
            "residual_exact": float(residual),
            "bars": [
                {
                    "driver": item["driver"],
                    "delta_inr": round(item["delta_inr"], ROUND_4),
                    "delta_inr_2dp": round(item["delta_inr"], ROUND_2),
                    "category": item["category"],
                }
                for item in bars
            ],
            "note_hyd_ring_total_inr": {
                "sep_total_inr": round(float(sep["ref_hyd_ring"].sum()), ROUND_2),
                "nov_total_inr": round(float(nov["ref_hyd_ring"].sum()), ROUND_2),
                "sep_per_order_inr": round(float(sep["ref_hyd_ring"].mean()), ROUND_2),
                "nov_per_order_inr": round(float(nov["ref_hyd_ring"].mean()), ROUND_2),
            },
            "note_b03_nov_excess_per_b03_order": round(
                float(nov.loc[nov["store_id"] == BROKEN_STORE_ID, "rider_payout"].mean() - base_rider),
                ROUND_2,
            ),
        }

    def _analyze_fest50_behavior(self) -> dict[str, Any]:
        """Quantify order-splitting, basket-size shift, and true incrementality of FEST50."""
        cfg = self.config.campaigns
        deliv = self.dataset.delivered_orders
        pre_oct_custs = set(deliv.loc[deliv["date_ist"] < cfg.festive_launch_date_ist, "customer_id"])
        fest_orders = deliv.loc[deliv["coupon_code"] == cfg.festive_coupon_code]
        exist_fest_ids = set(
            fest_orders.loc[fest_orders["customer_id"].isin(pre_oct_custs), "customer_id"]
        )
        sub = deliv.loc[deliv["customer_id"].isin(exist_fest_ids)]
        pre_sub = sub.loc[sub["month_ist"].isin(cfg.pre_festive_months)]
        post_sub = sub.loc[sub["month_ist"].isin(cfg.festive_months)]
        n_cust = max(len(exist_fest_ids), 1)
        # Unbiased pre-treatment cohort: all customers active in Aug-Sep (no Oct-Nov conditioning).
        active_pre_ids = set(
            deliv.loc[deliv["month_ist"].isin(cfg.pre_festive_months), "customer_id"].unique()
        )
        unbiased_pre = deliv.loc[
            deliv["customer_id"].isin(active_pre_ids) & deliv["month_ist"].isin(cfg.pre_festive_months)
        ]
        unbiased_post = deliv.loc[
            deliv["customer_id"].isin(active_pre_ids) & deliv["month_ist"].isin(cfg.festive_months)
        ]
        n_unb = max(len(active_pre_ids), 1)
        return {
            "existing_fest50_customers": len(exist_fest_ids),
            "unbiased_aug_sep_active_cohort_size": len(active_pre_ids),
            "unbiased_aug_sep_cm_per_customer": round(float(unbiased_pre["cm"].sum()) / n_unb, ROUND_2),
            "unbiased_oct_nov_cm_per_customer": round(float(unbiased_post["cm"].sum()) / n_unb, ROUND_2),
            "aug_sep_orders_per_customer": round(len(pre_sub) / n_cust, ROUND_2),
            "oct_nov_orders_per_customer": round(len(post_sub) / n_cust, ROUND_2),
            "aug_sep_gmv_per_customer": round(float(pre_sub["gmv"].sum()) / n_cust, ROUND_2),
            "oct_nov_gmv_per_customer": round(float(post_sub["gmv"].sum()) / n_cust, ROUND_2),
            "aug_sep_net_rev_per_customer": round(
                float(pre_sub["net_revenue"].sum()) / n_cust, ROUND_2
            ),
            "oct_nov_net_rev_per_customer": round(
                float(post_sub["net_revenue"].sum()) / n_cust, ROUND_2
            ),
            "aug_sep_cm_per_customer": round(float(pre_sub["cm"].sum()) / n_cust, ROUND_2),
            "oct_nov_cm_per_customer": round(float(post_sub["cm"].sum()) / n_cust, ROUND_2),
            "fest50_orders_avg_cm": round(float(fest_orders["cm"].mean()), ROUND_2),
            "fest50_total_cm_lakh": round(float(fest_orders["cm"].sum() / LAKH_DIVISOR), ROUND_2),
            "fest50_total_discount_cr": round(
                float(fest_orders["discount"].sum() / CRORE_DIVISOR), ROUND_4
            ),
            "pct_fest50_orders_with_negative_cm": round(
                float((fest_orders["cm"] < 0).mean() * PCT_SCALE), ROUND_2
            ),
            "fest50_gmv_buckets": {
                "299_to_350": int(fest_orders["gmv"].between(FEST_BUCKET_MIN, FEST_BUCKET_LOW).sum()),
                "350_to_450": int(
                    fest_orders["gmv"].between(FEST_BUCKET_LOW + FEST_BUCKET_EPS, FEST_BUCKET_MID).sum()
                ),
                "450_to_600": int(
                    fest_orders["gmv"].between(FEST_BUCKET_MID + FEST_BUCKET_EPS, FEST_BUCKET_HIGH).sum()
                ),
                "gt_600": int((fest_orders["gmv"] > FEST_BUCKET_HIGH).sum()),
            },
        }

    def _compute_influencer_did(self, sep_nov: pd.DataFrame) -> dict[str, Any]:
        """Compare Oct organic growth in 3 blitz metros vs 4 non-blitz control cities."""
        sep_org = sep_nov.loc[sep_nov["month_ist"] == SEP_MONTH].groupby("city")["organic"].sum()
        oct_org = sep_nov.loc[sep_nov["month_ist"] == OCT_MONTH].groupby("city")["organic"].sum()
        oct_inf = sep_nov.loc[sep_nov["month_ist"] == OCT_MONTH].groupby("city")["inf_spend"].sum()
        oct_inf_sg = sep_nov.loc[sep_nov["month_ist"] == OCT_MONTH].groupby("city")["influencer"].sum()

        t_sep = float(sep_org.reindex(INFLUENCER_TREATED_METROS).sum())
        t_oct = float(oct_org.reindex(INFLUENCER_TREATED_METROS).sum())
        c_sep = float(sep_org.reindex(INFLUENCER_CONTROL_CITIES).sum())
        c_oct = float(oct_org.reindex(INFLUENCER_CONTROL_CITIES).sum())
        t_growth = ((t_oct / t_sep) - 1.0) * PCT_SCALE
        c_growth = ((c_oct / c_sep) - 1.0) * PCT_SCALE

        return {
            "treated_metros": list(INFLUENCER_TREATED_METROS),
            "control_cities": list(INFLUENCER_CONTROL_CITIES),
            "treated_oct_inf_spend_inr": round(
                float(oct_inf.reindex(INFLUENCER_TREATED_METROS).sum()), ROUND_2
            ),
            "treated_oct_inf_cac_inr": round(
                float(
                    oct_inf.reindex(INFLUENCER_TREATED_METROS).sum()
                    / max(float(oct_inf_sg.reindex(INFLUENCER_TREATED_METROS).sum()), 1.0)
                ),
                ROUND_2,
            ),
            "control_oct_inf_cac_inr": round(
                float(
                    oct_inf.reindex(INFLUENCER_CONTROL_CITIES).sum()
                    / max(float(oct_inf_sg.reindex(INFLUENCER_CONTROL_CITIES).sum()), 1.0)
                ),
                ROUND_2,
            ),
            "treated_sep_to_oct_organic_growth_pct": round(t_growth, ROUND_2),
            "control_sep_to_oct_organic_growth_pct": round(c_growth, ROUND_2),
            "did_organic_halo_pp": round(t_growth - c_growth, ROUND_2),
        }

    def _test_influencer_organic_halo(self) -> dict[str, Any]:
        """Test within-city daily correlation and 3-metro DiD for influencer organic halo."""
        custs = self.dataset.customers_clean
        daily_ch = (
            custs.loc[custs["signup_date_ist"] >= self.config.project.analysis_start_date_ist]
            .groupby(["signup_date_ist", "city", "acquisition_channel"])["customer_id"]
            .count()
            .unstack(fill_value=0)
            .reset_index()
        )
        inf_spend = self.dataset.marketing_spend.loc[
            self.dataset.marketing_spend["channel"] == "influencer",
            ["date_ist", "city", "spend_inr"],
        ].rename(columns={"date_ist": "signup_date_ist", "spend_inr": "inf_spend"})
        panel = daily_ch.merge(inf_spend, on=["signup_date_ist", "city"], how="left").fillna(
            {"inf_spend": 0.0}
        )
        panel["month_ist"] = panel["signup_date_ist"].str.slice(0, YEAR_MONTH_PREFIX_LEN)
        sep_nov = panel.loc[panel["signup_date_ist"] >= INFLUENCER_START_DATE].copy()

        for src_col, dst_col in (
            ("inf_spend", "inf_resid"),
            ("organic", "org_resid"),
            ("influencer", "inf_signup_resid"),
        ):
            sep_nov[dst_col] = sep_nov[src_col] - sep_nov.groupby(["city", "month_ist"])[
                src_col
            ].transform("mean")

        r_org, p_org = stats.pearsonr(sep_nov["inf_resid"], sep_nov["org_resid"])
        r_inf, p_inf = stats.pearsonr(sep_nov["inf_resid"], sep_nov["inf_signup_resid"])
        slope_org = float(
            np.cov(sep_nov["inf_resid"], sep_nov["org_resid"])[0, 1]
            / max(float(np.var(sep_nov["inf_resid"])), VAR_FLOOR)
        )

        return {
            "within_city_month_corr_inf_spend_vs_organic": {
                "r": round(float(r_org), ROUND_4),
                "p_value": float(p_org),
                "slope_organic_signups_per_1000_inr": round(slope_org * THOUSAND_SCALE, ROUND_4),
            },
            "within_city_month_corr_inf_spend_vs_direct_influencer": {
                "r": round(float(r_inf), ROUND_4),
                "p_value": float(p_inf),
            },
            "october_metro_blitz_did": self._compute_influencer_did(sep_nov),
        }

    def _audit_non_hyd_shared_devices(self) -> dict[str, Any]:
        """Audit shared-device accounts outside the Hyderabad ring for coupon/referral abuse."""
        custs = self.dataset.customers_clean
        deliv = self.dataset.delivered_orders
        dev_cnt = custs.groupby("device_id")["customer_id"].count()
        shared_devs = dev_cnt.loc[dev_cnt >= self.config.eda.device_sharing_min_accounts].index
        non_ring_shared = custs.loc[
            custs["device_id"].isin(shared_devs) & ~custs["customer_id"].isin(self._ring_accounts)
        ]
        orders_nr = deliv.loc[deliv["customer_id"].isin(non_ring_shared["customer_id"])]
        welcome_orders = orders_nr.loc[orders_nr["coupon_code"] == "WELCOME100"]

        return {
            "non_ring_shared_devices": int(non_ring_shared["device_id"].nunique()),
            "non_ring_shared_accounts": int(len(non_ring_shared)),
            "accounts_by_city": non_ring_shared["city"].value_counts().to_dict(),
            "accounts_by_channel": non_ring_shared["acquisition_channel"].value_counts().to_dict(),
            "orders_per_account": round(len(orders_nr) / max(len(non_ring_shared), 1), ROUND_2),
            "welcome100_orders": int(len(welcome_orders)),
            "welcome100_discount_inr": round(float(welcome_orders["discount"].sum()), ROUND_2),
            "avg_cm_inr": round(_safe_mean(orders_nr["cm"]), ROUND_2),
            "total_refund_inr": round(float(orders_nr["refund_inr"].sum()), ROUND_2),
        }

    def _compute_within_city_a5(self, deliv: pd.DataFrame) -> dict[str, dict[str, float]]:
        """Check 30-day repeat penalty of late first orders inside each city."""
        ordered = deliv.sort_values(["customer_id", "order_ts_utc_dt", "order_id"]).copy()
        ordered["rk"] = ordered.groupby("customer_id").cumcount() + 1
        first = ordered.loc[
            ordered["rk"] == 1, ["customer_id", "order_ts_utc_dt", "date_ist", "is_late", "city"]
        ]
        second = ordered.loc[ordered["rk"] == 2, ["customer_id", "order_ts_utc_dt"]].rename(
            columns={"order_ts_utc_dt": "second_ts"}
        )
        elig = self.dataset.customers_clean.loc[
            self.dataset.customers_clean["signup_date_ist"] >= self.config.cohorts.signup_cutoff_ist,
            ["customer_id"],
        ]
        coh = elig.merge(first, on="customer_id").merge(second, on="customer_id", how="left")
        coh = coh.loc[
            coh["date_ist"].between(
                self.config.cohorts.a5_first_order_start_ist,
                self.config.cohorts.a5_first_order_end_ist,
            )
        ].copy()
        coh["rep30"] = (
            (coh["second_ts"] - coh["order_ts_utc_dt"])
            .dt.total_seconds()
            .le(self.config.cohorts.repeat_window_hours * SECONDS_PER_HOUR)
            .fillna(False)
        )
        city_a5 = coh.groupby(["city", "is_late"])["rep30"].mean().mul(PCT_SCALE).unstack().round(ROUND_2)
        return {
            str(city): {
                "ontime_pct": float(row.get(False, 0.0)),
                "late_pct": float(row.get(True, 0.0)),
                "penalty_pp": round(float(row.get(True, 0.0) - row.get(False, 0.0)), ROUND_2),
            }
            for city, row in city_a5.iterrows()
        }

    def _diagnose_sla_spikes(self) -> dict[str, Any]:
        """Diagnose July Mumbai monsoon spike and Oct–Nov congestion by city."""
        deliv = self.dataset.delivered_orders
        city_month_late = (
            deliv.pivot_table(index="city", columns="month_ist", values="is_late", aggfunc="mean")
            .mul(PCT_SCALE)
            .round(ROUND_2)
        )
        jul_daily = (
            deliv.loc[deliv["month_ist"] == JUL_MONTH]
            .groupby("date_ist")
            .agg(
                orders=("order_id", "count"),
                late_pct=("is_late", lambda s: round(float(s.mean() * PCT_SCALE), ROUND_2)),
            )
            .reset_index()
        )
        return {
            "city_month_late_pct": city_month_late.to_dict(orient="index"),
            "july_top10_late_days": jul_daily.sort_values("late_pct", ascending=False)
            .head(TOP_LATE_DAYS)
            .to_dict(orient="records"),
            "within_city_a5_repeat_pct": self._compute_within_city_a5(deliv),
        }

    def _analyze_stores(self) -> dict[str, Any]:
        """Profile all 25 dark stores on volume, SLA, picker load, and pre/post-FEST50 CM."""
        deliv = self.dataset.delivered_orders
        stores = self.dataset.stores_clean
        sep_nov = deliv.loc[deliv["month_ist"].isin([SEP_MONTH, NOV_MONTH])]

        store_summary = (
            deliv.groupby("store_id")
            .agg(
                total_orders=("order_id", "count"),
                late_pct=("is_late", lambda s: round(float(s.mean() * PCT_SCALE), ROUND_2)),
                avg_min=("delivered_minutes", lambda s: round(float(s.mean()), ROUND_2)),
                avg_cm=("cm", lambda s: round(float(s.mean()), ROUND_2)),
                total_cm_lakh=("cm", lambda s: round(float(s.sum() / LAKH_DIVISOR), ROUND_2)),
            )
            .reset_index()
            .merge(stores, on="store_id", how="left")
        )
        for prefix, month_key in (("sep", SEP_MONTH), ("nov", NOV_MONTH)):
            m_perf = (
                sep_nov.loc[sep_nov["month_ist"] == month_key]
                .groupby("store_id")
                .agg(
                    orders=("order_id", "count"),
                    late_pct=("is_late", lambda s: round(float(s.mean() * PCT_SCALE), ROUND_2)),
                    avg_cm=("cm", lambda s: round(float(s.mean()), ROUND_2)),
                )
                .rename(
                    columns={
                        "orders": f"{prefix}_orders",
                        "late_pct": f"{prefix}_late_pct",
                        "avg_cm": f"{prefix}_avg_cm",
                    }
                )
                .reset_index()
            )
            store_summary = store_summary.merge(m_perf, on="store_id", how="left")

        store_summary["nov_orders_per_picker"] = (
            store_summary["nov_orders"] / store_summary["current_pickers"]
        ).round(ROUND_2)
        new_stores = store_summary.loc[store_summary["open_date"] >= self.config.project.analysis_start_date_ist]
        return {
            "all_25_stores": store_summary.sort_values("nov_late_pct", ascending=False).to_dict(
                orient="records"
            ),
            "new_2026_stores": new_stores.to_dict(orient="records"),
        }

    def _analyze_channel_ltv(self) -> dict[str, Any]:
        """Compare paid channels on CAC, pre-FEST50 unit CM (excl. Hyderabad ring), and payback."""
        custs, deliv = self.dataset.customers_clean, self.dataset.delivered_orders
        pre_fest = deliv.loc[
            (deliv["date_ist"] < self.config.campaigns.festive_launch_date_ist)
            & (~deliv["customer_id"].isin(self._ring_accounts))
        ]
        apr_aug = custs.loc[
            custs["signup_date_ist"].between(
                self.config.cohorts.a5_first_order_start_ist,
                self.config.cohorts.a5_first_order_end_ist,
            )
            & (~custs["customer_id"].isin(self._ring_accounts))
        ]
        cust_pre = pre_fest.groupby("customer_id").agg(
            pre_orders=("order_id", "count"), pre_cm=("cm", "sum")
        )
        joined = apr_aug.merge(cust_pre, on="customer_id", how="left").fillna(0.0)
        tot_spend = self.dataset.marketing_spend.groupby("channel")["spend_inr"].sum()
        tot_signups = (
            custs.loc[custs["signup_date_ist"] >= self.config.project.analysis_start_date_ist]
            .groupby("acquisition_channel")["customer_id"]
            .count()
        )
        rows: list[dict[str, Any]] = []
        for ch in ["referral", "meta_ads", "google_ads", "influencer", "organic"]:
            sub = joined.loc[joined["acquisition_channel"] == ch]
            ch_spend, ch_signups = float(tot_spend.get(ch, 0.0)), int(tot_signups.get(ch, 0))
            oct_cac = self.part_a["A10"]["cac_by_channel"].get(ch, 0.0)
            has_cohort = len(sub) > 0
            avg_cm = _safe_mean(sub["pre_cm"]) if has_cohort else None
            avg_ord = _safe_mean(sub["pre_orders"]) if has_cohort else None
            cm_ord = (avg_cm / avg_ord) if (avg_cm is not None and avg_ord and avg_ord > 0) else None
            rows.append(
                {
                    "channel": ch,
                    "apr_nov_spend_inr": round(ch_spend, ROUND_2),
                    "apr_nov_signups": ch_signups,
                    "blended_apr_nov_cac_inr": round(ch_spend / ch_signups, ROUND_2) if ch_signups else 0.0,
                    "october_cac_inr": oct_cac,
                    "apr_aug_cohort_avg_orders_pre_fest": round(avg_ord, ROUND_2) if avg_ord is not None else None,
                    "apr_aug_cohort_avg_cm_pre_fest_excl_ring_inr": round(avg_cm, ROUND_2) if avg_cm is not None else None,
                    "cm_per_order_pre_fest_excl_ring_inr": round(cm_ord, ROUND_2) if cm_ord is not None else None,
                    "orders_to_payback_oct_cac": round(oct_cac / cm_ord, ROUND_2) if (oct_cac > 0 and cm_ord and cm_ord > 0) else None,
                }
            )
        return {"channel_unit_economics_excl_ring": rows}

    def _compute_v5_tier1_monthly_upside(self, sep_clean_cm: float) -> float:
        """Compute exact monthly incremental CM from scaling v5.0 to remaining Nov Tier-1 v4.9 traffic."""
        cfg = self.config.app_experiment
        sess = self.dataset.app_sessions
        nov_t1 = sess.loc[
            (sess["month_ist"] == NOV_MONTH) & (sess["city"].isin(TIER1_V5_CITIES))
        ]
        piv = (
            nov_t1.groupby(["city", "app_version"])["sessions"]
            .sum()
            .unstack(fill_value=0)
        )
        sep_orders_by_city = (
            self.dataset.delivered_orders.loc[
                (self.dataset.delivered_orders["month_ist"] == SEP_MONTH)
                & (~self.dataset.delivered_orders["customer_id"].isin(self._ring_accounts))
            ]
            .groupby("city")["order_id"]
            .count()
        )
        a8_cities = self.part_a["A8"]["city_breakdown"]
        incremental_orders = 0.0
        for city in TIER1_V5_CITIES:
            s49 = float(piv.loc[city, cfg.control_version])
            s50 = float(piv.loc[city, cfg.treatment_version])
            rem_share = s49 / max(s49 + s50, 1.0)
            rel_lift = a8_cities[city]["diff_pp"] / a8_cities[city]["conv_49_pct"]
            incremental_orders += float(sep_orders_by_city.get(city, 0)) * rem_share * rel_lift
        return incremental_orders * sep_clean_cm

    def _compute_action_inputs(self) -> dict[str, float]:
        """Extract strictly disjoint November run-rate financial sizing inputs for 90-day plan."""
        deliv = self.dataset.delivered_orders
        nov = deliv.loc[deliv["month_ist"] == NOV_MONTH]
        sep = deliv.loc[deliv["month_ist"] == SEP_MONTH]
        fest_code = self.config.campaigns.festive_coupon_code
        rate_min = self.config.cost_model.rider_per_minute_inr
        base_min = float(sep.loc[sep["store_id"] != BROKEN_STORE_ID, "delivered_minutes"].mean())

        ring_nov = nov.loc[nov["customer_id"].isin(self._ring_accounts)]
        # True mean-shift excess rider payout (no order-level clipping variance bias).
        b03_nov = nov.loc[nov["store_id"] == BROKEN_STORE_ID]
        other_nov = nov.loc[nov["store_id"] != BROKEN_STORE_ID]
        b03_exc = max(float(b03_nov["delivered_minutes"].mean()) - base_min, 0.0) * len(b03_nov) * rate_min
        other_exc = max(float(other_nov["delivered_minutes"].mean()) - base_min, 0.0) * len(other_nov) * rate_min

        # Disjoint Action #1: FEST50 negative CM strictly EXCLUDING ring refunds & excess rider overlap.
        fest_neg = nov.loc[(nov["coupon_code"] == fest_code) & (nov["cm"] < 0)]
        fest_ring_overlap = float(
            fest_neg.loc[fest_neg["customer_id"].isin(self._ring_accounts), "refund_inr"].sum()
        )
        fest_b03 = fest_neg.loc[fest_neg["store_id"] == BROKEN_STORE_ID]
        fest_other = fest_neg.loc[fest_neg["store_id"] != BROKEN_STORE_ID]
        fest_rider_overlap = (
            max(float(fest_b03["delivered_minutes"].mean()) - base_min, 0.0) * len(fest_b03)
            + max(float(fest_other["delivered_minutes"].mean()) - base_min, 0.0) * len(fest_other)
        ) * rate_min
        fest_disjoint_loss = float(-fest_neg["cm"].sum()) - fest_ring_overlap - fest_rider_overlap

        mkt = self.dataset.marketing_spend
        nov_inf = float(
            mkt.loc[(mkt["month_ist"] == NOV_MONTH) & (mkt["channel"] == "influencer"), "spend_inr"].sum()
        )
        oct_inf = float(
            mkt.loc[(mkt["month_ist"] == OCT_MONTH) & (mkt["channel"] == "influencer"), "spend_inr"].sum()
        )
        sep_clean_cm = float(sep.loc[~sep["customer_id"].isin(self._ring_accounts), "cm"].mean())
        return {
            "fest_nov_disc": float(nov.loc[nov["coupon_code"] == fest_code, "discount"].sum()),
            "fest_nov_raw_loss": float(-fest_neg["cm"].sum()),
            "fest_nov_disjoint_loss": fest_disjoint_loss,
            "ring_nov_refund": float(ring_nov["refund_inr"].sum()),
            "nov_inf": nov_inf,
            "oct_inf": oct_inf,
            "b03_excess_rider": b03_exc,
            "other_excess_rider": other_exc,
            "sep_clean_cm_per_order": sep_clean_cm,
            "v5_tier1_monthly_upside": self._compute_v5_tier1_monthly_upside(sep_clean_cm),
        }

    def _size_90_day_plan(self) -> list[dict[str, Any]]:
        """Size 5 ranked, strictly disjoint 90-day actions grounded in Nov run-rate."""
        vals = self._compute_action_inputs()
        return [
            {
                "rank": RANK_1,
                "action": "Sunset flat ₹150 FEST50 immediately; replace with margin-positive ₹599+ min-basket or first-order-only promo",
                "nov_gross_discount_burn_lakh": round(vals["fest_nov_disc"] / LAKH_DIVISOR, ROUND_2),
                "nov_raw_negative_cm_lakh": round(vals["fest_nov_raw_loss"] / LAKH_DIVISOR, ROUND_2),
                "estimated_monthly_impact_lakh": round(vals["fest_nov_disjoint_loss"] / LAKH_DIVISOR, ROUND_2),
                "measurement_kpi": "Weekly CM/order (target ≥ +₹20), avg basket GMV (recover ≥ ₹425), discount % of GMV (< 4%)",
            },
            {
                "rank": RANK_2,
                "action": "Suspend 4 colluding Hyderabad riders (RD1598, RD6214, RD8567, RD9255), block 9 devices / 126 accounts, enforce photo/OTP proof & device velocity caps",
                "estimated_monthly_impact_lakh": round(vals["ring_nov_refund"] / LAKH_DIVISOR, ROUND_2),
                "measurement_kpi": "Hyderabad refund rate (drop from 7.0% to ≤ 3.0% network norm) & per-rider refund-rate alerts (>8% auto-hold)",
            },
            {
                "rank": RANK_3,
                "action": "Pause influencer spend immediately (₹1,311–₹5,735 CAC, zero organic halo); bank ₹3.57L/mo cash or redeploy to Referral (₹116 CAC) & Meta Ads (₹181 CAC)",
                "nov_influencer_spend_lakh": round(vals["nov_inf"] / LAKH_DIVISOR, ROUND_2),
                "oct_influencer_spend_lakh": round(vals["oct_inf"] / LAKH_DIVISOR, ROUND_2),
                "estimated_monthly_impact_lakh": round(vals["nov_inf"] / LAKH_DIVISOR, ROUND_2),
                "measurement_kpi": "Blended paid CAC (< ₹175), 30-day repeat rate by channel, unique-device signup ratio (> 99.5%)",
            },
            {
                "rank": RANK_4,
                "action": "Audit & restaff Store B03 (+5 pickers, 7→12) and normalize network peak-hour SLA (true mean-shift rider savings + prevented −13.2 pp cohort churn)",
                "b03_nov_excess_rider_payout_lakh": round(vals["b03_excess_rider"] / LAKH_DIVISOR, ROUND_2),
                "network_nov_excess_rider_payout_lakh": round(vals["other_excess_rider"] / LAKH_DIVISOR, ROUND_2),
                "estimated_monthly_impact_lakh": round(
                    (vals["b03_excess_rider"] + vals["other_excess_rider"]) / LAKH_DIVISOR, ROUND_2
                ),
                "measurement_kpi": "B03 weekly late share (68.6% → < 5%), avg delivered_minutes (< 10.5 min), first-order 30-day repeat rate",
            },
            {
                "rank": RANK_5,
                "action": "Do NOT roll back App v5.0 — complete rollout across remaining 78% Tier-1 v4.9 traffic + harden BI pipeline (IST, dedup, Pune POS paise, Net Rev & CM)",
                "clean_sep_cm_per_order_inr": round(vals["sep_clean_cm_per_order"], ROUND_2),
                "estimated_monthly_impact_lakh": round(vals["v5_tier1_monthly_upside"] / LAKH_DIVISOR, ROUND_2),
                "measurement_kpi": "City×month stratified v5.0 lift (+0.74 pp held on 10% holdout), daily BI-to-Finance variance = ₹0",
            },
        ]
