from collections.abc import AsyncGenerator
from pathlib import Path

from app.core.config import get_settings
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def _ensure_sqlite_dir(url: str) -> None:
    if url.startswith("sqlite+aiosqlite:///") and ":memory:" not in url:
        rel = url.replace("sqlite+aiosqlite:///", "", 1)
        p = Path(rel).parent
        p.mkdir(parents=True, exist_ok=True)


def create_engine_and_session(database_url: str | None = None):
    settings = get_settings()
    url = database_url or settings.database_url
    _ensure_sqlite_dir(url)
    connect_args = {}
    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    engine = create_async_engine(url, echo=False, future=True, connect_args=connect_args)

    if url.startswith("sqlite"):
        @event.listens_for(engine.sync_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    return engine, session_factory


engine, AsyncSessionLocal = create_engine_and_session()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def ensure_status_view(conn) -> None:
    """Create or replace SQL view v_competitions_with_status matching Python status_engine."""
    dialect = conn.dialect.name
    if dialect == "postgresql":
        await conn.execute(text("DROP VIEW IF EXISTS v_competitions_with_status"))
        await conn.execute(
            text(
                """
                CREATE VIEW v_competitions_with_status AS
                SELECT
                    c.*,
                    CASE
                        WHEN c.status_override IN ('postponed', 'cancelled') THEN c.status_override
                        WHEN c.registration_deadline IS NOT NULL AND NOW() > c.registration_deadline THEN
                            CASE
                                WHEN c.competition_end IS NOT NULL AND NOW() > c.competition_end THEN 'completed'
                                WHEN c.competition_start IS NOT NULL AND NOW() >= c.competition_start THEN 'ongoing'
                                ELSE 'closed'
                            END
                        WHEN c.registration_start IS NOT NULL AND NOW() < c.registration_start THEN 'upcoming'
                        WHEN c.registration_deadline IS NOT NULL
                             AND c.registration_deadline <= (NOW() + INTERVAL '14 days') THEN 'closing_soon'
                        WHEN c.registration_deadline IS NULL AND c.competition_end IS NOT NULL
                             AND NOW() > c.competition_end THEN 'completed'
                        ELSE 'open'
                    END AS computed_status
                FROM competitions c
                WHERE c.deleted_at IS NULL
                """
            )
        )
    else:
        await conn.execute(text("DROP VIEW IF EXISTS v_competitions_with_status"))
        await conn.execute(
            text(
                """
                CREATE VIEW v_competitions_with_status AS
                SELECT
                    c.*,
                    CASE
                        WHEN c.status_override IN ('postponed', 'cancelled') THEN c.status_override
                        WHEN c.registration_deadline IS NOT NULL
                             AND datetime('now') > datetime(c.registration_deadline) THEN
                            CASE
                                WHEN c.competition_end IS NOT NULL
                                     AND datetime('now') > datetime(c.competition_end) THEN 'completed'
                                WHEN c.competition_start IS NOT NULL
                                     AND datetime('now') >= datetime(c.competition_start) THEN 'ongoing'
                                ELSE 'closed'
                            END
                        WHEN c.registration_start IS NOT NULL
                             AND datetime('now') < datetime(c.registration_start) THEN 'upcoming'
                        WHEN c.registration_deadline IS NOT NULL
                             AND datetime(c.registration_deadline) <= datetime('now', '+14 days') THEN 'closing_soon'
                        WHEN c.registration_deadline IS NULL AND c.competition_end IS NOT NULL
                             AND datetime('now') > datetime(c.competition_end) THEN 'completed'
                        ELSE 'open'
                    END AS computed_status
                FROM competitions c
                WHERE c.deleted_at IS NULL
                """
            )
        )
