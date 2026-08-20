"""
Registre et Implémentation des Variantes de Stratégies Quantitatives (Étape 10).

Règles strictes :
- Baseline momentum préservée comme référence immuable.
- Warm-up obligatoire sans substitution arbitraire.
- Signal calculé au Close[t] et exécuté à Open[t+1].
- Poids cibles totalisant rigoureusement 100 % (Cash + Actifs).
"""

from abc import ABC, abstractmethod
from typing import Any

import numpy as np

from app.schemas.portfolio import PortfolioConfig
from app.schemas.strategy_lab import StrategyFamily, StrategyVariantInfo
from app.services.strategy import (
    StrategyCandidate,
    StrategySelectionResult,
    select_portfolio_assets,
)


class BaseStrategyVariant(ABC):
    """Interface de base pour toutes les variantes de stratégie quantitatives."""

    variant_id: str
    family: StrategyFamily
    name: str
    description: str
    warmup_days_required: int
    params: dict[str, Any]

    @abstractmethod
    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        """
        Calcule le dictionnaire des poids cibles {symbol: weight_decimal} à l'indice t (Close[t]).
        La somme des poids (actifs + cash implicite) est <= 1.0.
        """
        pass

    def get_info(self) -> StrategyVariantInfo:
        return StrategyVariantInfo(
            variant_id=self.variant_id,
            family=self.family,
            name=self.name,
            description=self.description,
            warmup_days_required=self.warmup_days_required,
            params=self.params,
        )


class BaselineStrategy(BaseStrategyVariant):
    """
    0. Baseline Momentum (Immuable).
    Appelle directement l'implémentation existante de l'Étape 7 sans modification.
    """

    variant_id = "baseline_momentum"
    family = StrategyFamily.BASELINE
    name = "Baseline Momentum (Référence)"
    description = "Top 5 scoring momentum, anti-corrélation par paires r > 0.7, rééquilibrage 30j, réserve cash 10%."
    warmup_days_required = 30
    params = {
        "rebalance_interval_days": 30,
        "max_positions": 5,
        "min_score": 40.0,
        "cash_reserve_pct": 0.10,
    }

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        res: StrategySelectionResult = select_portfolio_assets(
            candidates=candidates,
            correlation_pairs=None,
            config=config,
        )
        return res.target_weights


class RegimeSMA50CashStrategy(BaseStrategyVariant):
    """
    1. Filtre Régime BTC SMA 50 -> 100% Cash.
    Si BTC < SMA 50 : 100% Cash (0% investi). Sinon allocation normale.
    """

    variant_id = "regime_sma50_100_cash"
    family = StrategyFamily.BTC_REGIME_FILTER
    name = "Régime BTC SMA 50 (100% Cash)"
    description = "Bascule à 100% Cash si BTC clôture sous sa SMA 50 jours. Sinon allocation momentum normale."
    warmup_days_required = 50
    params = {"sma_period": 50, "defensive_fallback": "100_cash"}

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        if len(btc_history_closes) < 50:
            return {}  # Warmup insuffisant

        sma50 = float(np.mean(btc_history_closes[-50:]))
        last_btc_close = btc_history_closes[-1]

        # Régime défensif : 100% Cash
        if last_btc_close < sma50:
            return {}

        # Régime normal : Momentum
        return select_portfolio_assets(
            candidates=candidates, correlation_pairs=None, config=config
        ).target_weights


class RegimeSMA200CashStrategy(BaseStrategyVariant):
    """
    2. Filtre Régime BTC SMA 200 -> 100% Cash.
    Requiert au moins 200 clôtures journalières. Pas de substitution.
    """

    variant_id = "regime_sma200_100_cash"
    family = StrategyFamily.BTC_REGIME_FILTER
    name = "Régime BTC SMA 200 (100% Cash)"
    description = (
        "Bascule à 100% Cash si BTC clôture sous sa SMA 200 jours. Requiert 200 jours de warm-up."
    )
    warmup_days_required = 200
    params = {"sma_period": 200, "defensive_fallback": "100_cash"}

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        if len(btc_history_closes) < 200:
            return {}  # Warmup insuffisant

        sma200 = float(np.mean(btc_history_closes[-200:]))
        last_btc_close = btc_history_closes[-1]

        if last_btc_close < sma200:
            return {}

        return select_portfolio_assets(
            candidates=candidates, correlation_pairs=None, config=config
        ).target_weights


