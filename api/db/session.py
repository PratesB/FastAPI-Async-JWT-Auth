# Creates the async database engine and session factory for SQLAlchemy.

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from api.core.config import DATABASE_URL


Base = declarative_base()

engine = create_async_engine(DATABASE_URL, echo=False)

async_session_local = async_sessionmaker(engine, expire_on_commit=False)

async def get_session():
    async with async_session_local() as session:
        yield session