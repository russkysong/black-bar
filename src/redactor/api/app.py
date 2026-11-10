"""FastAPI application factory.

Serves the API under /api/v1 and, when a production build exists, the React
frontend from frontend/dist at / (routes win over the static mount).
"""

from __future__ import annotations

import hmac
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from redactor import __version__
from redactor.api.errors import error_detail, http_exception_handler
from redactor.api.routes import router
from redactor.config import get_settings
from redactor.session.store import SessionStore

FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"

_CSP = (
    "default-src 'self'; "
    # Vite/React dev bundles and inline style hooks need unsafe-inline until hashed assets.
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' blob: data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'"
)

_FRAMEABLE_PDF_CSP = _CSP.replace("frame-ancestors 'none';", "frame-ancestors 'self';")


def _allows_query_token(path: str) -> bool:
    """Permit query auth only for browser-loaded files that cannot send headers."""
    if not path.startswith("/api/v1/documents/"):
        return False
    return path.endswith(
        (
            "/file",
            "/preview.pdf",
            "/export/redacted.pdf",
            "/export/manifest.json",
            "/export/receipt.json",
            "/export/legend.json",
        )
    ) or "/export/censored." in path


def create_app(sessions_dir: Path | None = None, app_token: str | None = None) -> FastAPI:
    app = FastAPI(title="Black-Bar", version=__version__)
    app.state.store = SessionStore(sessions_dir or get_settings().sessions_dir)
    app.state.app_token = app_token
    app.add_exception_handler(HTTPException, http_exception_handler)
    if app_token:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[
                "tauri://localhost",
                "http://tauri.localhost",
                "https://tauri.localhost",
                "http://localhost:1420",
            ],
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["x-blackbar-token", "content-type"],
        )

    @app.middleware("http")
    async def security_headers(request, call_next):
        expected = app.state.app_token
        if (
            expected
            and request.method != "OPTIONS"
            and request.url.path.startswith("/api/v1/")
            and request.url.path != "/api/v1/health"
        ):
            provided = request.headers.get("x-blackbar-token")
            if not provided and _allows_query_token(request.url.path):
                provided = request.query_params.get("bb_token")
            if not provided or not hmac.compare_digest(provided, expected):
                return JSONResponse(
                    {"detail": error_detail("unauthorized", "unauthorized")},
                    status_code=401,
                )
        response = await call_next(request)
        csp = _FRAMEABLE_PDF_CSP if request.url.path.endswith("/preview.pdf") else _CSP
        response.headers["Content-Security-Policy"] = csp
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/v1/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/v1/health")
    def health() -> dict:
        return {"status": "ok", "version": __version__}

    app.include_router(router)

    if FRONTEND_DIST.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")

    return app
