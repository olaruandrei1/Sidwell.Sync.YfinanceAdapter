from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from bridge.api import views
from bridge.application.services import PriceService
from bridge.domain.models import PriceBar, PriceSeries, TickerProfile


class _StubProvider:
    def get_daily_prices(self, symbol, start, end):
        return PriceSeries(
            symbol,
            "RON",
            [PriceBar(date(2024, 1, 2), Decimal("10.5"), Decimal("11"), Decimal("9.9"), Decimal("10.8"), 1000)],
        )

    def get_profile(self, symbol):
        return TickerProfile("Banca Transilvania", "RON", "BVB")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(views, "get_price_service", lambda: PriceService(_StubProvider()))
    return APIClient()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_prices_returns_normalized_series(client):
    response = client.get("/api/v1/prices", {"symbol": "tlv.ro", "start": "2024-01-01", "end": "2024-01-05"})
    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "TLV.RO"
    assert body["currency"] == "RON"
    assert body["bars"][0]["close"] == "10.800000"
    assert body["bars"][0]["volume"] == 1000


def test_missing_symbol_returns_400(client):
    assert client.get("/api/v1/prices").status_code == 400


def test_profile(client):
    response = client.get("/api/v1/profile", {"symbol": "TLV.RO"})
    assert response.status_code == 200
    assert response.json()["exchange"] == "BVB"
