from __future__ import annotations

from datetime import date
from decimal import Decimal

import pandas as pd

from bridge.infrastructure.yfinance_provider import YFinanceProvider


class _FastInfo:
    currency = "RON"


class _FakeTicker:
    def __init__(self, frame: pd.DataFrame) -> None:
        self._frame = frame
        self.fast_info = _FastInfo()

    def history(self, **kwargs) -> pd.DataFrame:
        return self._frame


def _frame() -> pd.DataFrame:
    index = pd.to_datetime(["2024-01-03", "2024-01-02"])
    return pd.DataFrame(
        {
            "Open": [10.6, 10.0],
            "High": [11.2, 10.8],
            "Low": [10.4, 9.9],
            "Close": [11.0, 10.5],
            "Volume": [2000, 1000],
        },
        index=index,
    )


def test_maps_history_and_sorts_ascending(monkeypatch):
    import yfinance

    monkeypatch.setattr(yfinance, "Ticker", lambda symbol: _FakeTicker(_frame()))

    series = YFinanceProvider().get_daily_prices("TLV.RO", date(2024, 1, 1), date(2024, 1, 5))

    assert series.currency == "RON"
    assert [bar.date for bar in series.bars] == [date(2024, 1, 2), date(2024, 1, 3)]
    assert series.bars[0].close == Decimal("10.500000")
    assert series.bars[1].volume == 2000


def test_empty_frame_returns_no_bars(monkeypatch):
    import yfinance

    monkeypatch.setattr(yfinance, "Ticker", lambda symbol: _FakeTicker(pd.DataFrame()))

    series = YFinanceProvider().get_daily_prices("X.RO", date(2024, 1, 1), date(2024, 1, 5))
    assert series.bars == []
