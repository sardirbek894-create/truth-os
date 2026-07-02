"""FastAPI application factory for Tabiy ID Olympus Engine v9.0.

Wires together configuration, structured logging, Prometheus metrics, the
async database engine, the Redis client, exception handling, request
middleware, operational probes, and the verification router from PART 1.

Circular imports are avoided by keeping all shared runtime state on
``app.state``. DB/Redis dependencies read from ``request.app.state`` instead
of importing this module, so nothing in ``app.db`` needs to import ``main``.
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from typing import AsyncIterator, Awaitable, Callable

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import Settings, get_settings
from app.db.database import get_engine, get_session_maker
from app.db.redis_client import get_redis_client
from app.utils.logger import get_logger
from app.utils.metrics import track_request

settings: Settings = get_settings()
logger = get_logger("tabiy.main")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage startup and shutdown of shared resources.

    On startup the async database engine, session maker, and Redis client are
    created and stored on ``app.state`` so request-scoped dependencies can
    reach them without importing this module. On shutdown every connection is
    disposed of cleanly, with failures logged rather than raised so shutdown
    always completes.

    Args:
        app: The FastAPI application instance.

    Yields:
        Control back to the running application while resources stay open.
    """
    logger.info("starting_up", env=settings.APP_ENV, version=settings.APP_VERSION)

    engine = get_engine(settings.DATABASE_URL)
    session_maker = get_session_maker(engine)
    app.state.engine = engine
    app.state.session_maker = session_maker

    redis_client = get_redis_client(settings.REDIS_URL)
    app.state.redis = redis_client

    logger.info("startup_complete")

    try:
        yield
    finally:
        logger.info("shutting_down")

        try:
            await redis_client.aclose()
        except Exception as exc:  # noqa: BLE001
            logger.warning("redis_close_failed", error=str(exc))

        try:
            await engine.dispose()
        except Exception as exc:  # noqa: BLE001
            logger.warning("engine_dispose_failed", error=str(exc))

        app.state.session_maker = None
        app.state.redis = None
        logger.info("shutdown_complete")


