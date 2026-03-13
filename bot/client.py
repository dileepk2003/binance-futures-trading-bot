"""
Binance Futures Testnet REST client.
Handles authentication (HMAC-SHA256), request signing, and HTTP execution.
All raw API interactions live here — order logic stays in orders.py.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger

TESTNET_BASE_URL = "https://testnet.binancefuture.com"

logger = setup_logger("trading_bot.client")


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")


class BinanceClient:
    """
    Lightweight wrapper around the Binance Futures Testnet REST API.

    Usage:
        client = BinanceClient(api_key="...", api_secret="...")
        response = client.post("/fapi/v1/order", params={...})
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 10,
    ):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (base_url=%s)", self.base_url)

    # ── Private helpers ────────────────────────────────────────────────────

    def _timestamp(self) -> int:
        """Return current UTC time in milliseconds."""
        return int(time.time() * 1000)

    def _sign(self, query_string: str) -> str:
        """HMAC-SHA256 sign a query string with the API secret."""
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _build_signed_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append timestamp and signature to a params dict (returns a new dict)."""
        params = {k: v for k, v in params.items() if v is not None}
        params["timestamp"] = self._timestamp()
        query_string = urlencode(params)
        params["signature"] = self._sign(query_string)
        return params

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """Parse the HTTP response and raise BinanceClientError on API errors."""
        logger.debug(
            "HTTP %s %s → status=%d body=%s",
            response.request.method,
            response.request.url,
            response.status_code,
            response.text[:500],
        )
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceClientError(code=data["code"], message=data.get("msg", "Unknown error"))

        response.raise_for_status()
        return data

    # ── Public API methods ─────────────────────────────────────────────────

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, signed: bool = True) -> Dict[str, Any]:
        """Execute a signed GET request."""
        params = params or {}
        if signed:
            params = self._build_signed_params(params)
        url = f"{self.base_url}{endpoint}"
        logger.debug("GET %s params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            response = self._session.get(url, params=params, timeout=self.timeout)
            return self._handle_response(response)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error on GET %s: %s", endpoint, exc)
            raise ConnectionError(f"Unable to reach Binance API: {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Timeout on GET %s after %ds", endpoint, self.timeout)
            raise TimeoutError(f"Request to {endpoint} timed out after {self.timeout}s.")

    def post(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute a signed POST request."""
        params = params or {}
        params = self._build_signed_params(params)
        url = f"{self.base_url}{endpoint}"
        logger.debug("POST %s params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            response = self._session.post(url, data=params, timeout=self.timeout)
            return self._handle_response(response)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error on POST %s: %s", endpoint, exc)
            raise ConnectionError(f"Unable to reach Binance API: {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Timeout on POST %s after %ds", endpoint, self.timeout)
            raise TimeoutError(f"Request to {endpoint} timed out after {self.timeout}s.")

    def ping(self) -> bool:
        """Verify connectivity to the Binance Futures Testnet."""
        try:
            self._session.get(f"{self.base_url}/fapi/v1/ping", timeout=self.timeout).raise_for_status()
            logger.debug("Ping successful")
            return True
        except Exception as exc:
            logger.warning("Ping failed: %s", exc)
            return False
