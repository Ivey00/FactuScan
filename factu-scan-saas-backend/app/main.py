import logging
from contextlib import asynccontextmanager
from threading import Event, Thread

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.router import router
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.db.session import engine

settings = get_settings()


@asynccontextmanager
async def lifespan(app):
    stop, runner = Event(), None
    if settings.processing_mode == "embedded":
        from app.processing.embedded import processing_loop
        runner = Thread(target=processing_loop, args=(stop,), name="embedded-ocr", daemon=True)
        runner.start()
    try:
        yield
    finally:
        stop.set()
        if runner:
            import asyncio
            await asyncio.to_thread(runner.join, 10)


app = FastAPI(title="FactuScan API", version="0.1.0", lifespan=lifespan)
install_error_handlers(app)


@app.middleware("http")
async def browser_security(request: Request, call_next):
    origin = request.headers.get("origin")
    # CORS alone does not prevent cross-origin mutations. Validate Origin too.
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if ((origin and origin not in settings.allowed_origins)
                or request.headers.get("sec-fetch-site") == "cross-site"):
            return JSONResponse(status_code=403, content={"error": {
                "code": "untrusted_origin", "message": "Origine de la requête non autorisée."
            }})
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                   allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Content-Type", "Authorization"])
app.include_router(router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


@app.get("/ready", tags=["Health"])
def ready():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            connection.execute(text("SELECT version_num FROM alembic_version"))
        return {"status": "ready"}
    except SQLAlchemyError:
        logging.getLogger(__name__).exception("Database readiness check failed")
        return JSONResponse(status_code=503, content={"error": {
            "code": "database_unavailable", "message": "Base de données indisponible ou non migrée."
        }})
