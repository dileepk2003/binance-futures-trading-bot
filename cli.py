#!/usr/bin/env python3
"""
cli.py — Command-line interface for the Binance Futures Testnet trading bot.

Usage examples:
    python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 80000
    python cli.py --symbol ETHUSDT --side BUY  --type STOP   --quantity 0.01  --price 2900 --stop-price 2950
    python cli.py --symbol ETHUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 2800

Environment variables (or .env file):
    BINANCE_API_KEY    — your Binance Futures Testnet API key
    BINANCE_API_SECRET — your Binance Futures Testnet API secret
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap

# Load .env file if python-dotenv is available (graceful fallback)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logger
from bot.orders import place_order

logger = setup_logger("trading_bot.cli")


# ── Banner ─────────────────────────────────────────────────────────────────

BANNER = r"""
╔══════════════════════════════════════════════════════╗
║     Binance Futures Testnet — Trading Bot  v1.0      ║
╚══════════════════════════════════════════════════════╝
"""


# ── Argument parser ────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=textwrap.dedent(
            """\
            Place orders on Binance Futures Testnet (USDT-M).

            Supported order types:
              MARKET      — executes immediately at current market price
              LIMIT       — rests on the book at a specified price  (requires --price)
              STOP        — Stop-Limit order                        (requires --price AND --stop-price)
              STOP_MARKET — Stop-Market order                       (requires --stop-price)
            """
        ),
        epilog=textwrap.dedent(
            """\
            Examples:
              python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
              python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 80000
              python cli.py --symbol ETHUSDT --side BUY  --type STOP   --quantity 0.01 --price 2900 --stop-price 2950
            """
        ),
    )

    # ── Core order arguments ──────────────────────────────────────────────
    order_group = parser.add_argument_group("Order parameters")
    order_group.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    order_group.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        metavar="SIDE",
        help="Order side: BUY or SELL",
    )
    order_group.add_argument(
        "--type", "-t",
        required=True,
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP", "STOP_MARKET"],
        metavar="ORDER_TYPE",
        help="Order type: MARKET | LIMIT | STOP | STOP_MARKET",
    )
    order_group.add_argument(
        "--quantity", "-q",
        required=True,
        metavar="QTY",
        help="Order quantity (base asset units, e.g. 0.001 for BTC)",
    )
    order_group.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT and STOP orders)",
    )
    order_group.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP and STOP_MARKET orders)",
    )

    # ── Auth overrides (env vars preferred) ──────────────────────────────
    auth_group = parser.add_argument_group("Authentication (optional — prefer env vars)")
    auth_group.add_argument(
        "--api-key",
        default=None,
        metavar="KEY",
        help="Binance API key (overrides BINANCE_API_KEY env var)",
    )
    auth_group.add_argument(
        "--api-secret",
        default=None,
        metavar="SECRET",
        help="Binance API secret (overrides BINANCE_API_SECRET env var)",
    )

    return parser


# ── Credential resolution ──────────────────────────────────────────────────

def resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """
    Resolve API credentials from CLI flags first, then environment variables.
    Exits with a clear message if neither source provides credentials.
    """
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "").strip()

    missing = []
    if not api_key:
        missing.append("BINANCE_API_KEY")
    if not api_secret:
        missing.append("BINANCE_API_SECRET")

    if missing:
        print("\n  ❌  Missing API credentials:")
        for var in missing:
            print(f"        • {var}")
        print(
            "\n  Set them as environment variables or pass --api-key / --api-secret.\n"
            "  Example:\n"
            "    export BINANCE_API_KEY=your_key\n"
            "    export BINANCE_API_SECRET=your_secret\n"
        )
        sys.exit(1)

    return api_key, api_secret


# ── Main ───────────────────────────────────────────────────────────────────

def main() -> None:
    print(BANNER)

    parser = build_parser()
    args = parser.parse_args()

    logger.info(
        "CLI invoked: symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        args.symbol, args.side, args.order_type, args.quantity, args.price, args.stop_price,
    )

    # ── Resolve credentials ────────────────────────────────────────────────
    api_key, api_secret = resolve_credentials(args)

    # ── Build client ───────────────────────────────────────────────────────
    client = BinanceClient(api_key=api_key, api_secret=api_secret)

    # Connectivity check
    print("  🔌  Checking connectivity to Binance Futures Testnet …")
    if not client.ping():
        print("  ⚠️   Could not reach the testnet — check your internet connection.\n")
        logger.warning("Ping to testnet failed; proceeding anyway.")
    else:
        print("  ✅  Connected!\n")

    # ── Place order ────────────────────────────────────────────────────────
    try:
        place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n  ❌  Validation Error: {exc}\n")
        sys.exit(1)
    except BinanceClientError:
        sys.exit(1)  # Already printed inside place_order
    except (ConnectionError, TimeoutError):
        sys.exit(1)  # Already printed inside place_order
    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        print(f"\n  ❌  Unexpected error: {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
