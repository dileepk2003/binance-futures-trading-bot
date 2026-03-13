"""
Input validation for order parameters.
All validation errors raise ValueError with a descriptive message.
"""

from __future__ import annotations
from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP"}


def validate_symbol(symbol: str) -> str:
    """Ensure the symbol is a non-empty uppercase alphanumeric string."""
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    if not symbol.isalnum():
        raise ValueError(f"Invalid symbol '{symbol}'. Use alphanumeric characters only (e.g. BTCUSDT).")
    return symbol


def validate_side(side: str) -> str:
    """Ensure side is BUY or SELL."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}.")
    return side


def validate_order_type(order_type: str) -> str:
    """Ensure order type is one of the supported types."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> Decimal:
    """Ensure quantity is a positive number."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0. Got: {qty}.")
    return qty


def validate_price(price: Optional[str | float]) -> Optional[Decimal]:
    """Ensure price is a positive number if provided."""
    if price is None:
        return None
    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Invalid price '{price}'. Must be a positive number.")
    if p <= 0:
        raise ValueError(f"Price must be greater than 0. Got: {p}.")
    return p


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> dict:
    """
    Validate all order parameters together and return a clean dict.
    Raises ValueError on the first validation failure encountered.
    """
    validated = {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": None,
        "stop_price": None,
    }

    ot = validated["order_type"]

    # LIMIT orders require a limit price
    if ot == "LIMIT":
        if price is None:
            raise ValueError("A 'price' is required for LIMIT orders.")
        validated["price"] = validate_price(price)

    # STOP orders require a stop_price (and optionally a limit price)
    if ot == "STOP":
        if stop_price is None:
            raise ValueError("A 'stop_price' is required for STOP (Stop-Limit) orders.")
        validated["stop_price"] = validate_price(stop_price)
        if price is None:
            raise ValueError("A 'price' (limit price) is required for STOP (Stop-Limit) orders.")
        validated["price"] = validate_price(price)

    # STOP_MARKET only needs a stop_price
    if ot == "STOP_MARKET":
        if stop_price is None:
            raise ValueError("A 'stop_price' is required for STOP_MARKET orders.")
        validated["stop_price"] = validate_price(stop_price)

    return validated
