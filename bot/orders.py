"""
Order placement logic for Binance Futures Testnet.
Wraps the low-level BinanceClient with order-specific logic and structured logging.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceClient, BinanceClientError
from .logging_config import setup_logger
from .validators import validate_order_params

ORDER_ENDPOINT = "/fapi/v1/order"

logger = setup_logger("trading_bot.orders")


def _fmt(value: Any, default: str = "N/A") -> str:
    """Return a display-friendly string, falling back to default."""
    if value is None or value == "":
        return default
    return str(value)


def _build_order_payload(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
) -> Dict[str, Any]:
    """Construct the raw parameter dict for the Binance order endpoint."""
    payload: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": str(quantity),
    }

    if order_type == "LIMIT":
        payload["price"] = str(price)
        payload["timeInForce"] = "GTC"

    if order_type == "STOP":
        payload["price"] = str(price)       # Limit trigger price
        payload["stopPrice"] = str(stop_price)
        payload["timeInForce"] = "GTC"

    if order_type == "STOP_MARKET":
        payload["stopPrice"] = str(stop_price)

    return payload


def _print_order_summary(params: dict) -> None:
    """Print a formatted order request summary to stdout."""
    print("\n" + "=" * 55)
    print("  📋  ORDER REQUEST SUMMARY")
    print("=" * 55)
    print(f"  Symbol     : {params['symbol']}")
    print(f"  Side       : {params['side']}")
    print(f"  Order Type : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price"):
        print(f"  Price      : {params['price']}")
    if params.get("stop_price"):
        print(f"  Stop Price : {params['stop_price']}")
    print("=" * 55)


def _print_order_response(response: Dict[str, Any]) -> None:
    """Print a formatted order response summary to stdout."""
    print("\n" + "=" * 55)
    print("  ✅  ORDER RESPONSE")
    print("=" * 55)
    print(f"  Order ID      : {_fmt(response.get('orderId'))}")
    print(f"  Client OID    : {_fmt(response.get('clientOrderId'))}")
    print(f"  Symbol        : {_fmt(response.get('symbol'))}")
    print(f"  Side          : {_fmt(response.get('side'))}")
    print(f"  Type          : {_fmt(response.get('type'))}")
    print(f"  Status        : {_fmt(response.get('status'))}")
    print(f"  Orig Qty      : {_fmt(response.get('origQty'))}")
    print(f"  Executed Qty  : {_fmt(response.get('executedQty'))}")
    print(f"  Avg Price     : {_fmt(response.get('avgPrice'))}")
    print(f"  Price         : {_fmt(response.get('price'))}")
    print(f"  Stop Price    : {_fmt(response.get('stopPrice'))}")
    print(f"  Time In Force : {_fmt(response.get('timeInForce'))}")
    print(f"  Created At    : {_fmt(response.get('updateTime'))}")
    print("=" * 55 + "\n")


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> Dict[str, Any]:
    """
    Validate inputs, build the payload, submit the order, and return the response.

    Raises:
        ValueError          – on invalid input parameters
        BinanceClientError  – on API-level errors
        ConnectionError     – on network failures
        TimeoutError        – on request timeouts
    """
    # ── 1. Validate ────────────────────────────────────────────────────────
    logger.info(
        "Validating order: symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )
    validated = validate_order_params(symbol, side, order_type, quantity, price, stop_price)
    _print_order_summary(validated)
    logger.info("Validation passed: %s", validated)

    # ── 2. Build payload ───────────────────────────────────────────────────
    payload = _build_order_payload(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated.get("price"),
        stop_price=validated.get("stop_price"),
    )
    logger.debug("Order payload: %s", json.dumps(payload))

    # ── 3. Submit ──────────────────────────────────────────────────────────
    logger.info("Submitting order to Binance Futures Testnet …")
    try:
        response = client.post(ORDER_ENDPOINT, params=payload)
    except BinanceClientError as exc:
        logger.error("API error placing order: %s", exc)
        print(f"\n  ❌  ORDER FAILED — Binance API Error {exc.code}: {exc.message}\n")
        raise
    except (ConnectionError, TimeoutError) as exc:
        logger.error("Network/timeout error placing order: %s", exc)
        print(f"\n  ❌  ORDER FAILED — {exc}\n")
        raise

    # ── 4. Log & display ───────────────────────────────────────────────────
    logger.info("Order placed successfully. Response: %s", json.dumps(response))
    _print_order_response(response)
    print("  🎉  Order placed successfully!\n")

    return response
