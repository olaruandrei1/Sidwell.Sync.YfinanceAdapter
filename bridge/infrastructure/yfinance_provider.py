from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from bridge.domain.exceptions import UpstreamError
from bridge.domain.models import PriceBar, PriceSeries, TickerProfile

_PRICE_PRECISION = Decimal("0.000001")


class YFinanceProvider:
    def get_daily_prices(self, symbol: str, start: date, end: date) -> PriceSeries:
        import yfinance as yf

        try:
            ticker = yf.Ticker(symbol)
            frame = ticker.history(
                start=start,
                end=end + timedelta(days=1),
                interval="1d",
                auto_adjust=False,
                raise_errors=False,
            )
        except Exception as exc:
            raise UpstreamError(f"yfinance history failed for {symbol}: {exc}") from exc

        currency = self._currency(ticker)
        if frame is None or frame.empty:
            return PriceSeries(symbol=symbol, currency=currency, bars=[])

        bars = [bar for index, row in frame.iterrows() if (bar := self._to_bar(index, row)) is not None]
        bars.sort(key=lambda item: item.date)
        return PriceSeries(symbol=symbol, currency=currency, bars=bars)

    def get_profile(self, symbol: str) -> TickerProfile:
        import yfinance as yf

        try:
            info = yf.Ticker(symbol).get_info()
        except Exception as exc:
            raise UpstreamError(f"yfinance profile failed for {symbol}: {exc}") from exc

        return TickerProfile(
            name=info.get("longName") or info.get("shortName"),
            currency=info.get("currency"),
            exchange=info.get("fullExchangeName") or info.get("exchange"),
        )

    @staticmethod
    def _currency(ticker: Any) -> str | None:
        try:
            return getattr(ticker.fast_info, "currency", None)
        except Exception:
            return None

    @staticmethod
    def _to_bar(index: Any, row: Any) -> PriceBar | None:
        try:
            return PriceBar(
                date=index.date(),
                open=_to_decimal(row["Open"]),
                high=_to_decimal(row["High"]),
                low=_to_decimal(row["Low"]),
                close=_to_decimal(row["Close"]),
                volume=int(row["Volume"]),
            )
        except (KeyError, ValueError, TypeError, InvalidOperation):
            return None


def _to_decimal(value: Any) -> Decimal:
    return Decimal(str(value)).quantize(_PRICE_PRECISION)
