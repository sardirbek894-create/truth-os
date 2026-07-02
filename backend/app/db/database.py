"""SQLAlchemy async engine and session management.

Provides factory helpers for building an async engine and session maker, plus
a FastAPI dependency that yields a scoped :class:`AsyncSession`.
"""

from __future__ import annotations

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base

from app.config import get_settings

# Declarative base shared by all ORM models across the application.
Base = declarative_base()


def get_engine(database_url: str, echo: bool | None = None) -> AsyncEngine:
    """Create and return an async SQLAlchemy engine.

    Args:
        database_url: Async database URL (for example an ``asyncpg`` DSN).
        echo: When provided, overrides SQL echoing; otherwise echoing is
            enabled in development environments only.

    Returns:
        A configured :class:`AsyncEngine` with a pre-sized connection pool.
    """
    settings = get_settings()
    resolved_echo = settings.is_development if echo is None else echo

    return create_async_engine(
        database_url,
        echo=resolved_echo,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=1800,
        future=True,
    )


def get_session_maker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Build an async session maker bound to the given engine.

    Args:
        engine: The async engine sessions will be bound to.

    Returns:
        An :class:`async_sessionmaker` producing :class:`AsyncSession` objects.
    """
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields a database session.

    The session maker is read from application state (set during the app
    lifespan). The session is committed on success, rolled back on error, and
    always closed.

    Yields:
        An active :class:`AsyncSession`.

    Raises:
        RuntimeError: If the session maker has not been initialised on the
            application state.
    """
    # Imported lazily to avoid a circular import with main.py.
    from app.main import app  # noqa: WPS433

    session_maker: async_sessionmaker[AsyncSession] | None = getattr(
        app.state, "session_maker", None
    )
    if session_maker is None:
        raise RuntimeError(
            "Session maker is not initialised; ensure the app lifespan ran."
        )

    session: AsyncSession = session_maker()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
