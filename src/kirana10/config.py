"""Pydantic v2 configuration models for the Kirana10 analytics pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class RawFilesConfig(BaseModel):
    """Filenames for the six raw CSV datasets."""

    model_config = ConfigDict(frozen=True)

    orders: str
    customers: str
    refunds: str
    stores: str
    marketing_spend: str
    app_sessions: str


class PathsConfig(BaseModel):
    """Directory and file path configuration relative to repository root."""

    model_config = ConfigDict(frozen=True)

    raw_dir: Path
    processed_dir: Path
    docs_dir: Path
    experiments_dir: Path
    figures_dir: Path
    reports_dir: Path
    submissions_dir: Path
    files: RawFilesConfig


class ProjectConfig(BaseModel):
    """Core project metadata, team identity, and reporting calendar rules."""

    model_config = ConfigDict(frozen=True)

    name: str
    team_name: str
    team_code: str
    github_owner: str
    github_repo_name: str
    timezone: str
    week_start_day: str
    analysis_start_date_ist: str
    analysis_end_date_ist: str

    @property
    def github_repo_url(self) -> str:
        """Return the canonical public GitHub repository URL."""
        return f"https://github.com/{self.github_owner}/{self.github_repo_name}"


class CleaningConfig(BaseModel):
    """Data-cleaning rules and POS currency cutover configuration."""

    model_config = ConfigDict(frozen=True)

    qa_customer_prefix: str
    lab_store_id: str
    delivered_status: str
    cancelled_status: str
    paise_divisor: float = Field(gt=0)
    pos_paise_stores: list[str]
    pos_cutover_date_ist: str
    pos_outlier_gmv_threshold_inr: float = Field(gt=0)
    monitored_currency_columns: list[str]


class CostModelConfig(BaseModel):
    """Official Finance contribution margin cost-model parameters."""

    model_config = ConfigDict(frozen=True)

    cogs_rate_of_gmv: float = Field(ge=0, le=1)
    rider_base_payout_inr: float = Field(ge=0)
    rider_per_minute_inr: float = Field(ge=0)
    packaging_cost_inr: float = Field(ge=0)
    payment_gateway_rate: float = Field(ge=0, le=1)
    payment_gateway_methods: list[str]
    cod_method: str


class SlaConfig(BaseModel):
    """Delivery SLA and broken-store alerting parameters."""

    model_config = ConfigDict(frozen=True)

    late_grace_minutes: float = Field(ge=0)
    broken_store_late_threshold: float = Field(gt=0, lt=1)


class CohortConfig(BaseModel):
    """Cohort definition parameters for repeat-purchase analysis."""

    model_config = ConfigDict(frozen=True)

    repeat_window_hours: float = Field(gt=0)
    signup_cutoff_ist: str
    a4_first_order_month: str
    a5_first_order_start_ist: str
    a5_first_order_end_ist: str


class CampaignConfig(BaseModel):
    """Promotional campaign analysis parameters."""

    model_config = ConfigDict(frozen=True)

    festive_coupon_code: str
    festive_launch_date_ist: str
    pre_festive_months: list[str]
    festive_months: list[str]


class AppExperimentConfig(BaseModel):
    """App version conversion analysis window and labels."""

    model_config = ConfigDict(frozen=True)

    start_date_ist: str
    end_date_ist: str
    control_version: str
    treatment_version: str


class MarketingConfig(BaseModel):
    """Paid marketing CAC evaluation parameters."""

    model_config = ConfigDict(frozen=True)

    target_month: str
    paid_channels: list[str]


class DashboardBenchmarkConfig(BaseModel):
    """Reported headline BI dashboard figures from the CEO email."""

    model_config = ConfigDict(frozen=True)

    april_reported_gmv_crore: float
    november_reported_gmv_crore: float
    reported_growth_pct: float


class EdaConfig(BaseModel):
    """Diagnostic thresholds for automated EDA and fraud ring detection."""

    model_config = ConfigDict(frozen=True)

    top_n_preview: int = Field(gt=0)
    fraud_min_refunds_per_rider: int = Field(gt=0)
    fraud_rider_min_rate: float = Field(gt=0, lt=1)
    fraud_customer_min_ring_refunds: int = Field(gt=0)
    fraud_hyd_min_total_refunds: int = Field(gt=0)
    fraud_refund_rate_zscore: float = Field(gt=0)
    device_sharing_min_accounts: int = Field(ge=2)


class KiranaConfig(BaseModel):
    """Top-level validated configuration for Kirana10 analytics."""

    model_config = ConfigDict(frozen=True)

    project: ProjectConfig
    paths: PathsConfig
    cleaning: CleaningConfig
    cost_model: CostModelConfig
    sla: SlaConfig
    cohorts: CohortConfig
    campaigns: CampaignConfig
    app_experiment: AppExperimentConfig
    marketing: MarketingConfig
    dashboard_benchmark: DashboardBenchmarkConfig
    eda: EdaConfig

    def resolve_raw_path(self, repo_root: Path, table_key: str) -> Path:
        """Resolve the full path to a named raw CSV file.

        Args:
            repo_root: Workspace root directory.
            table_key: Field name on ``paths.files`` (e.g., ``orders``).

        Returns:
            Resolved path to the CSV file.

        Raises:
            AttributeError: If ``table_key`` is not defined in ``paths.files``.
        """
        filename: str = getattr(self.paths.files, table_key)
        return repo_root / self.paths.raw_dir / filename


def load_config(config_path: Path) -> KiranaConfig:
    """Load and validate a YAML configuration file into a frozen ``KiranaConfig``.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        Validated ``KiranaConfig`` instance.

    Raises:
        FileNotFoundError: If ``config_path`` does not exist.
    """
    raw_text = config_path.read_text(encoding="utf-8")
    payload: dict[str, Any] = yaml.safe_load(raw_text)
    return KiranaConfig.model_validate(payload)
