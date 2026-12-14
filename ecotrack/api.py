"""HTTP application boundary for the EcoTrack service.

The calculation library remains independently importable. Install the
api extra before importing this module:

    python -m pip install -e ".[api]"
"""

from fastapi import FastAPI


def create_app() -> FastAPI:
    """Create the EcoTrack ASGI application.

    Health endpoints intentionally have no database dependency yet. Their
    readiness semantics must be extended when durable storage is introduced.
    """
    app = FastAPI(
        title="EcoTrack API",
        description=(
            "HTTP service boundary for the EcoTrack calculation platform."
        ),
        version="0.1.0",
    )

    @app.get("/health/live", tags=["health"])
    def liveness() -> dict[str, str]:
        """Report that the application process is responding."""
        return {"status": "ok"}

    @app.get("/health/ready", tags=["health"])
    def readiness() -> dict[str, str]:
        """Report readiness while the service has no external dependencies."""
        return {"status": "ready"}

    return app


app = create_app()