def _register_exception_handlers(app: FastAPI) -> None:
    """Register application-wide exception handlers.

    Args:
        app: The FastAPI application instance.
    """

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        """Return a structured JSON body for HTTP exceptions.

        Args:
            request: The request that triggered the exception.
            exc: The raised HTTP exception.

        Returns:
            A JSON response mirroring the exception status and detail.
        """
        logger.warning(
            "http_exception",
            path=request.url.path,
            status_code=exc.status_code,
            detail=exc.detail,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": "http_error", "detail": exc.detail},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Return a structured JSON body for request validation errors.

        Args:
            request: The request that failed validation.
            exc: The validation error describing the failures.

        Returns:
            A ``422`` JSON response listing the validation errors.
        """
        logger.warning(
            "validation_error",
            path=request.url.path,
            errors=exc.errors(),
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error": "validation_error", "detail": exc.errors()},
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """Catch-all handler that logs and hides internal error details.

        Args:
            request: The request that triggered the failure.
            exc: The unhandled exception.

        Returns:
            A generic ``500`` JSON response with no internal details leaked.
        """
        logger.error(
            "unhandled_exception",
            path=request.url.path,
            error=str(exc),
            exc_info=True,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "internal_server_error",
                "detail": "An unexpected error occurred.",
            },
        )


def _register_middleware(app: FastAPI) -> None:
    """Register CORS and request logging/metrics middleware.

    Args:
        app: The FastAPI application instance.
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_metrics_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Log each request and record Prometheus metrics.

        Args:
            request: The incoming HTTP request.
            call_next: The next ASGI handler in the chain.

        Returns:
            The downstream response, after metrics have been recorded.

        Raises:
            Exception: Re-raises any downstream error after recording metrics.
        """
        start = time.perf_counter()
        endpoint = request.url.path
        method = request.method

        try:
            response = await call_next(request)
        except Exception:
            duration = time.perf_counter() - start
            track_request(
                method,
                endpoint,
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                duration,
            )
            logger.error(
                "request_failed",
                method=method,
                endpoint=endpoint,
                duration=round(duration, 6),
                exc_info=True,
            )
            raise

        duration = time.perf_counter() - start
        track_request(method, endpoint, response.status_code, duration)
        logger.info(
            "request_completed",
            method=method,
            endpoint=endpoint,
            status=response.status_code,
            duration=round(duration, 6),
        )
        return response


def _register_routes(app: FastAPI) -> None:
    """Register operational routes: health, readiness, and metrics.

    Args:
        app: The FastAPI application instance.
    """

    @app.get("/health", tags=["ops"])
    async def health(request: Request) -> JSONResponse:
        """Liveness probe verifying DB and Redis connectivity.

        Args:
            request: The incoming request (used to reach app state).

        Returns:
            A JSON response with per-dependency check results. Returns ``503``
            when any dependency is unavailable.
        """
        checks: dict[str, str] = {"database": "unknown", "redis": "unknown"}
        healthy = True

        session_maker = getattr(request.app.state, "session_maker", None)
        if session_maker is not None:
            try:
                async with session_maker() as session:
                    await session.execute(text("SELECT 1"))
                checks["database"] = "ok"
            except Exception as exc:  # noqa: BLE001
                checks["database"] = "error"
                healthy = False
                logger.warning("health_db_failed", error=str(exc))
        else:
            checks["database"] = "not_initialised"
            healthy = False

        redis_client = getattr(request.app.state, "redis", None)
        if redis_client is not None:
            try:
                await redis_client.ping()
                checks["redis"] = "ok"
            except Exception as exc:  # noqa: BLE001
                checks["redis"] = "error"
                healthy = False
                logger.warning("health_redis_failed", error=str(exc))
        else:
            checks["redis"] = "not_initialised"
            healthy = False

        code = status.HTTP_200_OK if healthy else status.HTTP_503_SERVICE_UNAVAILABLE
        return JSONResponse(
            status_code=code,
            content={
                "status": "healthy" if healthy else "unhealthy",
                "version": settings.APP_VERSION,
                "checks": checks,
            },
        )

    @app.get("/ready", tags=["ops"])
    async def ready(request: Request) -> JSONResponse:
        """Readiness probe confirming required state is initialised.

        Args:
            request: The incoming request (used to reach app state).

        Returns:
            A JSON response indicating readiness; ``503`` when not ready.
        """
        ready_state = (
            getattr(request.app.state, "session_maker", None) is not None
            and getattr(request.app.state, "redis", None) is not None
        )
        code = status.HTTP_200_OK if ready_state else status.HTTP_503_SERVICE_UNAVAILABLE
        return JSONResponse(status_code=code, content={"ready": ready_state})

    @app.get("/metrics", tags=["ops"])
    async def metrics() -> Response:
        """Expose Prometheus metrics in the text exposition format.

        Returns:
            A response carrying the latest metric samples.
        """
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


def _include_routers(app: FastAPI) -> None:
    """Include feature routers from other parts of the project.

    The verify router from PART 1 is included when importable. Registration is
    guarded so the core app still boots if a part has not been installed yet.
    The register and challenge routers will be added in PART 4.

    Args:
        app: The FastAPI application instance.
    """
    try:
        from app.api.v1.verify import router as verify_router  # noqa: WPS433

        app.include_router(verify_router, prefix="/api/v1", tags=["verify"])
        logger.info("router_included", router="verify")
    except Exception as exc:  # noqa: BLE001
        logger.warning("router_include_failed", router="verify", error=str(exc))


def create_app() -> FastAPI:
    """Build and configure the FastAPI application.

    Returns:
        A fully configured :class:`FastAPI` instance with middleware,
        exception handlers, operational routes, and feature routers registered.
    """
    application = FastAPI(
        title="Tabiy ID Olympus Engine",
        description="Biometric verification system — v9.0.",
        version=settings.APP_VERSION,
        lifespan=lifespan,
    )

    _register_middleware(application)
    _register_exception_handlers(application)
    _register_routes(application)
    _include_routers(application)

    logger.info("app_created", version=settings.APP_VERSION, env=settings.APP_ENV)
    return application


app = create_app()