class RegimeSMA50HalfExposureStrategy(BaseStrategyVariant):
    """
    3. Filtre Régime BTC SMA 50 -> Half Exposure.
    Si BTC < SMA 50 : divise chaque poids cible par 2 (exposition max 45%, cash >= 55%).
    """

    variant_id = "regime_sma50_half_exposure"
    family = StrategyFamily.BTC_REGIME_FILTER
    name = "Régime BTC SMA 50 (Exposition Réduite 50%)"
    description = (
        "Divise par deux l'exposition cible si BTC sous SMA 50 (max 45% investi, min 55% cash)."
    )
    warmup_days_required = 50
    params = {"sma_period": 50, "exposure_factor": 0.50}

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        normal_weights = select_portfolio_assets(
            candidates=candidates, correlation_pairs=None, config=config
        ).target_weights

        if len(btc_history_closes) < 50:
            return normal_weights

        sma50 = float(np.mean(btc_history_closes[-50:]))
        last_btc_close = btc_history_closes[-1]

        if last_btc_close < sma50:
            # Division par 2 de chaque poids pour réduire l'exposition à 50% du nominal
            return {sym: round(w * 0.50, 4) for sym, w in normal_weights.items()}

        return normal_weights


class CoreSatellite5040Strategy(BaseStrategyVariant):
    """
    4. Core / Satellite 50% BTC + 40% Satellite + 10% Cash.
    BTC Core fixe conservé en permanence.
    """

    variant_id = "core_sat_50_40_10"
    family = StrategyFamily.CORE_SATELLITE
    name = "Core/Satellite (50% BTC / 40% Altcoins)"
    description = "Allocation fixe 50% Core BTC + 40% Satellites (Top 4 altcoins à 10%) + 10% Cash."
    warmup_days_required = 30
    params = {"core_btc_pct": 0.50, "satellite_pct": 0.40, "cash_pct": 0.10, "max_satellites": 4}

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        target_weights: dict[str, float] = {"BTC/USDT": 0.50}

        # Sélection des 4 meilleurs altcoins hors BTC
        alt_candidates = [
            c for c in candidates if c.symbol != "BTC/USDT" and c.is_eligible and c.score >= 40.0
        ]
        alt_candidates.sort(key=lambda c: c.score, reverse=True)
        top_alts = alt_candidates[:4]

        if top_alts:
            sat_weight_each = round(0.40 / len(top_alts), 4)
            for alt in top_alts:
                target_weights[alt.symbol] = sat_weight_each

        return target_weights


class CoreSatellite7020Strategy(BaseStrategyVariant):
    """
    5. Core / Satellite 70% BTC + 20% Satellite + 10% Cash.
    BTC Core fixe conservé en permanence.
    """

    variant_id = "core_sat_70_20_10"
    family = StrategyFamily.CORE_SATELLITE
    name = "Core/Satellite (70% BTC / 20% Altcoins)"
    description = "Allocation fixe 70% Core BTC + 20% Satellites (Top 2 altcoins à 10%) + 10% Cash."
    warmup_days_required = 30
    params = {"core_btc_pct": 0.70, "satellite_pct": 0.20, "cash_pct": 0.10, "max_satellites": 2}

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        target_weights: dict[str, float] = {"BTC/USDT": 0.70}

        alt_candidates = [
            c for c in candidates if c.symbol != "BTC/USDT" and c.is_eligible and c.score >= 40.0
        ]
        alt_candidates.sort(key=lambda c: c.score, reverse=True)
        top_alts = alt_candidates[:2]

        if top_alts:
            sat_weight_each = round(0.20 / len(top_alts), 4)
            for alt in top_alts:
                target_weights[alt.symbol] = sat_weight_each

        return target_weights


class CoreSatelliteRegimeDefensiveStrategy(BaseStrategyVariant):
    """
    6. Hybride Core / Satellite + Régime Défensif.
    - Régime normal (BTC >= SMA 50) : 60% Core BTC + 30% Satellite + 10% Cash.
    - Régime défensif (BTC < SMA 50) : 60% Core BTC conservé + 40% Cash (satellites coupés).
    Totalise rigoureusement 60% + 40% = 100%.
    """

    variant_id = "core_sat_regime_defensive"
    family = StrategyFamily.CORE_SATELLITE
    name = "Core/Satellite Régime Défensif (60% BTC + Satellites coupés)"
    description = "60% BTC + 30% Altcoins en régime normal. En régime défensif (< SMA 50), 60% BTC conservé et 40% Cash."
    warmup_days_required = 50
    params = {
        "core_btc_pct": 0.60,
        "satellite_pct": 0.30,
        "defensive_cash_pct": 0.40,
        "sma_period": 50,
    }

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        # Poids Core BTC toujours maintenu
        target_weights: dict[str, float] = {"BTC/USDT": 0.60}

        if len(btc_history_closes) < 50:
            return target_weights

        sma50 = float(np.mean(btc_history_closes[-50:]))
        last_btc_close = btc_history_closes[-1]

        # Si régime normal, allocation des satellites (30%)
        if last_btc_close >= sma50:
            alt_candidates = [
                c
                for c in candidates
                if c.symbol != "BTC/USDT" and c.is_eligible and c.score >= 40.0
            ]
            alt_candidates.sort(key=lambda c: c.score, reverse=True)
            top_alts = alt_candidates[:3]
            if top_alts:
                sat_weight_each = round(0.30 / len(top_alts), 4)
                for alt in top_alts:
                    target_weights[alt.symbol] = sat_weight_each

        # En régime défensif : seuls BTC/USDT 60% reste (donc 40% Cash implicite)
        return target_weights


