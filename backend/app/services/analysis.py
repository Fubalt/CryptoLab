"""
Module d'analyse quantitative et calcul des métriques financières.

Règles de conformité :
- Données clôturées uniquement (aucune bougie en cours).
- Zéro information future (pas de look-ahead bias).
- Robustesse mathématique : protection contre les divisions par zéro,
  les listes vides, la volatilité nulle et les données insuffisantes.
- Aucune utilisation d'IA / LLM — formules mathématiques pures et déterministes.
"""

from dataclasses import dataclass

import numpy as np

from app.services.exchange.adapter import OHLCVRow


@dataclass
class AssetAnalysisResult:
    """Résultat complet de l'analyse quantitative d'un actif."""

    symbol: str
    exchange_id: str

    # Rendements simples
    return_7d: float | None
    return_30d: float | None
    return_90d: float | None
    return_180d: float | None

    # Risque & Volatilité
    volatility_30d: float | None  # Annualisée
    max_drawdown: float | None  # Valeur positive (ex: 0.25 = 25%)
    sharpe_30d: float | None  # Annualisé (Rf = 0%)
    sortino_30d: float | None  # Annualisé (Rf = 0%)

    # Volume & Liquidité
    avg_volume_usdt: float | None
    volume_trend: float | None
    slippage_est: float | None

    # Corrélation
    btc_correlation: float | None

    # Qualité des données & Confiance
    data_quality: float  # 0.0 à 1.0
    data_completeness_pct: float  # 0.0 à 100.0
    total_candles: int
    score_confidence: str  # "low", "medium", "high"
    warning_message: str | None

    # Éligibilité
    is_eligible: bool
    exclusion_reason: str | None


# ─── Fonctions de calcul individuelles ─────────────────────────


def calculate_simple_return(closes: list[float], period: int) -> float | None:
    """
    Calcule le rendement simple sur une période donnée (ex: 7, 30, 90, 180 jours).
    R_k = (P_t - P_{t-k}) / P_{t-k}
    """
    if len(closes) < period + 1:
        return None
    p_start = closes[-period - 1]
    p_end = closes[-1]
    if p_start <= 0:
        return None
    return float((p_end - p_start) / p_start)


def calculate_daily_returns(closes: list[float]) -> np.ndarray:
    """Calcule la série des rendements journaliers simples r_t = (P_t - P_{t-1}) / P_{t-1}."""
    arr = np.array(closes, dtype=np.float64)
    if len(arr) < 2:
        return np.array([], dtype=np.float64)
    # Éviter les divisions par zéro
    prev = arr[:-1]
    valid_mask = prev > 0
    returns = np.zeros(len(arr) - 1, dtype=np.float64)
    returns[valid_mask] = (arr[1:][valid_mask] - prev[valid_mask]) / prev[valid_mask]
    return returns


def calculate_volatility(daily_returns: np.ndarray, annualized: bool = True) -> float | None:
    """
    Calcule la volatilité (écart-type d'échantillon des rendements journaliers).
    Annualisation avec racine(365) pour le marché crypto continu.
    """
    if len(daily_returns) < 2:
        return None
    std = float(np.std(daily_returns, ddof=1))
    if annualized:
        return float(std * np.sqrt(365))
    return std


def calculate_max_drawdown(closes: list[float]) -> float | None:
    """
    Calcule le Maximum Drawdown (MDD) sur la série des prix de clôture.
    MDD = max( (Peak - P_t) / Peak )
    Retourne une valeur positive entre 0.0 et 1.0 (ex: 0.25 pour 25% de perte).
    """
    if len(closes) < 2:
        return None
    arr = np.array(closes, dtype=np.float64)
    # Peak cumulé
    running_max = np.maximum.accumulate(arr)
    # Protection contre les zéros
    valid = running_max > 0
    drawdowns = np.zeros_like(arr)
    drawdowns[valid] = (running_max[valid] - arr[valid]) / running_max[valid]
    mdd = float(np.max(drawdowns))
    return max(0.0, min(1.0, mdd))


