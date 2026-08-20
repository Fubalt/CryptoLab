"""
Modèles SQLAlchemy : BacktestRun et BacktestResult.

⚠️ Simulation historique en paper trading uniquement.
"""

import json
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class BacktestStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BacktestRun(Base):
    """
    Configuration, statut et progression d'un run de backtest historique.
    """

    __tablename__ = "backtest_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, default="Backtest")
    start_date: Mapped[str] = mapped_column(String(20), nullable=False)
    end_date: Mapped[str] = mapped_column(String(20), nullable=False)
    initial_capital: Mapped[float] = mapped_column(Float, nullable=False, default=10000.0)

    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=BacktestStatus.PENDING, index=True
    )
    progress_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    current_simulated_date: Mapped[str | None] = mapped_column(String(30), nullable=True)

    universe_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="survivor_only")
    survivorship_warning: Mapped[str | None] = mapped_column(Text, nullable=True)

    config_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    train_split_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.60)
    val_split_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.20)
    test_split_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.20)

    started_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relation vers le résultat complet
    result: Mapped["BacktestResult | None"] = relationship(
        "BacktestResult",
        back_populates="run",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def get_config(self) -> dict:
        if self.config_json:
            try:
                return json.loads(self.config_json)
            except Exception:
                return {}
        return {}

    def __repr__(self) -> str:
        return f"<BacktestRun id={self.id} status={self.status} progress={self.progress_pct:.1f}%>"


class BacktestResult(Base):
    """
    Résultats détaillés d'un backtest : métriques de risque/rendement, courbe d'equity et trades.
    """

    __tablename__ = "backtest_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("backtest_runs.id"), nullable=False, unique=True, index=True
    )

    # ─── Métriques Clés ──────────────────────────────────────
    total_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    cagr: Mapped[float | None] = mapped_column(Float, nullable=True)
    volatility_ann: Mapped[float | None] = mapped_column(Float, nullable=True)
    sharpe: Mapped[float | None] = mapped_column(Float, nullable=True)
    sortino: Mapped[float | None] = mapped_column(Float, nullable=True)
    calmar: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_drawdown: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_drawdown_duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    win_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    profit_factor: Mapped[float | None] = mapped_column(Float, nullable=True)
    trade_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_fees_usdt: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_slippage_usdt: Mapped[float | None] = mapped_column(Float, nullable=True)
    turnover_annual: Mapped[float | None] = mapped_column(Float, nullable=True)

    # ─── Benchmarks ──────────────────────────────────────────
    benchmark_btc_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    benchmark_btc_cagr: Mapped[float | None] = mapped_column(Float, nullable=True)
    benchmark_btc_sharpe: Mapped[float | None] = mapped_column(Float, nullable=True)
    benchmark_btc_max_drawdown: Mapped[float | None] = mapped_column(Float, nullable=True)

    benchmark_equal_weight_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    benchmark_equal_weight_cagr: Mapped[float | None] = mapped_column(Float, nullable=True)
    benchmark_equal_weight_sharpe: Mapped[float | None] = mapped_column(Float, nullable=True)
    benchmark_equal_weight_max_drawdown: Mapped[float | None] = mapped_column(Float, nullable=True)

    alpha_btc: Mapped[float | None] = mapped_column(Float, nullable=True)
    beta_btc: Mapped[float | None] = mapped_column(Float, nullable=True)

    # ─── Séries & Détails JSON ───────────────────────────────
    # Liste d'objets {date, total_value, cash_value, positions_value, daily_return, drawdown_pct, btc_val, ew_val}
    equity_curve_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Liste de trades d'audit détaillés
    trades_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Métriques détaillées par split (train/val/test)
    split_metrics_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Synthèse et conclusion expérimentale
    conclusion_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Limites méthodologiques
    limitations_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relation inverse
    run: Mapped["BacktestRun"] = relationship("BacktestRun", back_populates="result")

    def get_equity_curve(self) -> list:
        if self.equity_curve_json:
            try:
                return json.loads(self.equity_curve_json)
            except Exception:
                return []
        return []

    def get_trades(self) -> list:
        if self.trades_json:
            try:
                return json.loads(self.trades_json)
            except Exception:
                return []
        return []

    def get_split_metrics(self) -> dict:
        if self.split_metrics_json:
            try:
                return json.loads(self.split_metrics_json)
            except Exception:
                return {}
        return {}

    def get_conclusion(self) -> dict:
        if self.conclusion_json:
            try:
                return json.loads(self.conclusion_json)
            except Exception:
                return {}
        return {}

    def get_limitations(self) -> list:
        if self.limitations_json:
            try:
                return json.loads(self.limitations_json)
            except Exception:
                return []
        return []

    def __repr__(self) -> str:
        return (
            f"<BacktestResult run_id={self.run_id} return={self.total_return:.2%}>"
            if self.total_return is not None
            else f"<BacktestResult run_id={self.run_id}>"
        )
