"""
Moteur d'exécution simulée d'ordres pour le Paper Trading.

Règles de calcul :
- Achat : Prix exécuté = P_ref * (1 + slippage_pct), Débit Cash = GrossCost + Fees
- Vente : Prix exécuté = P_ref * (1 - slippage_pct), Crédit Cash = GrossProceeds - Fees
- Slippage en USDT = |P_exec - P_ref| * Quantity
- Non double-comptage du slippage dans les frais.
- Rejet strict si cash insuffisant ou si quantité de vente > quantité détenue.
"""

from dataclasses import dataclass
from typing import Any

from app.models.trade import TradeSide


@dataclass
class SimulatedOrderResult:
    symbol: str
    side: TradeSide
    quantity: float
    price_reference: float
    execution_price: float
    gross_amount_usdt: float
    fees_usdt: float
    slippage_usdt: float
    net_cash_impact_usdt: float
    reason: str
    metadata: dict[str, Any] | None = None


def simulate_buy_order(
    cash_available: float,
    symbol: str,
    target_value_usdt: float,
    price_reference: float,
    slippage_pct: float,
    fee_pct: float,
    reason: str = "buy",
    metadata: dict[str, Any] | None = None,
) -> SimulatedOrderResult:
    """
    Simule un ordre d'achat spot.

    Lève ValueError si les données sont invalides ou si le cash est insuffisant.
    """
    if cash_available <= 0:
        raise ValueError(
            f"Solde cash insuffisant ({cash_available:.2f} USDT) pour acheter {symbol}."
        )

    if price_reference <= 0:
        raise ValueError(f"Prix de référence invalide ({price_reference}) pour {symbol}.")

    if target_value_usdt <= 0:
        raise ValueError("Le montant cible d'achat doit être strictement positif.")

    # Prix d'exécution effectif avec slippage défavorable à l'acheteur
    execution_price = price_reference * (1.0 + slippage_pct)

    # Budget brut maximal finançable compte tenu des frais : Cash / (1 + fee_pct)
    max_affordable_gross = cash_available / (1.0 + fee_pct)
    gross_amount = min(target_value_usdt, max_affordable_gross)

    if gross_amount <= 0:
        raise ValueError("Montant d'achat insuffisant après prise en compte des frais.")

    quantity = gross_amount / execution_price
    fees_usdt = gross_amount * fee_pct
    total_debit = gross_amount + fees_usdt
    slippage_usdt = (execution_price - price_reference) * quantity

    return SimulatedOrderResult(
        symbol=symbol,
        side=TradeSide.BUY,
        quantity=quantity,
        price_reference=price_reference,
        execution_price=execution_price,
        gross_amount_usdt=gross_amount,
        fees_usdt=fees_usdt,
        slippage_usdt=slippage_usdt,
        net_cash_impact_usdt=-total_debit,
        reason=reason,
        metadata=metadata,
    )


def simulate_sell_order(
    current_position_qty: float,
    symbol: str,
    quantity_to_sell: float,
    price_reference: float,
    slippage_pct: float,
    fee_pct: float,
    reason: str = "sell",
    metadata: dict[str, Any] | None = None,
) -> SimulatedOrderResult:
    """
    Simule un ordre de vente spot.

    Lève ValueError si la quantité à vendre dépasse la quantité détenue.
    """
    if current_position_qty <= 0:
        raise ValueError(f"Aucune position active détenue sur {symbol} pour la vente.")

    if quantity_to_sell <= 0:
        raise ValueError("La quantité à vendre doit être strictement positive.")

    # Tolérance infinitésimale d'arrondi flottant (1e-7)
    if quantity_to_sell > current_position_qty * 1.0000001:
        raise ValueError(
            f"Vente excessive refusée : tentative de vente de {quantity_to_sell:.6f} {symbol} "
            f"alors que la position est de {current_position_qty:.6f}."
        )

    # Clamper la quantité au solde de la position
    actual_quantity = min(quantity_to_sell, current_position_qty)

    if price_reference <= 0:
        raise ValueError(f"Prix de référence invalide ({price_reference}) pour {symbol}.")

    # Prix d'exécution effectif avec slippage défavorable au vendeur
    execution_price = price_reference * (1.0 - slippage_pct)
    gross_proceeds = actual_quantity * execution_price
    fees_usdt = gross_proceeds * fee_pct
    net_credit = gross_proceeds - fees_usdt
    slippage_usdt = (price_reference - execution_price) * actual_quantity

    return SimulatedOrderResult(
        symbol=symbol,
        side=TradeSide.SELL,
        quantity=actual_quantity,
        price_reference=price_reference,
        execution_price=execution_price,
        gross_amount_usdt=gross_proceeds,
        fees_usdt=fees_usdt,
        slippage_usdt=slippage_usdt,
        net_cash_impact_usdt=net_credit,
        reason=reason,
        metadata=metadata,
    )
