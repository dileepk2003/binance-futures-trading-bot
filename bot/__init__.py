"""
trading_bot.bot — Binance Futures Testnet order-placement library.
"""
from .client import BinanceClient, BinanceClientError
from .orders import place_order
from .validators import validate_order_params
from .logging_config import setup_logger

__all__ = [
    "BinanceClient",
    "BinanceClientError",
    "place_order",
    "validate_order_params",
    "setup_logger",
]
