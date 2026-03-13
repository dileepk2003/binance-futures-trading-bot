# Binance Futures Testnet — Trading Bot

A Python CLI application for placing **Market**, **Limit**, and **Stop-Limit** orders on the [Binance Futures Testnet](https://testnet.binancefuture.com) (USDT-M). Built with a clean layered architecture, structured logging, and robust error handling.

---

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [Setup](#setup)
- [Configuration](#configuration)
- [Usage](#usage)
- [Sample Output](#sample-output)
- [Logging](#logging)
- [Error Handling](#error-handling)
- [Assumptions](#assumptions)

---

## Features

- Place **Market** and **Limit** orders on both BUY and SELL sides
- Bonus: **Stop-Limit** (`STOP`) and **Stop-Market** (`STOP_MARKET`) order support
- Full **CLI** via `argparse` with descriptive help text
- **Input validation** with clear, actionable error messages
- **Structured logging** — rotating log file (DEBUG) and clean console output (INFO)
- **Layered architecture** — HTTP client, order logic, and CLI are fully separated
- Graceful handling of API errors, network failures, and timeouts

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py           # Package exports
│   ├── client.py             # Binance REST client — auth, HMAC signing, HTTP
│   ├── orders.py             # Order construction, submission, and output formatting
│   ├── validators.py         # Input validation layer
│   └── logging_config.py    # Rotating file + console logging setup
├── logs/
│   └── trading_bot.log       # Created automatically on first run
├── cli.py                    # CLI entry point
├── requirements.txt
└── README.md
```

---

## Setup

**Prerequisites:** Python 3.8 or higher

### 1. Get the code

```bash
git clone <your-repo-url>
cd trading_bot
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate.bat       # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create a Binance Futures Testnet account

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign up or log in
3. Navigate to **API Management** and generate a new key pair
4. Save your **API Key** and **Secret Key**

---

## Configuration

Export your credentials as environment variables:

```bash
export BINANCE_API_KEY="your_api_key"
export BINANCE_API_SECRET="your_api_secret"
```

Or create a `.env` file in the project root:

```
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_api_secret
```

> Credentials can also be passed inline via `--api-key` and `--api-secret` flags (see below), though environment variables are recommended.

---

## Usage

```
python cli.py --symbol SYMBOL --side BUY|SELL --type ORDER_TYPE --quantity QTY [OPTIONS]
```

### Arguments

| Flag | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair, e.g. `BTCUSDT` |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, `STOP`, or `STOP_MARKET` |
| `--quantity` | ✅ | Order size in base asset units |
| `--price` | Conditional | Required for `LIMIT` and `STOP` orders |
| `--stop-price` | Conditional | Required for `STOP` and `STOP_MARKET` orders |
| `--api-key` | Optional | Overrides `BINANCE_API_KEY` env var |
| `--api-secret` | Optional | Overrides `BINANCE_API_SECRET` env var |

---

### Examples

**Market BUY**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

**Market SELL**
```bash
python cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

**Limit BUY**
```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 90000
```

**Limit SELL**
```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.05 --price 3500
```

**Stop-Limit BUY** *(bonus)*
```bash
python cli.py --symbol ETHUSDT --side BUY --type STOP --quantity 0.01 --price 2900 --stop-price 2950
```

**Stop-Market SELL** *(bonus)*
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 80000
```

---

## Sample Output

```
╔══════════════════════════════════════════════════════╗
║     Binance Futures Testnet — Trading Bot  v1.0      ║
╚══════════════════════════════════════════════════════╝

  🔌  Checking connectivity to Binance Futures Testnet …
  ✅  Connected!

=======================================================
  📋  ORDER REQUEST SUMMARY
=======================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Order Type : MARKET
  Quantity   : 0.001
=======================================================

=======================================================
  ✅  ORDER RESPONSE
=======================================================
  Order ID      : 4963482
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 108245.30
=======================================================

  🎉  Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot.log` and rotated at 5 MB (3 backups retained).

| Handler | Level | Destination |
|---|---|---|
| File | `DEBUG` | `logs/trading_bot.log` — full API request/response detail |
| Console | `INFO` | stdout — clean, user-facing messages only |

The `logs/` directory is created automatically if it does not exist. Sample log output covering a Market order, a Limit order, a Stop-Limit order, and validation failure cases is included in `logs/trading_bot.log`.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing `--price` on a LIMIT order | Validation error with clear message, exits with code 1 |
| Zero or negative quantity | Validation error with clear message, exits with code 1 |
| Unsupported symbol format | Validation error with clear message, exits with code 1 |
| Binance API error (e.g. bad symbol) | Logs error code and message, exits with code 1 |
| Network unreachable | Descriptive connection error, exits with code 1 |
| Request timeout | Descriptive timeout error, exits with code 1 |
| Missing API credentials | Lists each missing variable with setup instructions, exits with code 1 |

---

## Assumptions

1. **Testnet only** — `TESTNET_BASE_URL` in `bot/client.py` is set to `https://testnet.binancefuture.com`. To target mainnet, update this constant accordingly.
2. **USDT-M futures** — all orders use the `/fapi/v1/order` endpoint.
3. **Quantity precision** — quantity is submitted exactly as entered. If Binance returns a `LOT_SIZE` filter error, adjust the value to match the symbol's minimum step size.
4. **Time-in-force** — `LIMIT` and `STOP` orders default to `GTC` (Good Till Cancelled).
5. **python-dotenv** — used if installed; if absent, the bot silently falls back to real environment variables with no functionality loss.