def calculate_sharpe_ratio(
    daily_returns: np.ndarray,
    risk_free_rate_annual: float = 0.0,
) -> float | None:
    """
    Calcule le Ratio de Sharpe annualisé.
    Sharpe = ((mean_return - rf_daily) / std_daily) * sqrt(365)
    Protection absolue contre division par zéro.
    """
    if len(daily_returns) < 2:
        return None
    rf_daily = risk_free_rate_annual / 365.0
    excess_returns = daily_returns - rf_daily
    mean_excess = float(np.mean(excess_returns))
    std = float(np.std(daily_returns, ddof=1))

    if std < 1e-8 or np.isnan(std):
        return 0.0
    return float((mean_excess / std) * np.sqrt(365))


def calculate_sortino_ratio(
    daily_returns: np.ndarray,
    risk_free_rate_annual: float = 0.0,
) -> float | None:
    """
    Calcule le Ratio de Sortino annualisé.
    Sortino = ((mean_return - rf_daily) / downside_std) * sqrt(365)
    où downside_std = sqrt( mean( min(0, r - rf)^2 ) )
    """
    if len(daily_returns) < 2:
        return None
    rf_daily = risk_free_rate_annual / 365.0
    excess_returns = daily_returns - rf_daily
    mean_excess = float(np.mean(excess_returns))

    downside_diff = np.minimum(0.0, excess_returns)
    downside_var = float(np.mean(downside_diff**2))
    downside_std = float(np.sqrt(downside_var))

    if downside_std < 1e-8 or np.isnan(downside_std):
        # Si aucun rendement négatif, Sortino élevé borné à 10.0 si rendement positif, sinon 0.0
        return 10.0 if mean_excess > 0 else 0.0

    return float((mean_excess / downside_std) * np.sqrt(365))


def calculate_btc_correlation(
    asset_returns: np.ndarray,
    btc_returns: np.ndarray,
    is_btc: bool = False,
) -> float | None:
    """
    Calcule le coefficient de corrélation de Pearson avec le Bitcoin.
    Si l'actif est le Bitcoin lui-même, retourne 1.0.
    """
    if is_btc:
        return 1.0
    n = min(len(asset_returns), len(btc_returns))
    if n < 5:
        return None
    r_a = asset_returns[-n:]
    r_b = btc_returns[-n:]

    std_a = np.std(r_a, ddof=1)
    std_b = np.std(r_b, ddof=1)

    if std_a < 1e-8 or std_b < 1e-8 or np.isnan(std_a) or np.isnan(std_b):
        return 0.0

    corr_matrix = np.corrcoef(r_a, r_b)
    corr = float(corr_matrix[0, 1])
    if np.isnan(corr):
        return 0.0
    return max(-1.0, min(1.0, corr))


def calculate_data_quality_score(
    ohlcv_rows: list[OHLCVRow], target_days: int = 30
) -> tuple[float, float]:
    """
    Évalue la qualité et la complétude des données OHLCV.
    Retourne (score_qualite_0_1, completude_pct_0_100).
    """
    if not ohlcv_rows:
        return 0.0, 0.0

    total = len(ohlcv_rows)
    completeness = min(100.0, (total / target_days) * 100.0)

    # 1. Vérification de la cohérence de chaque bougie
    valid_count = 0
    for row in ohlcv_rows:
        if len(row) >= 6:
            ts, o, h, low, c, v = row[:6]
            if ts > 0 and o > 0 and h > 0 and low > 0 and c > 0 and v >= 0:
                if h >= max(o, c) and low <= min(o, c):
                    valid_count += 1
    coherence_score = valid_count / total if total > 0 else 0.0

    # 2. Vérification des gaps de temps (intervalle journalier régulier ~86400s)
    timestamps = [r[0] for r in ohlcv_rows]
    gap_score = 1.0
    if len(timestamps) > 1:
        diffs = np.diff(timestamps) / (1000 * 86400)  # en jours
        # Tolérance de 0.9 à 1.1 jour
        normal_gaps = np.sum((diffs >= 0.9) & (diffs <= 1.5))
        gap_score = float(normal_gaps / len(diffs))

    # 3. Facteur de longueur disponible
    length_factor = min(1.0, total / target_days)

    # Score composite pondéré
    composite = 0.4 * length_factor + 0.3 * coherence_score + 0.3 * gap_score
    return round(float(composite), 4), round(float(completeness), 2)


