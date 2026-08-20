"""
Schémas Pydantic v2 pour le Mode Observation Pure (Étape 9).

⚠️ Mode Observation Pure :
- Signaux théoriques et décisions simulées à titre informatif.
- Aucun ordre réel, aucune modification de portefeuille, aucun débit de frais.
- no_execution = True permanent.
"""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ObservationAction(StrEnum):
    BUY_SIGNAL = "BUY_SIGNAL"
    SELL_SIGNAL = "SELL_SIGNAL"
    STOP_LOSS_WARNING = "STOP_LOSS_WARNING"
    HOLD = "HOLD"
    DATA_UNAVAILABLE = "DATA_UNAVAILABLE"


class ObservationSignal(BaseModel):
    """Signal théorique calculé sur données de marché publiques."""

    model_config = ConfigDict(from_attributes=True)

    symbol: str
    last_price: float = Field(ge=0.0, description="Dernier cours public USDT")
    timestamp_utc: str
    score: float = Field(ge=0.0, le=100.0, description="Score composite 0-100")
    score_confidence: Literal["low", "medium", "high"]
    warning_message: str | None = None
    return_7d: float | None = None
    return_30d: float | None = None
    volatility: float | None = None
    max_drawdown: float | None = None
    sharpe: float | None = None
    sortino: float | None = None
    btc_correlation: float | None = None
    data_quality: float = Field(ge=0.0, le=1.0, default=1.0)
    candles_used: int = Field(ge=0, default=0)


class ObservationDecision(BaseModel):
    """Décision théorique simulée sans exécution."""

    model_config = ConfigDict(from_attributes=True)

    symbol: str
    action: ObservationAction
    current_weight_pct: float = Field(
        ge=0.0, le=100.0, description="Poids actuel dans le portefeuille virtuel (%)"
    )
    target_weight_pct: float = Field(
        ge=0.0, le=100.0, description="Poids théorique calculé par la stratégie (%)"
    )
    drift_pct: float = Field(
        ge=-100.0, le=100.0, description="Dérive théorique = Cible - Actuel (%)"
    )
    estimated_trade_amount_usdt: float = Field(
        ge=0.0, default=0.0, description="Montant théorique pour réaligner l'allocation (USDT)"
    )
    estimated_fees_usdt: float = Field(
        ge=0.0, default=0.0, description="Frais de courtage estimés (informatif)"
    )
    estimated_slippage_usdt: float = Field(
        ge=0.0, default=0.0, description="Slippage d'exécution estimé (informatif)"
    )
    reason: str
    confidence: Literal["low", "medium", "high"]
    generated_at_utc: str
    no_execution: Literal[True] = True
    disclaimer: str = "Signal théorique non exécuté — aucune recommandation financière."


class ObservationStatusResponse(BaseModel):
    """Statut du mode observation et fraîcheur des données publiques."""

    model_config = ConfigDict(from_attributes=True)

    mode: str = "OBSERVATION_PURE"
    is_refreshing: bool = False
    cooldown_seconds: int = Field(ge=0, default=15)
    retry_after_seconds: int = Field(ge=0, default=0)
    last_refresh_at_utc: str | None = None
    markets_analyzed_count: int = Field(ge=0, default=0)
    universe_mode: str = "survivor_only"
    survivorship_warning: str = (
        "Univers constitué d'actifs actuellement actifs sur l'exchange (survivor_only)."
    )
    disclaimer: str = "Ces signaux ne constituent ni un conseil financier ni une recommandation d’achat ou de vente."


class ObservationSnapshotItem(BaseModel):
    """Élément d'historique paginé d'observation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp_utc: str
    markets_analyzed_count: int = Field(ge=0, default=0)
    universe_mode: str = "survivor_only"
    signals: list[ObservationSignal] = []
    decisions: list[ObservationDecision] = []
    created_at: str


class ObservationHistoryResponse(BaseModel):
    """Réponse paginée de l'historique d'observation."""

    model_config = ConfigDict(from_attributes=True)

    total: int = Field(ge=0, default=0)
    limit: int = Field(ge=1, default=20)
    offset: int = Field(ge=0, default=0)
    snapshots: list[ObservationSnapshotItem] = []
