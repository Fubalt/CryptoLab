"""
Schémas Pydantic pour le moteur de backtesting historique.

⚠️ Données publiques uniquement — simulation d'évaluation sans ordre réel.
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.portfolio import PortfolioConfig


class BacktestRequest(BaseModel):
    """Paramètres d'exécution d'un backtest historique."""

    name: str = Field(default="Backtest Stratégie", description="Nom descriptif du run")
    start_date: str = Field(default="2023-01-01", description="Date de début ISO (YYYY-MM-DD)")
    end_date: str = Field(default="2023-12-31", description="Date de fin ISO (YYYY-MM-DD)")
    initial_capital: float = Field(
        default=10000.0, gt=0.0, le=10_000_000.0, description="Capital initial fictif en USDT"
    )
    config: PortfolioConfig = Field(
        default_factory=PortfolioConfig, description="Paramètres de gestion du risque"
    )
    train_split_pct: float = Field(
        default=0.60, ge=0.10, le=0.90, description="Fraction de la période allouée au Train"
    )
    val_split_pct: float = Field(
        default=0.20, ge=0.0, le=0.50, description="Fraction de la période allouée à la Validation"
    )


class BacktestStatusResponse(BaseModel):
    """Statut d'avancement d'un run asynchrone."""

    model_config = ConfigDict(from_attributes=True)

    run_id: int
    name: str
    status: Literal["pending", "running", "completed", "failed", "cancelled"]
    progress_pct: float
    current_simulated_date: str | None = None
    universe_mode: str
    survivorship_warning: str | None = None
    started_at: datetime
    completed_at: datetime | None = None
    error_message: str | None = None


class BacktestTradeResponse(BaseModel):
    """Audit détaillé d'une transaction simulée en backtest."""

    model_config = ConfigDict(from_attributes=True)

    symbol: str
    side: Literal["buy", "sell"]
    quantity: float
    signal_timestamp: str
    signal_price: float
    execution_timestamp: str
    execution_reference_price: float
    execution_price: float
    fees_usdt: float
    slippage_usdt: float
    gross_amount_usdt: float
    net_cash_impact_usdt: float
    reason: str
    position_open_timestamp: str | None = None
    metadata: dict[str, Any] | None = None


class BacktestDailyEquityPoint(BaseModel):
    """Point journalier de la courbe d'equity et des benchmarks."""

    date: str
    total_value: float
    cash_value: float
    positions_value: float
    daily_return: float
    drawdown_pct: float
    benchmark_btc_value: float
    benchmark_equal_weight_value: float


class BacktestMetricsResponse(BaseModel):
    """Métriques complètes de performance et de risque du backtest."""

    total_return: float | None = None
    net_return: float | None = None
    gross_return: float | None = None
    cagr: float | None = None
    gross_cagr: float | None = None
    cost_drag_usdt: float | None = None
    cost_drag_pct: float | None = None
    total_fees_pct: float | None = None
    total_slippage_pct: float | None = None
    volatility_ann: float | None = None
    sharpe: float | None = None
    sortino: float | None = None
    calmar: float | None = None
    max_drawdown: float | None = None
    max_drawdown_duration_days: int | None = None
    win_rate: float | None = None
    profit_factor: float | None = None
    trade_count: int | None = None
    total_fees_usdt: float | None = None
    total_slippage_usdt: float | None = None
    turnover_annual: float | None = None

    # Benchmarks
    benchmark_btc_return: float | None = None
    benchmark_btc_cagr: float | None = None
    benchmark_btc_sharpe: float | None = None
    benchmark_btc_max_drawdown: float | None = None

    benchmark_equal_weight_return: float | None = None
    benchmark_equal_weight_cagr: float | None = None
    benchmark_equal_weight_sharpe: float | None = None
    benchmark_equal_weight_max_drawdown: float | None = None

    alpha_btc: float | None = None
    beta_btc: float | None = None


class ExperimentalConclusion(BaseModel):
    """Synthèse et conclusions expérimentales du backtest."""

    outperformed_btc: bool
    profitable_net: bool
    profitable_gross: bool
    total_friction_cost_usdt: float
    confidence_level: str = "limited_survivor_only"
    summary_text: str
    sample_period_warning: str = (
        "Avertissement : Une seule période de test historique ne permet pas de conclure "
        "sur la viabilité future de la stratégie. Les performances passées ne préjugent pas des performances futures."
    )


class PeriodSplitMetrics(BaseModel):
    """Métriques détaillées pour une sous-période (Train / Validation / Test)."""

    start_date: str
    end_date: str
    days: int
    net_return: float
    gross_return: float
    net_cagr: float
    gross_cagr: float
    volatility_ann: float
    sharpe: float
    sortino: float
    max_drawdown: float
    benchmark_btc_return: float
    cost_drag_usdt: float
    cost_drag_pct: float
    trade_count: int


class BacktestRunResponse(BaseModel):
    """Rapport complet d'un run de backtest historique."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    start_date: str
    end_date: str
    initial_capital: float
    status: str
    progress_pct: float
    universe_mode: str
    survivorship_warning: str | None = None
    warmup_days: int = 30
    universe_size: int = 20
    assets_with_data: int = 20
    rebalance_frequency: str = "monthly"
    config: PortfolioConfig
    train_split_pct: float
    val_split_pct: float
    test_split_pct: float
    started_at: datetime
    completed_at: datetime | None = None
    error_message: str | None = None

    metrics: BacktestMetricsResponse | None = None
    experimental_conclusion: ExperimentalConclusion | None = None
    limitations: list[str] = Field(default_factory=list)
    equity_curve: list[BacktestDailyEquityPoint] = Field(default_factory=list)
    trades: list[BacktestTradeResponse] = Field(default_factory=list)
    split_metrics: dict[str, PeriodSplitMetrics] | None = None
