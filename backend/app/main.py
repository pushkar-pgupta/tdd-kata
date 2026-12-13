"""FastAPI application entry point."""
from fastapi import FastAPI

app = FastAPI(title="Event Ticket Booking System")


@app.get("/api/health")
def health() -> dict:
    """Simple liveness check."""
    return {"status": "ok"}