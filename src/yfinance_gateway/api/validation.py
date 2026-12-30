from typing import Annotated, Literal, TypeVar, get_args

from fastapi import HTTPException
from pydantic import Field, StringConstraints
from yfinance.const import EQUITY_SCREENER_EQ_MAP

T = TypeVar("T")

Ticker = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=500, pattern=r"^[A-Za-z0-9.^=_&+-]+$",
)]

Country = Literal[*EQUITY_SCREENER_EQ_MAP["exchange"]]

# shortest to longest, validate_range relies on the order
Period = Literal["1d", "5d", "1mo", "3mo", "6mo", "ytd", "1y", "2y", "5y", "10y", "max"]

Interval = Literal["1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h", "4h", "1d", "5d", "1wk", "1mo", "3mo"]

MAX_INTRADAY_PERIOD = {
    "1m": "5d",
    "2m": "1mo", "5m": "1mo", "15m": "1mo", "30m": "1mo", "90m": "1mo",
    "60m": "2y", "1h": "2y", "4h": "2y"
}


def validate_range(period: Period, interval: Interval) -> None:
    periods = get_args(Period)
    max_period = MAX_INTRADAY_PERIOD.get(interval)

    if max_period and periods.index(period) > periods.index(max_period):
        raise HTTPException(
            status_code=422, detail=f"Interval {interval} supports a period of at most {max_period}.",
        )


def int_range(ge: int | None = 1, le: int | None = 100) -> type[int]:
    return Annotated[int, Field(ge=ge, le=le)]


def string(min_length: int = 1, max_length: int = 100) -> type[str]:
    return Annotated[str, Field(min_length=min_length, max_length=max_length, pattern=r"^[^<>]*$")]


def list_of(item_type: type[T], min_length: int = 1, max_length: int = 100) -> type[list[T]]:
    return Annotated[list[item_type], Field(min_length=min_length, max_length=max_length)]
