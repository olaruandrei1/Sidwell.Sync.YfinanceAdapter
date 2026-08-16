# Sidwell.Sync.YfinanceAdapter

Stateless Django + DRF microservice that wraps the unofficial `yfinance` library behind a small, stable HTTP contract. It is the only price source for non-US markets (BVB `.RO`, `.DE`, `.L`, `.AS`, …), consumed by `Sidwell.Sync` as a Yahoo `IPriceSource`.

## Design

Hexagonal (ports & adapters). Django is only the delivery mechanism; the domain and application layers are framework-agnostic.

```
config/                     Django project (settings, urls, wsgi/asgi) — no DB, no ORM, no admin/auth
bridge/
  domain/                   PriceBar / PriceSeries / TickerProfile (frozen dataclasses, Decimal money) + exceptions
  application/              PriceProvider port (Protocol) + PriceService use case
  infrastructure/           YFinanceProvider adapter + container (composition root)
  api/                      DRF serializers, views, urls, domain exception handler
  tests/                    service (pure), provider (yfinance mocked), api (DRF client)
```

- **Stateless:** no database, no migrations. `INSTALLED_APPS` is only `rest_framework` + `bridge`.
- **No business logic in Python** — only fetch + normalize to the contract. Dedup, persistence and scoring stay in .NET.
- **Money as `Decimal`** end to end; prices are serialized as strings so the .NET side parses `decimal` without a float round-trip.

## Contract

`GET /health` → `{"status": "ok"}`

`GET /api/v1/prices?symbol=TLV.RO&start=2024-01-01&end=2024-12-31`
```json
{
  "symbol": "TLV.RO",
  "currency": "RON",
  "bars": [
    { "date": "2024-01-02", "open": "10.000000", "high": "10.800000", "low": "9.900000", "close": "10.500000", "volume": 1000 }
  ]
}
```
`start`/`end` are optional (default: last 365 days). Unknown/empty data returns `200` with `"bars": []`.

`GET /api/v1/profile?symbol=TLV.RO` → `{ "name": ..., "currency": ..., "exchange": ... }`

Errors: invalid symbol → `400`; yfinance upstream failure → `502`.

## Run

```bash
docker build -t sidwell-yfinance-adapter .
docker run --rm -p 8000:8000 sidwell-yfinance-adapter
curl "http://localhost:8000/api/v1/prices?symbol=TLV.RO"
```

Local (dev):
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py runserver 0.0.0.0:8000
pytest
```

## How Sidwell.Sync consumes it

Internal Docker network only (no public port). On the .NET side a `YahooBridgePriceSource : IPriceSource` (`Source = DataSource.Yahoo`) calls `GET /api/v1/prices`, maps the JSON to `PriceBar[]`, and the `SourceRouter` routes non-US exchanges to it. Because it is just another `IPriceSource`, the rest of Sync is unchanged.
