"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routes import auth as auth_routes
from app.routes import checkout as checkout_routes


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create database tables on startup."""
    init_db()
    yield


app = FastAPI(
    title="Simple Checkout Service",
    description=(
        "A lightweight checkout calculation API with JWT auth and pluggable "
        "persistence (SQLite by default, Postgres-ready via DATABASE_URL)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth_routes.router)
app.include_router(checkout_routes.router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    """Liveness probe."""
    return {"status": "ok"}