class VolatilityFilterStrategy(BaseStrategyVariant):
    """
    7. Filtre de Volatilité de Marché BTC.
    Si Volatilité 30j BTC > 65% (annualisée) -> réserve de cash portée à 30%, allocations réduites.
    """

    variant_id = "vol_filter_market"
    family = StrategyFamily.VOLATILITY_FILTER
    name = "Filtre Volatilité Macro (> 65% Vol)"
    description = "Augmente le cash à 30% et réduit l'exposition lorsque la volatilité 30j annualisée de BTC dépasse 65%."
    warmup_days_required = 30
    params = {"vol_threshold": 0.65, "defensive_cash_pct": 0.30}

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        if len(btc_history_closes) < 30:
            return select_portfolio_assets(
                candidates=candidates, correlation_pairs=None, config=config
            ).target_weights

        # Calcul de la volatilité 30j annualisée de BTC
        returns = np.diff(btc_history_closes[-30:]) / btc_history_closes[-30:-1]
        vol_ann = float(np.std(returns) * np.sqrt(365))

        if vol_ann > 0.65:
            # Configuration défensive : 30% cash, max 4 positions à 17.5% max
            defensive_cfg = config.model_copy(
                update={"cash_reserve_pct": 0.30, "max_positions": 4, "max_weight_pct": 0.175}
            )
            return select_portfolio_assets(
                candidates=candidates, correlation_pairs=None, config=defensive_cfg
            ).target_weights

        return select_portfolio_assets(
            candidates=candidates, correlation_pairs=None, config=config
        ).target_weights


class LowTurnover60dStrategy(BaseStrategyVariant):
    """
    8. Réduction du Turnover (60j + Bande de Dérive 8%).
    Rééquilibrage espacé à 60 jours et seuil de tolérance de dérive étendu à 8%.
    """

    variant_id = "low_turnover_60d_band8"
    family = StrategyFamily.LOW_TURNOVER
    name = "Réduction Turnover (60j / Bande 8%)"
    description = "Rééquilibrage tous les 60 jours avec bande de dérive tolérée à 8% pour minimiser le cost drag."
    warmup_days_required = 30
    params = {"rebalance_interval_days": 60, "rebalance_drift_pct": 0.08}

    def calculate_target_weights(
        self,
        candidates: list[StrategyCandidate],
        btc_history_closes: list[float],
        config: PortfolioConfig,
        current_date_idx: int,
    ) -> dict[str, float]:
        cfg_60d = config.model_copy(update={"rebalance_drift_pct": 0.08})
        return select_portfolio_assets(
            candidates=candidates, correlation_pairs=None, config=cfg_60d
        ).target_weights


# Registre global immuable des variantes
ALL_STRATEGY_VARIANTS: list[BaseStrategyVariant] = [
    BaselineStrategy(),
    RegimeSMA50CashStrategy(),
    RegimeSMA200CashStrategy(),
    RegimeSMA50HalfExposureStrategy(),
    CoreSatellite5040Strategy(),
    CoreSatellite7020Strategy(),
    CoreSatelliteRegimeDefensiveStrategy(),
    VolatilityFilterStrategy(),
    LowTurnover60dStrategy(),
]

STRATEGY_REGISTRY: dict[str, BaseStrategyVariant] = {v.variant_id: v for v in ALL_STRATEGY_VARIANTS}


def get_strategy_variant(variant_id: str) -> BaseStrategyVariant | None:
    return STRATEGY_REGISTRY.get(variant_id)


def list_strategy_variants() -> list[StrategyVariantInfo]:
    return [v.get_info() for v in ALL_STRATEGY_VARIANTS]
