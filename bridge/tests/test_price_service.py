from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from bridge.application.services import PriceService
from bridge.domain.exceptions import InvalidSymbolError
from bridge.domain.models import PriceSeries, TickerProfile


class StubProvider:
    def __init__(self) -> None:
        self.last_symbol: str | None = None

    def get_daily_prices(self, symbol, start, end):
        self.last_symbol = symbol
        return PriceSeries(symbol, "USD", [])

    def get_profile(self, symbol):
        self.last_symbol = symbol
        return TickerProfile(None, None, None)


def test_normalizes_symbol_to_upper_and_trims():
    provider = StubProvider()
    PriceService(provider).get_daily_prices("  tlv.ro  ", date(2024, 1, 1), date(2024, 1, 2))
    assert provider.last_symbol == "TLV.RO"


def test_blank_symbol_raises():
    with pytest.raises(InvalidSymbolError):
        PriceService(StubProvider()).get_daily_prices("   ", date(2024, 1, 1), date(2024, 1, 2))


def test_start_after_end_raises():
    with pytest.raises(InvalidSymbolError):
        PriceService(StubProvider()).get_daily_prices("AAPL", date(2024, 2, 1), date(2024, 1, 1))
