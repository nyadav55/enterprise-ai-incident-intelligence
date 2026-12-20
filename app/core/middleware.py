
import logging
import time
import uuid

from fastapi import Request

logger = logging.getLogger("eaiirp")


async def request_logging_middleware(request: Request, call_next):
    # Generate a unique ID for each HTTP request.
    request_id = str(uuid.uuid4())

    # Record request start time.
    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        # Calculate processing duration.
        duration_ms = round(
            (time.perf_counter() - start_time) * 1000, 2
        )

        # Attach request ID to the response.
        response.headers["X-Request-ID"] = request_id

        # Log structured request information.
        logger.info(
            "HTTP request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )

        return response

    except Exception:
        logger.exception(
            "HTTP request failed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
            },
        )
        raise
