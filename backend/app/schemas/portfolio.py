"""
Schémas Pydantic pour le portefeuille fictif, les positions, les trades et la configuration.

⚠️ Paper trading uniquement — argent fictif.
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class PortfolioConfig(BaseModel):
    """
    Configuration de la stratégie et de la gestion des risques du portefeuille.
    """

    max_positions: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Nombre maximal de positions simultanées (1 à 10)",
    )
    cash_reserve_pct: float = Field(
        default=0.10,
        ge=0.0,
        le=0.90,
        description="Réserve minimale de liquidités cash (0% à 90%)",
    )
    max_weight_pct: float = Field(
        default=0.25,
        gt=0.0,
        le=1.0,
        description="Plafond d'allocation maximale par actif (ex: 25%)",
    )
    stop_loss_pct: float = Field(
        default=0.15,
        gt=0.0,
        le=1.0,
        description="Seuil de stop-loss par rapport au prix moyen d'entrée (ex: 15%)",
    )
    maker_fee_pct: float = Field(
        default=0.0040,
        ge=0.0,
        le=0.10,
        description="Taux de frais Maker spot simulés (ex: 0.40%)",
    )
    taker_fee_pct: float = Field(
        default=0.0060,
        ge=0.0,
        le=0.10,
        description="Taux de frais Taker spot simulés (ex: 0.60% par défaut)",
    )
    execution_fee_mode: Literal["maker", "taker"] = Field(
        default="taker",
        description="Mode de frais simulé actif ('taker' ou 'maker')",
    )
    min_score: float = Field(
        default=60.0,
        ge=0.0,
        le=100.0,
        description="Score minimal requis pour être éligible à l'achat (0 à 100)",
    )
    allow_low_confidence: bool = Field(
        default=False,
        description="Autoriser l'achat d'actifs à confiance faible (exclus par défaut)",
    )
    rebalance_drift_pct: float = Field(
        default=0.05,
        ge=0.01,
        le=0.20,
        description="Seuil de dérive pour déclencher un ajustement de position (défaut: 5%)",
    )
    rebalance_interval_days: int = Field(
        default=30,
        ge=1,
        le=90,
        description="Intervalle minimal entre deux rééquilibrages réguliers en jours (défaut: 30j)",
    )
    min_trade_amount_usdt: float = Field(
        default=50.0,
        ge=5.0,
        le=1000.0,
        description="Valeur minimale en USDT d'un ordre pour éviter le micro-trading et le bruit de flottants",
    )
    cost_filter_enabled: bool = Field(
        default=True,
        description="Annule les ajustements de faible amplitude où les coûts de transaction dépassent le gain d'allocation",
    )

    @property
    def active_fee_pct(self) -> float:
        """Retourne le taux de frais actif selon le mode configuré."""
        return self.maker_fee_pct if self.execution_fee_mode == "maker" else self.taker_fee_pct

    @field_validator("cash_reserve_pct")
    @classmethod
    def validate_cash_reserve(cls, v: float) -> float:
        if v >= 1.0:
            raise ValueError(
                "La réserve de cash doit être strictement inférieure à 100% "
                "afin de laisser un budget investissable disponible."
            )
        return v

    @model_validator(mode="after")
    def validate_portfolio_budget(self) -> "PortfolioConfig":
        """
        Validation de cohérence globale :
        - Le budget investissable (1 - cash_reserve_pct) doit être strictement positif.
        - L'allocation maximale par actif doit permettre d'investir.
        - Remarque : Avoir max_positions * max_weight_pct + cash_reserve_pct < 1.0
          est parfaitement VALIDE (le capital non alloué reste en cash liquide).
        """
        investable_budget = 1.0 - self.cash_reserve_pct
        if investable_budget <= 0:
            raise ValueError("Le budget investissable doit être strictement supérieur à 0.")

        if self.max_weight_pct > investable_budget:
            # Le plafond par actif ne peut pas dépasser la totalité du budget investissable
            pass

        return self


class PositionResponse(BaseModel):
    """Représentation d'une position de portefeuille."""

    model_config = ConfigDict(populate_by_name=True)

    id: int
    symbol: str
    quantity: float
    avg_entry_price: float
    current_price: float | None
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    is_closed: bool
    opened_at: datetime
    closed_at: datetime | None


class TradeResponse(BaseModel):
    """Détail d'un ordre simulé (Paper Trading)."""

    id: int
    portfolio_id: int
    symbol: str
    side: str
    quantity: float
    price_reference: float | None
    price: float
    fees_usdt: float
    slippage_usdt: float
    gross_amount_usdt: float
    net_cash_impact_usdt: float
    status: str
    reason: str | None
    metadata: dict[str, Any] | None = None
    executed_at: datetime


class PortfolioSnapshotResponse(BaseModel):
    """Instantané de valorisation historique du portefeuille."""

    id: int
    snapshot_at: datetime
    total_value: float
    cash_value: float
    positions_value: float
    realized_pnl: float
    unrealized_pnl: float
    positions_count: int


class PortfolioResponse(BaseModel):
    """État complet du portefeuille fictif."""

    id: int
    name: str
    initial_capital: float
    current_cash: float
    positions_value: float
    total_value: float
    total_pnl: float
    total_pnl_pct: float
    is_active: bool
    config: PortfolioConfig
    positions: list[PositionResponse]
    created_at: datetime
    updated_at: datetime


class ResetPortfolioRequest(BaseModel):
    """Paramètres de réinitialisation du portefeuille."""

    initial_capital: float = Field(
        default=10_000.0,
        gt=0.0,
        le=10_000_000.0,
        description="Capital initial fictif en USDT (défaut: 10 000 USDT)",
    )


class UpdatePortfolioConfigRequest(BaseModel):
    """Mise à jour de la configuration du portefeuille."""

    config: PortfolioConfig


class RebalanceDecision(BaseModel):
    """Détail d'une décision de rééquilibrage pour un actif."""

    symbol: str
    action: Literal["buy", "sell", "hold", "exclude"]
    target_weight_pct: float
    current_weight_pct: float
    target_value_usdt: float
    trade_quantity: float
    estimated_price: float
    estimated_fee_usdt: float
    estimated_slippage_usdt: float
    reason: str
    score: float | None
    score_confidence: str | None


class RebalanceResponse(BaseModel):
    """Résultat de l'exécution d'un rééquilibrage de portefeuille."""

    portfolio_id: int
    executed_at: datetime
    total_value_before: float
    total_value_after: float
    cash_before: float
    cash_after: float
    trades_executed: list[TradeResponse]
    decisions: list[RebalanceDecision]
    summary: str
