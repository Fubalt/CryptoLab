"""
Schémas Pydantic et Énumérations pour le Paper Trading (Étape 11).
"""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PaperSchedulerState(StrEnum):
    """Machine à états du scheduler de paper trading."""

    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    EMERGENCY_STOPPED = "emergency_stopped"
    DEGRADED = "degraded"
    ERROR = "error"


class PaperCycleStatus(StrEnum):
    """Statut d'exécution d'un cycle de paper trading."""

    SUCCESS = "success"
    SKIPPED = "skipped"
    DEGRADED = "degraded"
    ERROR = "error"
    ABORTED = "aborted"
    ALREADY_PROCESSED = "already_processed"


class PaperStartRequest(BaseModel):
    """Requête de démarrage de la boucle automatisée."""

    confirmation: bool = Field(
        ...,
        description="Confirmation explicite de l'utilisateur obligatoire pour activer la simulation",
    )
    interval_hours: int = Field(
        default=24,
        ge=1,
        le=168,
        description="Intervalle en heures entre deux cycles d'évaluation (1 à 168h)",
    )
    strategy_id: str = Field(
        default="baseline_momentum",
        min_length=1,
        max_length=64,
        description="Identifiant de la stratégie quantitative",
    )
    portfolio_id: int = Field(
        default=1,
        gt=0,
        description="ID du portefeuille virtuel à gérer",
    )


class PaperRunOnceRequest(BaseModel):
    """Requête d'exécution immédiate d'un cycle unique (Manuel)."""

    confirmation: bool = Field(
        ...,
        description="Confirmation explicite que ce cycle modifiera le portefeuille fictif",
    )
    strategy_id: str = Field(
        default="baseline_momentum",
        min_length=1,
        max_length=64,
        description="Identifiant de la stratégie quantitative",
    )
    portfolio_id: int = Field(
        default=1,
        gt=0,
        description="ID du portefeuille virtuel à gérer",
    )


class PaperRunOnceResponse(BaseModel):
    """Résultat détaillé de l'exécution d'un cycle unique."""

    cycle_id: str
    status: str  # 'success' | 'skipped' | 'degraded' | 'error' | 'already_processed' | 'aborted'
    executed: bool
    portfolio_modified: bool
    orders_simulated_count: int
    candle_timestamp: str | None = None
    execution_timestamp: str | None = None
    skip_reason: str | None = None
    cash_before: float
    cash_after: float
    portfolio_value_before: float
    portfolio_value_after: float
    fees_usdt: float = 0.0
    slippage_usdt: float = 0.0
    message: str


class PaperStatusResponse(BaseModel):
    """Statut complet du Paper Runner et compteurs d'audit."""

    model_config = ConfigDict(from_attributes=True)

    mode: str = Field(default="PAPER_TRADING_STRICT_SIMULATION")
    state: PaperSchedulerState = Field(..., description="État courant de la machine à états")
    strategy_id: str = Field(default="baseline_momentum")
    portfolio_id: int = Field(default=1)
    interval_hours: int = Field(default=24)
    last_cycle_at_utc: str | None = Field(default=None)
    last_cycle_status: str | None = Field(default=None)
    last_candle_timestamp: str | None = Field(default=None)
    next_cycle_estimated_utc: str | None = Field(default=None)
    success_count: int = Field(default=0)
    skipped_count: int = Field(default=0)
    degraded_count: int = Field(default=0)
    error_count: int = Field(default=0)
    is_emergency_stopped: bool = Field(default=False)
    lock_active: bool = Field(default=False)


class PaperLogItem(BaseModel):
    """Représentation d'une entrée de journal d'audit immuable."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    cycle_id: str
    portfolio_id: int
    strategy_id: str
    cycle_type: str
    candle_timestamp: str
    signal_timestamp: str
    execution_timestamp: str | None
    started_at: datetime
    completed_at: datetime | None
    status: str
    skip_reason: str | None
    data_source: str
    candle_count: int
    orders_simulated_count: int
    fees_usdt: float
    slippage_usdt: float
    cash_before: float
    cash_after: float
    portfolio_value_before: float
    portfolio_value_after: float
    error_code: str | None
    error_message: str | None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class PaperLogsResponse(BaseModel):
    """Réponse paginée pour la consultation des logs d'audit."""

    total: int
    limit: int
    offset: int
    items: list[PaperLogItem]
