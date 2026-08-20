"""
Tests unitaires pour les Schémas et Contraintes de Sécurité du Mode Observation (Étape 9).
"""

import pytest
from pydantic import ValidationError

from app.schemas.observation import (
    ObservationAction,
    ObservationDecision,
    ObservationSignal,
    ObservationStatusResponse,
)


def test_observation_action_enum():
    assert ObservationAction.BUY_SIGNAL == "BUY_SIGNAL"
    assert ObservationAction.SELL_SIGNAL == "SELL_SIGNAL"
    assert ObservationAction.STOP_LOSS_WARNING == "STOP_LOSS_WARNING"
    assert ObservationAction.HOLD == "HOLD"
    assert ObservationAction.DATA_UNAVAILABLE == "DATA_UNAVAILABLE"


def test_observation_signal_valid():
    sig = ObservationSignal(
        symbol="BTC/USDT",
        last_price=65000.0,
        timestamp_utc="2026-08-20T12:00:00Z",
        score=82.5,
        score_confidence="high",
        warning_message=None,
        return_7d=0.05,
        return_30d=0.15,
        volatility=0.40,
        max_drawdown=0.12,
        sharpe=1.45,
        sortino=2.10,
        btc_correlation=1.0,
        data_quality=1.0,
        candles_used=180,
    )
    assert sig.symbol == "BTC/USDT"
    assert sig.last_price == 65000.0
    assert sig.score == 82.5


def test_observation_signal_negative_price_rejected():
    with pytest.raises(ValidationError):
        ObservationSignal(
            symbol="BTC/USDT",
            last_price=-10.0,  # Doit être >= 0
            timestamp_utc="2026-08-20T12:00:00Z",
            score=50.0,
            score_confidence="medium",
        )


def test_observation_signal_score_out_of_bounds_rejected():
    with pytest.raises(ValidationError):
        ObservationSignal(
            symbol="BTC/USDT",
            last_price=65000.0,
            timestamp_utc="2026-08-20T12:00:00Z",
            score=105.0,  # Doit être <= 100
            score_confidence="medium",
        )


def test_observation_decision_valid():
    dec = ObservationDecision(
        symbol="ETH/USDT",
        action=ObservationAction.BUY_SIGNAL,
        current_weight_pct=0.0,
        target_weight_pct=20.0,
        drift_pct=20.0,
        estimated_trade_amount_usdt=2000.0,
        estimated_fees_usdt=12.0,
        estimated_slippage_usdt=4.0,
        reason="Score élevé (78.0) et sous-pondéré",
        confidence="high",
        generated_at_utc="2026-08-20T12:00:00Z",
        no_execution=True,
    )
    assert dec.no_execution is True
    assert dec.action == ObservationAction.BUY_SIGNAL
    assert "non exécuté" in dec.disclaimer


def test_observation_decision_no_execution_must_be_true():
    with pytest.raises(ValidationError):
        ObservationDecision(
            symbol="ETH/USDT",
            action=ObservationAction.BUY_SIGNAL,
            current_weight_pct=0.0,
            target_weight_pct=20.0,
            drift_pct=20.0,
            estimated_trade_amount_usdt=2000.0,
            estimated_fees_usdt=12.0,
            estimated_slippage_usdt=4.0,
            reason="Test",
            confidence="high",
            generated_at_utc="2026-08-20T12:00:00Z",
            no_execution=False,  # type: ignore # Rejeté car Literal[True]
        )


def test_observation_decision_weights_out_of_bounds_rejected():
    with pytest.raises(ValidationError):
        ObservationDecision(
            symbol="ETH/USDT",
            action=ObservationAction.BUY_SIGNAL,
            current_weight_pct=150.0,  # Rejeté car > 100
            target_weight_pct=20.0,
            drift_pct=20.0,
            estimated_trade_amount_usdt=2000.0,
            reason="Test",
            confidence="high",
            generated_at_utc="2026-08-20T12:00:00Z",
        )


def test_observation_status_response():
    st = ObservationStatusResponse(
        mode="OBSERVATION_PURE",
        is_refreshing=False,
        cooldown_seconds=15,
        retry_after_seconds=0,
        markets_analyzed_count=20,
    )
    assert st.mode == "OBSERVATION_PURE"
    assert "survivor_only" in st.survivorship_warning
    assert "conseil financier" in st.disclaimer
