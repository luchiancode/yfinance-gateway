from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, Query

from .models.fundamentals_models import Candle, InstrumentClass, InstrumentPage, Quote, Ratios
from ..service.fundamentals_service import (
    TickerNotFoundError,
    get_instruments as _get_instruments,
    get_ohlcv as _get_ohlcv,
    get_quotes as _get_quotes,
    get_ratios as _get_ratios,
)
from .validation import Interval, Period, Ticker, int_range, list_of, validate_range
from .deps import StoreDep

router = APIRouter()


@router.post(
    "/quotes",
    summary="Get quotes for multiple tickers",
    description=(
        "Accepts a JSON array of tickers. Returns the latest available regular-market "
    ),
)
def get_quotes(
    tickers: Annotated[
        list_of(Ticker, max_length=20),
        Body(description="Tickers", examples=[["MSFT", "AAPL", "GOOG"]]),
    ],
    store: StoreDep,
) -> dict[str, Quote]:
    ticker_list = list(dict.fromkeys(ticker.upper() for ticker in tickers))
    try:
        return _get_quotes(ticker_list, store)
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"No data found for ticker {exc}.") from exc


@router.get(
    "/ratios/{ticker}",
    summary="Get financial ratios for a ticker",
    description="Returns valuation, liquidity, leverage and profitability ratios for a ticker.",
)
def get_ratios(ticker: Ticker, store: StoreDep) -> Ratios:
    try:
        return _get_ratios(ticker.upper(), store)
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"No data found for ticker {exc}.") from exc


@router.get(
    "/ohlcv/{ticker}",
    summary="Get OHLCV candles for a ticker",
    description="Returns split- and dividend-adjusted OHLCV candles with UTC timestamps.",
)
def get_ohlcv(
    ticker: Ticker,
    store: StoreDep,
    period: Annotated[Period, Query(description="Time range to return")] = "1y",
    interval: Annotated[Interval, Query(description="Candle size; intraday ranges are limited")] = "1d",
) -> list[Candle]:
    validate_range(period, interval)
    return _get_ohlcv(ticker.upper(), period, interval, store)


@router.get(
    "/instruments",
    summary="List instruments for database seeding",
    description=(
        "Paginate stocks, ETFs and mutual funds across yfinance-supported exchanges. "
        "Ordered by size descending: market cap for stocks, net assets for funds. "
    ),
)
def get_instruments(
    store: StoreDep,
    asset_class: Annotated[
        InstrumentClass, Query(alias="assetClass", description="Instrument type"),
    ] = InstrumentClass.EQUITY,
    offset: Annotated[int_range(ge=0, le=None), Query(description="Result offset; follow nextOffset")] = 0,
    limit: Annotated[int_range(le=250), Query(description="Maximum number of results")] = 250,
) -> InstrumentPage:
    return _get_instruments(asset_class, offset=offset, limit=limit, store=store)
