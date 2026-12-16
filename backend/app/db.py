from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


# prepare_threshold=None: server-side prepared statements break behind a transaction
# pooler (Neon "-pooler" hosts, PgBouncer). The small pool suits free-tier limits.
engine = create_engine(get_settings().database_url, pool_pre_ping=True, pool_size=3,
                       max_overflow=5, pool_recycle=280,
                       connect_args={"prepare_threshold": None})
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