def estimate_slippage(avg_volume_usdt: float | None) -> float:
    """
    Estimation déterministe et réaliste du slippage moyen basé sur la liquidité quotidienne.
    """
    if avg_volume_usdt is None or avg_volume_usdt <= 0:
        return 0.0050  # 0.50% par défaut si pas de volume connu
    if avg_volume_usdt >= 10_000_000:
        return 0.0005  # 0.05% pour les paires très liquides (> 10M USDT/j)
    if avg_volume_usdt >= 1_000_000:
        return 0.0010  # 0.10% pour les paires liquides (1M - 10M USDT/j)
    if avg_volume_usdt >= 100_000:
        return 0.0025  # 0.25% pour les liquidités moyennes (100k - 1M USDT/j)
    return 0.0050  # 0.50% pour les faibles liquidités (< 100k USDT/j)


def compute_score_confidence(total_candles: int, data_quality: float) -> tuple[str, str | None]:
    """
    Calcule le niveau de confiance du score et les avertissements associés.

    Règles :
    - 'low'    : si historique < 30 jours ou data_quality < 0.80
    - 'medium' : si historique >= 30 jours et data_quality >= 0.80 mais historique < 180 jours (ou data_quality < 0.95)
    - 'high'   : si historique >= 180 jours et data_quality >= 0.95
    """
    warnings: list[str] = []

    if total_candles < 30:
        warnings.append(f"Historique court ({total_candles}j < 30j)")
    elif total_candles < 180:
        warnings.append(f"Historique partiel ({total_candles}j < 180j)")

    if data_quality < 0.80:
        warnings.append(f"Qualité des données dégradée ({data_quality:.2f} < 0.80)")
    elif data_quality < 0.95:
        warnings.append(f"Qualité des données moyenne ({data_quality:.2f})")

    if total_candles < 30 or data_quality < 0.80:
        confidence = "low"
    elif total_candles >= 180 and data_quality >= 0.95:
        confidence = "high"
    else:
        confidence = "medium"

    warning_msg = " | ".join(warnings) if warnings else None
    return confidence, warning_msg


# ─── Moteur d'analyse complet ──────────────────────────────────


