from __future__ import annotations

from functools import lru_cache

from bridge.application.services import PriceService
from bridge.infrastructure.yfinance_provider import YFinanceProvider


@lru_cache(maxsize=1)
def get_price_service() -> PriceService:
    return PriceService(YFinanceProvider())
