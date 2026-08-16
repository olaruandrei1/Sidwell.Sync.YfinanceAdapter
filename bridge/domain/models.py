from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class PriceBar:
    date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


@dataclass(frozen=True, slots=True)
class PriceSeries:
    symbol: str
    currency: str | None
    bars: list[PriceBar]


@dataclass(frozen=True, slots=True)
class TickerProfile:
    name: str | None
    currency: str | None
    exchange: str | None
