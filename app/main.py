import logging
import os
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import INSECURE_DEFAULT_SECRET_KEY, settings
from app.core.logging_config import configure_logging
from app.db.database import Base, engine
from app.api import anomaly, auth, dashboard, datasets, eda, forecast, ml, preprocessing

configure_logging()
logger = logging.getLogger("app")
request_logger = logging.getLogger("app.requests")

# Refuse to boot with the placeholder JWT secret -- anyone who has seen this
# codebase (e.g. via a public repo) knows the default value, so tokens signed
# with it are trivially forgeable. Set a real SECRET_KEY in .env to fix this;
# set ALLOW_INSECURE_SECRET_KEY=true only for a quick disposable local test.
if settings.SECRET_KEY == INSECURE_DEFAULT_SECRET_KEY and os.getenv("ALLOW_INSECURE_SECRET_KEY") != "true":
    raise RuntimeError(
        "SECRET_KEY is still the insecure default value. Set a real random SECRET_KEY in "
        "your .env file (see README for how to generate one). To bypass this check for a "
        "throwaway local run only, set ALLOW_INSECURE_SECRET_KEY=true."
    )

# Create DB tables (for dev; use Alembic migrations in production)
Base.metadata.create_all(bind=engine)
logger.info("Database tables ready.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="End-to-end ML platform for demand forecasting, trend detection, "
                 "anomaly detection, and business insights.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Access-log every request with method, path, status code, and latency."""
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    request_logger.info(
        "%s %s -> %s (%.1fms)",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Log the full traceback for any unexpected error and return a safe,
    generic 500 response instead of leaking internals to the client."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again or contact support."},
    )


app.include_router(auth.router)
app.include_router(datasets.router)
app.include_router(preprocessing.router)
app.include_router(eda.router)
app.include_router(ml.router)
app.include_router(forecast.router)
app.include_router(anomaly.router)
app.include_router(dashboard.router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}
