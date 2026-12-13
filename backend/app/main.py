"""FastAPI application entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (registers models on Base.metadata)
from app.core.errors import AppError
from app.database import Base, engine
from app.routers import auth, bookings, events


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create tables on startup (no migrations, to keep the project simple)."""
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Event Ticket Booking System", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(events.router)
app.include_router(bookings.router)


@app.exception_handler(AppError)
async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/api/health")
def health() -> dict:
    """Simple liveness check."""
    return {"status": "ok"}