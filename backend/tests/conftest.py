"""Shared pytest fixtures for the Tabiy ID Olympus Engine v9.0 test suite."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """Synchronous FastAPI test client bound to the main application."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def mock_redis():
    """AsyncMock Redis client exposing the methods used by the backend."""
    redis = AsyncMock()
    redis.setex = AsyncMock(return_value=True)
    redis.get = AsyncMock(return_value=None)
    redis.delete = AsyncMock(return_value=1)
    redis.ping = AsyncMock(return_value=True)
    return redis


@pytest.fixture
def mock_db():
    """AsyncMock SQLAlchemy async session with sync add() semantics."""
    db = AsyncMock()
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()

    execute_result = MagicMock()
    execute_result.scalar_one_or_none.return_value = None
    execute_result.scalars.return_value.all.return_value = []
    execute_result.first.return_value = None
    db.execute = AsyncMock(return_value=execute_result)
    return db


@pytest.fixture
def sample_landmarks():
    """100 deterministic normalized landmarks for liveness/encoder tests."""
    return [
        {
            "x": round(0.30 + (i % 10) * 0.04, 4),
            "y": round(0.30 + (i // 10) * 0.04, 4),
            "z": round(-0.02 + (i % 5) * 0.01, 4),
        }
        for i in range(100)
    ]
