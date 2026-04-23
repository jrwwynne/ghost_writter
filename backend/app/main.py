"""
FastAPI application entry point.

This app is served locally via uvicorn (make run-local) and in production
via the Mangum Lambda adapter (lambda/handlers/api_handler.py).
"""

from __future__ import annotations

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.middleware import LoggingMiddleware
from backend.app.routes.jobs import router as jobs_router

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)

# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AWS Blog Writing Machine API",
    description=(
        "REST API for the AWS Blog Writing Machine. "
        "Accepts job submissions, returns workflow status, and exposes "
        "approve/reject endpoints for the human-in-the-loop review step."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────

# In production, restrict origins to your actual frontend domain.
_allowed_origins = os.environ.get("CORS_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(LoggingMiddleware)

# ─── Routes ───────────────────────────────────────────────────────────────────

app.include_router(jobs_router)


@app.get("/health", tags=["health"], summary="Health check")
def health_check() -> dict:
    return {"status": "ok", "service": "blog-writing-machine"}
