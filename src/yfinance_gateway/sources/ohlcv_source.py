import math
from datetime import UTC, datetime

import yfinance as yf

from ..api.models.fundamentals_models import Candle
from ..db.fundamentals_repository import get_ohlcv
from ..db.storage import PostgresStore
from .source import Source


class OhlcvSource(Source[list[Candle]]):
    def __init__(
        self,
        ticker: str, period: str, interval: str, store: PostgresStore | None, *,
        since: datetime,
    ) -> None:
        self.ticker = ticker
        self.period = period
        self.interval = interval
        self.store = store
        self.since = since

    def get_from_yfinance(self) -> list[Candle]:
        history = yf.Ticker(self.ticker).history(period=self.period, interval=self.interval, actions=False)

        if not history.empty:
            history = history.dropna(subset=["Open", "High", "Low", "Close"])

        if history.empty:
            raise RuntimeError(f"No candles returned for {self.ticker}.")

        return [
            Candle(
                timestamp=timestamp.tz_convert(UTC).to_pydatetime(),
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=None if math.isnan(row["Volume"]) else int(row["Volume"]),
            )
            for timestamp, row in history.iterrows()
        ]

    def get_from_db(self) -> list[Candle] | None:
        if self.store is None:
            return None

        row = get_ohlcv(self.store, self.ticker, self.period, self.interval, since=self.since)

        if row is None:
            return None

        return [Candle.model_validate(candle) for candle in row.candles]
