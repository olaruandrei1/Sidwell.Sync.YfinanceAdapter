from __future__ import annotations

from datetime import date

from bridge.application.ports import PriceProvider
from bridge.domain.exceptions import InvalidSymbolError
from bridge.domain.models import PriceSeries, TickerProfile


class PriceService:
    def __init__(self, provider: PriceProvider) -> None:
        self._provider = provider

    def get_daily_prices(self, symbol: str, start: date, end: date) -> PriceSeries:
        normalized = self._normalize_symbol(symbol)
        if start > end:
            raise InvalidSymbolError("start date must not be after end date")
        return self._provider.get_daily_prices(normalized, start, end)

    def get_profile(self, symbol: str) -> TickerProfile:
        return self._provider.get_profile(self._normalize_symbol(symbol))

    @staticmethod
    def _normalize_symbol(symbol: str) -> str:
        cleaned = (symbol or "").strip().upper()
        if not cleaned:
            raise InvalidSymbolError("symbol is required")
        return cleaned
