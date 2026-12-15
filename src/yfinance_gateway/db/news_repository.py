from collections.abc import Iterable
from datetime import UTC, datetime

from sqlalchemy.dialects.postgresql import insert
from sqlmodel import Session, select

from ..api.models.news_models import Article
from .storage import PostgresStore
from .tables import NewsArticle


def save_articles(store: PostgresStore, articles: Iterable[Article]) -> None:
    fetched_at = datetime.now(UTC)

    rows = {
        article.external_id: {
            **article.model_dump(exclude={"content"}),
            "fetched_at": fetched_at,
        }
        for article in articles
        if article.external_id is not None
    }

    if not rows:
        return

    with Session(store.engine) as session:
        existing = set(session.exec(
            select(NewsArticle.external_id).where(NewsArticle.external_id.in_(rows))
        ).all())

    #check existing
    rows = {key: row for key, row in rows.items() if key not in existing}
    if not rows:
        return

    statement = insert(NewsArticle).values(list(rows.values()))
    statement = statement.on_conflict_do_nothing(index_elements=[NewsArticle.external_id])

    with Session(store.engine) as session:
        session.execute(statement)
        session.commit()


def stored_articles(store: PostgresStore, offset: int, limit: int) -> list[NewsArticle]:
    with Session(store.engine) as session:
        return list(session.exec(
            select(NewsArticle)
            .order_by(NewsArticle.published_at.desc().nullslast(), NewsArticle.external_id)
            .offset(offset)
            .limit(limit)
        ).all())
