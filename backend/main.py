"""ChatterBox API — FastAPI application entry point."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import db
from config import settings
from logging_config import configure_logging
from routes import chat, sessions, ws

logger = logging.getLogger("chatterbox")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Open Mongo after the event loop is running; close it on shutdown.
    await db.connect(app)
    try:
        yield
    finally:
        await db.close(app)


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title="ChatterBox API", version="1.0.0", lifespan=lifespan)

    # Wildcard methods/headers are invalid together with allow_credentials=True
    # (the CORS spec forbids "*" when credentials are allowed), so enumerate them.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(Exception)
    async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        # Last-resort handler: log the full traceback server-side, return a generic
        # 500 so internal details never leak to the client. Explicit HTTPExceptions
        # and validation errors are still handled by FastAPI's own handlers.
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    @app.get("/", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(chat.router)
    app.include_router(sessions.router)
    app.include_router(ws.router)
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
