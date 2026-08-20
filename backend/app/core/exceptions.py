"""
Exceptions personnalisées pour CryptoLab.
"""

from fastapi import HTTPException, status


class CryptoLabError(Exception):
    """Exception de base pour CryptoLab."""

    pass


# ─── Données de marché ──────────────────────────────────────


class ExchangeError(CryptoLabError):
    """Erreur lors de la communication avec l'exchange."""

    pass


class ExchangeRateLimitError(ExchangeError):
    """Rate limit atteint sur l'exchange."""

    pass


class ExchangeUnavailableError(ExchangeError):
    """Exchange temporairement indisponible."""

    pass


class InsufficientDataError(CryptoLabError):
    """Données insuffisantes pour l'analyse (historique trop court, trop de gaps)."""

    pass


class InvalidOHLCVError(CryptoLabError):
    """Données OHLCV invalides ou incohérentes."""

    pass


# ─── Analyse ────────────────────────────────────────────────


class AnalysisError(CryptoLabError):
    """Erreur lors du calcul des métriques."""

    pass


# ─── Portefeuille ────────────────────────────────────────────


class PortfolioError(CryptoLabError):
    """Erreur liée au portefeuille fictif."""

    pass


class InsufficientCashError(PortfolioError):
    """Liquidités fictives insuffisantes pour l'ordre simulé."""

    pass


class PositionLimitError(PortfolioError):
    """Nombre maximum de positions atteint."""

    pass


class AllocationLimitError(PortfolioError):
    """Limite d'allocation par actif dépassée."""

    pass


# ─── Tâches asynchrones ─────────────────────────────────────


class TaskAlreadyRunningError(CryptoLabError):
    """Une tâche d'analyse est déjà en cours."""

    pass


class TaskNotFoundError(CryptoLabError):
    """Tâche introuvable."""

    pass


# ─── Backtest ───────────────────────────────────────────────


class BacktestError(CryptoLabError):
    """Erreur lors du backtest."""

    pass


class LookAheadBiasError(BacktestError):
    """Tentative d'utilisation de données futures dans le backtest."""

    pass


# ─── Handlers FastAPI ────────────────────────────────────────


def exchange_error_to_http(error: ExchangeError) -> HTTPException:
    """Convertit une ExchangeError en HTTPException FastAPI."""
    if isinstance(error, ExchangeRateLimitError):
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit de l'exchange atteint. Réessayez dans quelques secondes.",
        )
    if isinstance(error, ExchangeUnavailableError):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="L'exchange est temporairement indisponible.",
        )
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Erreur de communication avec l'exchange : {error}",
    )
