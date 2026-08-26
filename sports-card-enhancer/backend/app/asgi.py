"""Canonical ASGI entrypoint including the existing API and mobile routes."""
from app.main import app
from app.api.mobile import router as mobile_router

app.include_router(mobile_router)
