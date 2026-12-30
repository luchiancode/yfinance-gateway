from collections.abc import Iterable
from datetime import UTC, datetime

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import Session, select

from ..api.models.fundamentals_models import Candle, Instrument, Quote, Ratios
from .storage import PostgresStore
from .tables import Instrument as InstrumentTable, OhlcvSnapshot, QuoteSnapshot, RatioSnapshot


def save_instruments(store: PostgresStore, items: Iterable[Instrument]) -> None:
    updated_at = datetime.now(UTC)

    rows = {
        item.symbol: {**item.model_dump(), "size": item.size, "updated_at": updated_at}
        for item in items
    }
    
    if not rows:
        return

    statement = insert(InstrumentTable).values(list(rows.values()))
    statement = statement.on_conflict_do_update(
        index_elements=[InstrumentTable.symbol],
        set_={key: statement.excluded[key] for key in next(iter(rows.values())) if key != "symbol"},
    )

    with Session(store.engine) as session:
        session.execute(statement)
        session.commit()


def get_instruments_page(
    store: PostgresStore, asset_class: str, exchanges: list[str], offset: int, limit: int,
) -> tuple[list[InstrumentTable], int]:
    filters = (InstrumentTable.asset_class == asset_class, InstrumentTable.exchange.in_(exchanges))

    with Session(store.engine) as session:
        rows = session.exec(
            select(InstrumentTable)
            .where(*filters)
            .order_by(InstrumentTable.size.desc().nullslast(), InstrumentTable.symbol)
            .offset(offset)
            .limit(limit)
        ).all()

        total = session.exec(
            select(func.count()).select_from(InstrumentTable)
            .where(*filters)
        ).one()

    return list(rows), total


def get_quote(store: PostgresStore, ticker: str, since: datetime) -> QuoteSnapshot | None:
    with Session(store.engine) as session:
        return session.exec(
            select(QuoteSnapshot)
            .where(QuoteSnapshot.symbol == ticker, QuoteSnapshot.recorded_at >= since)
            .order_by(QuoteSnapshot.id.desc())
            .limit(1)
        ).first()


def save_quote(store: PostgresStore, record: Quote) -> None:
    with Session(store.engine) as session:
        session.add(QuoteSnapshot(**record.model_dump()))
        session.commit()


def get_ratio(store: PostgresStore, ticker: str, since: datetime) -> RatioSnapshot | None:
    with Session(store.engine) as session:
        return session.exec(
            select(RatioSnapshot)
            .where(RatioSnapshot.symbol == ticker, RatioSnapshot.recorded_at >= since)
            .order_by(RatioSnapshot.id.desc())
            .limit(1)
        ).first()


def save_ratio(store: PostgresStore, record: Ratios) -> None:
    with Session(store.engine) as session:
        session.add(RatioSnapshot(**record.model_dump()))
        session.commit()


def get_ohlcv(
    store: PostgresStore, ticker: str, period: str, interval: str, since: datetime,
) -> OhlcvSnapshot | None:
    with Session(store.engine) as session:
        return session.exec(
            select(OhlcvSnapshot)
            .where(
                OhlcvSnapshot.symbol == ticker,
                OhlcvSnapshot.period == period,
                OhlcvSnapshot.interval == interval,
                OhlcvSnapshot.recorded_at >= since,
            )
            .order_by(OhlcvSnapshot.id.desc())
            .limit(1)
        ).first()


def save_ohlcv(
    store: PostgresStore, ticker: str, period: str, interval: str, candles: list[Candle],
) -> None:
    with Session(store.engine) as session:
        session.add(OhlcvSnapshot(
            symbol=ticker,
            period=period,
            interval=interval,
            candles=[candle.model_dump(mode="json") for candle in candles],
        ))
        session.commit()
