import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from app.core.config import settings
from app.core.logging import logger
from app.core.exceptions import CustomException
from app.core.response import error_response
from app.core.limiter import limiter
from app.api.v1.router import api_router
from app.db.seed import seed_data

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting FinWise AI Backend Service...")
    settings.validate_production_secrets()
    if settings.ENVIRONMENT.lower() == "development":
        await seed_data()
    elif not await database_ready():
        raise RuntimeError("FinWise database unavailable or missing migrations")
    yield
    logger.info("Shutting down FinWise AI Backend Service...")

is_prod = settings.ENVIRONMENT.lower() == "production"

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=None if is_prod else f"{settings.API_V1_STR}/openapi.json",
    docs_url=None if is_prod else "/docs",
    redoc_url=None if is_prod else "/redoc",
    lifespan=lifespan
)

# Rate Limiting (applied per-route via @limiter.limit(...) — see auth endpoints)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    request_id = getattr(request.state, "request_id", None)
    return JSONResponse(
        status_code=429,
        content=error_response(
            message="Too many requests. Please try again later.",
            errors={"detail": str(exc.detail)},
            request_id=request_id,
        ),
    )

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request ID, Logging & Security Headers Middleware
@app.middleware("http")
async def add_request_id_and_log(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", f"req-{uuid.uuid4().hex[:12]}")
    request.state.request_id = request_id

    start_time = time.time()
    logger.info(f"[{request_id}] {request.method} {request.url.path}")

    try:
        response = await call_next(request)
        process_time = (time.time() - start_time) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-MS"] = f"{process_time:.2f}"

        # Inject Security Headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-XSS-Protection"] = "1; mode=block"

        logger.info(f"[{request_id}] Status {response.status_code} - {process_time:.2f}ms")
        return response
    except Exception as exc:
        process_time = (time.time() - start_time) * 1000
        logger.error(f"[{request_id}] Unhandled Exception: {type(exc).__name__} after {process_time:.2f}ms")
        detail_msg = "An unexpected error occurred." if is_prod else str(exc)
        return JSONResponse(
            status_code=500,
            content=error_response(message="Internal Server Error", errors={"detail": detail_msg}, request_id=request_id)
        )

# Custom Exception Handler
@app.exception_handler(CustomException)
async def custom_exception_handler(request: Request, exc: CustomException):
    request_id = getattr(request.state, "request_id", None)
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(message=exc.message, errors=exc.errors, request_id=request_id)
    )

# Include Router
app.include_router(api_router, prefix=settings.API_V1_STR)

async def database_ready():
    from app.database.session import engine
    from sqlalchemy import text
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT id FROM transactions LIMIT 0"))
        return True
    except Exception:
        return False


@app.get("/ready", tags=["System"])
async def readiness():
    if not await database_ready():
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ready"}


@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "project": settings.PROJECT_NAME, "version": "1.0.0"}
