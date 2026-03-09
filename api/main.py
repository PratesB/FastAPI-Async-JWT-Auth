from fastapi import FastAPI

app = FastAPI(
    title="FastAPI authentication system",
    description="FastAPI auth system with JWT access tokens, HttpOnly refresh tokens, async SQLAlchemy, PostgreSQL, Redis and Docker",
    version="0.0.1"
)


