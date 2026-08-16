from __future__ import annotations

from datetime import date
from typing import Protocol, runtime_checkable

from bridge.domain.models import PriceSeries, TickerProfile


@runtime_checkable
class PriceProvider(Protocol):
    def get_daily_prices(self, symbol: str, start: date, end: date) -> PriceSeries: ...

    def get_profile(self, symbol: str) -> TickerProfile: ...
