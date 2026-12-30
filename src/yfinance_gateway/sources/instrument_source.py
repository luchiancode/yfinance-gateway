import yfinance as yf

from ..api.models.fundamentals_models import Instrument, InstrumentClass, InstrumentPage
from ..db.fundamentals_repository import get_instruments_page
from ..db.storage import PostgresStore
from .source import Source

SKIPPED_EXCHANGES = {"OEM", "OQB", "OQX", "PNK", "BER", "DUS", "FRA", "HAM", "HAN", "MUN", "STU"}


class InstrumentSource(Source[InstrumentPage]):
    def __init__(
        self,
        asset_class: InstrumentClass, country: str, offset: int = 0, limit: int = 250,
        store: PostgresStore | None = None,
    ) -> None:
        self.asset_class = asset_class
        self.offset = offset
        self.limit = limit
        self.store = store

        self.query_type = {
            InstrumentClass.EQUITY: yf.EquityQuery,
            InstrumentClass.ETF: yf.ETFQuery,
            InstrumentClass.MUTUALFUND: yf.FundQuery,
        }[asset_class]

        template = self.query_type("gte", ["intradayprice", 0])
        self.exchanges = sorted(set(template.valid_values["exchange"][country]) - SKIPPED_EXCHANGES)

    def get_from_db(self) -> InstrumentPage | None:
        if self.store is None:
            return None

        rows, total = get_instruments_page(
            self.store, self.asset_class.value, self.exchanges, self.offset, self.limit,
        )
        
        if len(rows) == self.limit or (rows and self.offset + len(rows) >= total):
            next_offset = self.offset + len(rows)

            return InstrumentPage(
                items=[Instrument(**row.model_dump(exclude={"updated_at"})) for row in rows],
                total=total,
                offset=self.offset,
                next_offset=next_offset if next_offset < total else None,
            )
            
        return None

    def get_from_yfinance(self) -> InstrumentPage:
        asset_class = self.asset_class
        offset = self.offset
        limit = self.limit

        sort_field = "intradaymarketcap" if asset_class == InstrumentClass.EQUITY else "fundnetassets"

        query = self.query_type("is-in", ["exchange", *self.exchanges])

        response = yf.screen(
            query, offset=offset, size=limit, sortField=sort_field, sortAsc=False,
        )

        quotes = response["quotes"]
        total = response["total"]

        if not quotes and offset < total:
            raise ValueError("Received an empty page before the end of the results.")

        items = []
        for quote in quotes:
            if not quote.get("symbol"):
                continue

            name = quote.get("longName") or quote.get("shortName")
            aliases = list(dict.fromkeys(
                alias for alias in (quote.get("longName"), quote.get("shortName"))
                if alias and alias != name and alias != quote["symbol"]
            ))

            items.append(Instrument(
                symbol=quote["symbol"],
                name=name,
                asset_class=(quote.get("quoteType") or asset_class.value).upper(),
                aliases=aliases,
                exchange=quote.get("exchange"),
                currency=quote.get("currency"),
                report_currency=quote.get("financialCurrency"),
                size=quote.get("marketCap") or quote.get("netAssets"),
            ))

        next_offset = offset + len(quotes)
        
        return InstrumentPage(
            items=items,
            total=total,
            offset=offset,
            next_offset=next_offset if next_offset < total else None,
        )
