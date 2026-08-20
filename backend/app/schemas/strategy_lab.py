"""
Schémas Pydantic v2 pour le Strategy Lab (Étape 10).
"""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.backtest import BacktestMetricsResponse, PeriodSplitMetrics


class StrategyFamily(StrEnum):
    BASELINE = "baseline"
    BTC_REGIME_FILTER = "btc_regime_filter"
    CORE_SATELLITE = "core_satellite"
    VOLATILITY_FILTER = "volatility_filter"
    LOW_TURNOVER = "low_turnover"


class StrategyVerdict(StrEnum):
    NOT_COMPARABLE = "not_comparable"
    REJECTED = "rejected"
    PROMISING_ON_VALIDATION = "promising_on_validation"
    OVERFITTED_CANDIDATE = "overfitted_candidate"
    ROBUST_CANDIDATE = "robust_candidate"


class StrategyVariantInfo(BaseModel):
    variant_id: str
    family: StrategyFamily
    name: str
    description: str
    warmup_days_required: int
    params: dict[str, Any]


class StrategyComparisonItem(BaseModel):
    variant_id: str
    family: StrategyFamily
    name: str
    is_baseline: bool
    warmup_days: int
    comparison_eligibility: bool
    not_comparable_reason: str | None = None
    evaluated_days_by_split: dict[str, int]
    not_comparable_splits: list[str] = Field(default_factory=list)
    params: dict[str, Any]

    # Métriques
    metrics_total: BacktestMetricsResponse | None = None
    metrics_splits: dict[str, PeriodSplitMetrics] | None = None
    turnover_annualized: float = 0.0
    cost_drag_pct: float = 0.0

    # Évaluation vs BTC
    outperformed_btc_train: bool = False
    outperformed_btc_val: bool = False
    outperformed_btc_test: bool = False

    # Classement & Verdict
    multi_criteria_score: float | None = None
    multi_criteria_rank: int | None = None
    selection_verdict: StrategyVerdict
    failure_reasons: list[str] = Field(default_factory=list)
    deflated_sharpe_disclaimer: str | None = None


class StrategyComparisonRequest(BaseModel):
    start_date: str | None = None
    end_date: str | None = None
    initial_capital: float = Field(default=10000.0, ge=100.0, le=1000000.0)
    taker_fee_pct: float = Field(default=0.006, ge=0.0, le=0.05)
    maker_fee_pct: float = Field(default=0.004, ge=0.0, le=0.05)
    slippage_pct: float = Field(default=0.002, ge=0.0, le=0.05)
    train_split_pct: float = Field(default=0.60, ge=0.30, le=0.80)
    val_split_pct: float = Field(default=0.20, ge=0.10, le=0.40)


class StrategyComparisonResponse(BaseModel):
    session_id: int
    evaluated_at_utc: str
    data_source: str = "sqlite_ohlcv_cache"
    synthetic_data_used: bool = False
    candles_used: int
    symbols_used: list[str]
    data_start: str
    data_end: str
    execution_engine_id: str = "cryptolab_event_driven_v1"
    dataset_period: dict[str, str]
    split_dates: dict[str, dict[str, Any]]
    total_candles_in_dataset: int
    number_of_variants_tested: int
    number_of_parameter_configurations: int
    number_of_variants_selected: int
    selection_method: str = "multi_criteria_validation_split"
    selected_on_split: str = "validation"
    multiple_testing_warning: str
    deflated_sharpe_available: bool = False
    deflated_sharpe_status: str = "not_implemented"
    universe_mode: str = "survivor_only"
    survivorship_warning: str
    disclaimer: str
    benchmark_btc_total: BacktestMetricsResponse
    benchmark_btc_splits: dict[str, PeriodSplitMetrics]
    variants: list[StrategyComparisonItem]
