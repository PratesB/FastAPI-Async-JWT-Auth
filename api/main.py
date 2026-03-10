from fastapi import FastAPI
from api.routers import users, system



app = FastAPI(
    title="FastAPI authentication system",
    description="FastAPI auth system with JWT access tokens, HttpOnly refresh tokens, async SQLAlchemy, PostgreSQL, Redis and Docker",
    version="0.0.1"
)

app.include_router(users.router)
app.include_router(system.router)