def analyze_asset(
    symbol: str,
    exchange_id: str,
    ohlcv_rows: list[OHLCVRow],
    btc_ohlcv_rows: list[OHLCVRow] | None = None,
    min_required_days: int = 7,
) -> AssetAnalysisResult:
    """
    Exécute l'analyse quantitative complète pour un actif à partir de ses bougies OHLCV.
    """
    is_btc = "BTC" in symbol.upper()

    # 1. Validation minimale de l'historique
    if not ohlcv_rows or len(ohlcv_rows) < min_required_days:
        quality, completeness = calculate_data_quality_score(ohlcv_rows)
        confidence, warning_msg = compute_score_confidence(
            len(ohlcv_rows) if ohlcv_rows else 0, quality
        )
        return AssetAnalysisResult(
            symbol=symbol,
            exchange_id=exchange_id,
            return_7d=None,
            return_30d=None,
            return_90d=None,
            return_180d=None,
            volatility_30d=None,
            max_drawdown=None,
            sharpe_30d=None,
            sortino_30d=None,
            avg_volume_usdt=None,
            volume_trend=None,
            slippage_est=0.0050,
            btc_correlation=None,
            data_quality=quality,
            data_completeness_pct=completeness,
            total_candles=len(ohlcv_rows) if ohlcv_rows else 0,
            score_confidence=confidence,
            warning_message=warning_msg,
            is_eligible=False,
            exclusion_reason=f"Historique insuffisant ({len(ohlcv_rows) if ohlcv_rows else 0} bougies, minimum: {min_required_days})",
        )

    # 2. Séries de prix et de volume
    closes = [float(r[4]) for r in ohlcv_rows]
    volumes_usdt = [float(r[4]) * float(r[5]) for r in ohlcv_rows]
    daily_returns = calculate_daily_returns(closes)

    # 3. Rendements sur différentes périodes
    r_7d = calculate_simple_return(closes, 7)
    r_30d = calculate_simple_return(closes, 30)
    r_90d = calculate_simple_return(closes, 90)
    r_180d = calculate_simple_return(closes, 180)

    # 4. Volatilité & Drawdown
    # Fenêtre de 30 jours pour la volatilité récente
    recent_returns_30 = daily_returns[-30:] if len(daily_returns) >= 30 else daily_returns
    vol_30d = calculate_volatility(recent_returns_30, annualized=True)
    max_dd = calculate_max_drawdown(closes)

    # 5. Ratios de Sharpe & Sortino (sur la fenêtre récente)
    sharpe = calculate_sharpe_ratio(recent_returns_30)
    sortino = calculate_sortino_ratio(recent_returns_30)

    # 6. Volume moyen & Tendance
    avg_vol_30 = (
        float(np.mean(volumes_usdt[-30:]))
        if len(volumes_usdt) >= 30
        else float(np.mean(volumes_usdt))
    )
    avg_vol_7 = (
        float(np.mean(volumes_usdt[-7:]))
        if len(volumes_usdt) >= 7
        else float(np.mean(volumes_usdt))
    )
    vol_trend = float((avg_vol_7 - avg_vol_30) / avg_vol_30) if avg_vol_30 > 0 else 0.0
    slip_est = estimate_slippage(avg_vol_30)

    # 7. Corrélation avec le Bitcoin
    btc_corr: float | None = None
    if is_btc:
        btc_corr = 1.0
    elif btc_ohlcv_rows and len(btc_ohlcv_rows) >= 5:
        btc_closes = [float(r[4]) for r in btc_ohlcv_rows]
        btc_returns = calculate_daily_returns(btc_closes)
        btc_corr = calculate_btc_correlation(daily_returns, btc_returns, is_btc=False)

    # 8. Qualité des données & Confiance
    data_qual, data_comp = calculate_data_quality_score(ohlcv_rows)
    confidence, warning_msg = compute_score_confidence(len(ohlcv_rows), data_qual)

    # 9. Statut d'éligibilité
    is_eligible = len(closes) >= 7 and data_qual >= 0.5
    exclusion_reason = None
    if not is_eligible:
        if len(closes) < 7:
            exclusion_reason = "Moins de 7 jours de données clôturées"
        elif data_qual < 0.5:
            exclusion_reason = f"Qualité des données trop faible ({data_qual:.2f} < 0.50)"

    return AssetAnalysisResult(
        symbol=symbol,
        exchange_id=exchange_id,
        return_7d=r_7d,
        return_30d=r_30d,
        return_90d=r_90d,
        return_180d=r_180d,
        volatility_30d=vol_30d,
        max_drawdown=max_dd,
        sharpe_30d=sharpe,
        sortino_30d=sortino,
        avg_volume_usdt=avg_vol_30,
        volume_trend=vol_trend,
        slippage_est=slip_est,
        btc_correlation=btc_corr,
        data_quality=data_qual,
        data_completeness_pct=data_comp,
        total_candles=len(ohlcv_rows),
        score_confidence=confidence,
        warning_message=warning_msg,
        is_eligible=is_eligible,
        exclusion_reason=exclusion_reason,
    )
