"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI


def create_app() -> FastAPI:
    """Create the HTTP API application."""
    app = FastAPI(title="Consultation Booking Bot API")

    @app.get("/health")
    async def health() -> dict[str, str]:
        """Report process liveness without checking dependencies."""
        return {"status": "ok"}

    return app
