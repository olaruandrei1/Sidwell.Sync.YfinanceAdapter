from __future__ import annotations

from datetime import date, timedelta

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from bridge.api.serializers import (
    PriceQuerySerializer,
    PriceSeriesSerializer,
    TickerProfileSerializer,
)
from bridge.infrastructure.container import get_price_service

_DEFAULT_LOOKBACK_DAYS = 365


class HealthView(APIView):
    def get(self, request: Request) -> Response:
        return Response({"status": "ok"})


class PricesView(APIView):
    def get(self, request: Request) -> Response:
        query = PriceQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        params = query.validated_data

        end = params.get("end") or date.today()
        start = params.get("start") or (end - timedelta(days=_DEFAULT_LOOKBACK_DAYS))

        series = get_price_service().get_daily_prices(params["symbol"], start, end)

        return Response(PriceSeriesSerializer(series).data)


class ProfileView(APIView):
    def get(self, request: Request) -> Response:
        symbol = request.query_params.get("symbol", "")
        profile = get_price_service().get_profile(symbol)
        return Response(TickerProfileSerializer(profile).data)


class FinancialsView(APIView):
    """Annual and quarterly income statement data from Yahoo Finance."""

    def get(self, request: Request) -> Response:
        import yfinance as yf

        symbol = request.query_params.get("symbol", "")
        if not symbol:
            return Response({"error": "symbol required"}, status=400)

        try:
            ticker = yf.Ticker(symbol)

            def _frame_to_records(frame, period: str) -> list[dict]:
                if frame is None or frame.empty:
                    return []
                records = []
                for col in frame.columns:
                    row: dict = {"period": period, "asOfDate": str(col.date()) if hasattr(col, "date") else str(col)}
                    for idx in frame.index:
                        val = frame.loc[idx, col]
                        row[str(idx)] = None if (val is None or (hasattr(val, "__float__") and float("nan") == float(val))) else float(val)
                    records.append(row)
                return records

            annual = _frame_to_records(ticker.income_stmt, "FY")
            quarterly = _frame_to_records(ticker.quarterly_income_stmt, "Q")

            return Response({"annual": annual, "quarterly": quarterly})
        except Exception as exc:
            return Response({"error": str(exc)}, status=502)


class AnalystTargetsView(APIView):
    """Analyst price targets from Yahoo Finance."""

    def get(self, request: Request) -> Response:
        import yfinance as yf

        symbol = request.query_params.get("symbol", "")
        if not symbol:
            return Response({"error": "symbol required"}, status=400)

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.get_info()

            result = {
                "targetMeanPrice": info.get("targetMeanPrice"),
                "targetHighPrice": info.get("targetHighPrice"),
                "targetLowPrice": info.get("targetLowPrice"),
                "targetMedianPrice": info.get("targetMedianPrice"),
                "numberOfAnalystOpinions": info.get("numberOfAnalystOpinions"),
                "recommendationMean": info.get("recommendationMean"),
                "recommendationKey": info.get("recommendationKey"),
            }

            return Response(result)
        except Exception as exc:
            return Response({"error": str(exc)}, status=502)


class RecommendationsView(APIView):
    """Analyst recommendation trends from Yahoo Finance."""

    def get(self, request: Request) -> Response:
        import yfinance as yf

        symbol = request.query_params.get("symbol", "")
        if not symbol:
            return Response({"error": "symbol required"}, status=400)

        try:
            ticker = yf.Ticker(symbol)
            recs = ticker.recommendations

            if recs is None or recs.empty:
                return Response([])

            records = []
            for idx, row in recs.iterrows():
                records.append({
                    "period": str(idx.date()) if hasattr(idx, "date") else str(idx),
                    "strongBuy": int(row.get("strongBuy", 0)),
                    "buy": int(row.get("buy", 0)),
                    "hold": int(row.get("hold", 0)),
                    "sell": int(row.get("sell", 0)),
                    "strongSell": int(row.get("strongSell", 0)),
                })

            return Response(records[-4:])
        except Exception as exc:
            return Response({"error": str(exc)}, status=502)


class KeyStatsView(APIView):
    """Valuation, risk, and analyst key statistics from Yahoo Finance (yfinance .info).

    Exists because Finnhub (the other key-stats source) doesn't cover most non-US exchanges
    (e.g. BVB/.RO tickers) — yfinance's .info dict has this data for those tickers instead.
    """

    def get(self, request: Request) -> Response:
        import yfinance as yf

        symbol = request.query_params.get("symbol", "")
        if not symbol:
            return Response({"error": "symbol required"}, status=400)

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.get_info()

            buy = hold = sell = None
            try:
                recs = ticker.recommendations
                if recs is not None and not recs.empty:
                    latest = recs.iloc[-1]
                    buy = int(latest.get("strongBuy", 0)) + int(latest.get("buy", 0))
                    hold = int(latest.get("hold", 0))
                    sell = int(latest.get("sell", 0)) + int(latest.get("strongSell", 0))
            except Exception:
                pass

            result = {
                "trailingPE": info.get("trailingPE"),
                "priceToBook": info.get("priceToBook"),
                "returnOnEquity": info.get("returnOnEquity"),
                "beta": info.get("beta"),
                "debtToEquity": info.get("debtToEquity"),
                "revenueGrowth": info.get("revenueGrowth"),
                "enterpriseToEbitda": info.get("enterpriseToEbitda"),
                "marketCap": info.get("marketCap"),
                "earningsTimestamp": info.get("earningsTimestamp"),
                "targetMeanPrice": info.get("targetMeanPrice"),
                "analystBuy": buy,
                "analystHold": hold,
                "analystSell": sell,
            }

            return Response(result)
        except Exception as exc:
            return Response({"error": str(exc)}, status=502)


class LivePriceView(APIView):
    """Fast live prices from yfinance for simulation seeding."""

    def get(self, request: Request) -> Response:
        import concurrent.futures
        import yfinance as yf

        symbols_param = request.query_params.get("symbols", "") or request.query_params.get("symbol", "")
        if not symbols_param:
            return Response({"error": "symbol or symbols required"}, status=400)

        symbols = [s.strip().upper() for s in symbols_param.split(",") if s.strip()]
        result = {}

        def _fetch_symbol(sym: str) -> tuple[str, float | None]:
            try:
                ticker = yf.Ticker(sym)
                price = None
                currency = None
                if hasattr(ticker, "fast_info"):
                    if hasattr(ticker.fast_info, "last_price"):
                        price = ticker.fast_info.last_price
                    if hasattr(ticker.fast_info, "currency"):
                        currency = ticker.fast_info.currency

                if price is None or (isinstance(price, float) and float("nan") == float(price)):
                    hist = ticker.history(period="5d")
                    if not hist.empty and "Close" in hist:
                        price = float(hist["Close"].iloc[-1])

                if price is not None and not (isinstance(price, float) and float("nan") == float(price)):
                    price_val = float(price)
                    # London Stock Exchange quotes in GBp (pence sterling), convert to GBP
                    if currency in ("GBp", "GBX", "GBp") and sym.endswith(".L") and price_val > 200:
                        price_val /= 100.0
                    elif sym.endswith(".L") and price_val > 200:
                        price_val /= 100.0

                    return sym, round(price_val, 4)
            except Exception:
                pass
            return sym, None

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(_fetch_symbol, sym) for sym in symbols]
            for f in concurrent.futures.as_completed(futures):
                sym, price = f.result()
                if price is not None and price > 0:
                    result[sym] = price

        return Response(result)

