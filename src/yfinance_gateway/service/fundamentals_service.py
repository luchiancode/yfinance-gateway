from datetime import UTC, datetime, timedelta

from ..api.models.fundamentals_models import Candle, InstrumentClass, InstrumentPage, Quote, Ratios
from ..api.validation import Interval, Period
from ..db.fundamentals_repository import save_instruments, save_ohlcv, save_quote, save_ratio
from ..db.storage import PostgresStore
from ..sources.instrument_source import InstrumentSource
from ..sources.ohlcv_source import OhlcvSource
from ..sources.quote_source import QuoteSource, TickerNotFoundError
from ..sources.ratios_source import RatiosSource
from ..sources.source import Source

__all__ = [
    "SNAPSHOT_TTL",
    "TickerNotFoundError",
    "get_instruments",
    "get_ohlcv",
    "get_quote",
    "get_quotes",
    "get_ratios",
]

SNAPSHOT_TTL = timedelta(minutes=2)


def get_instruments(
    asset_class: InstrumentClass, offset: int = 0, limit: int = 250,
    store: PostgresStore | None = None,
) -> InstrumentPage:
    source: Source[InstrumentPage] = InstrumentSource(asset_class, offset, limit, store)
    page = source.get_from_db()

    if page is not None:
        return page

    page = source.get_from_yfinance()
    if store is not None:
        save_instruments(store, page.items)
        
    return page


def get_quote(
    ticker: str, store: PostgresStore | None = None,
) -> Quote:
    now = datetime.now(UTC)
    source: Source[Quote] = QuoteSource(ticker, store, since=now - SNAPSHOT_TTL)
    result = source.get_from_db()

    if result is not None:
        return result

    result = source.get_from_yfinance()

    if store is not None:
        save_quote(store, result)

    return result


def get_quotes(
    tickers: list[str], store: PostgresStore | None = None,
) -> dict[str, Quote]:
    return {ticker: get_quote(ticker, store) for ticker in tickers}


def get_ratios(
    ticker: str, store: PostgresStore | None = None,
) -> Ratios:
    now = datetime.now(UTC)
    source: Source[Ratios] = RatiosSource(ticker, store, since=now - SNAPSHOT_TTL)
    result = source.get_from_db()

    if result is not None:
        return result

    result = source.get_from_yfinance()

    if store is not None:
        save_ratio(store, result)

    return result


def get_ohlcv(
    ticker: str, period: Period, interval: Interval, store: PostgresStore | None = None,
) -> list[Candle]:
    now = datetime.now(UTC)
    source: Source[list[Candle]] = OhlcvSource(ticker, period, interval, store, since=now - SNAPSHOT_TTL)
    result = source.get_from_db()

    if result is not None:
        return result

    result = source.get_from_yfinance()

    if store is not None:
        save_ohlcv(store, ticker, period, interval, result)

    return result
