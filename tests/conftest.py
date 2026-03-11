import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
import httpx
from httpx import ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from api.main import app
from api.db.session import Base, get_session  



@pytest.fixture(scope="session")
async def test_engine():
    """Creates the SQLite in-memory engine + tables once"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        connect_args={"check_same_thread": False},
    )

    async with engine.begin() as async_connection:
        await async_connection.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as async_connection:
        await async_connection.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture(scope="function")
async def db_session(test_engine):
    """Session per test with automatic rollback (total isolation)"""
    async_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        yield session
        await session.rollback()  


@pytest.fixture(scope="function")
async def client(db_session):
    """Async HTTP client + database dependency override"""
    
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_session] = override_get_db

    transport = ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test",) as ac:
        yield ac

    app.dependency_overrides.clear()