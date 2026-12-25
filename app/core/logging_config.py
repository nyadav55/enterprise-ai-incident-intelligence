
import json
import logging
import os
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path


# --------------------------------------------------
# 1. Log directory configuration
# --------------------------------------------------

# Find the project root.
BASE_DIR = Path(__file__).resolve().parents[2]

# Store logs in the project root/logs directory.
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. Logging level configuration
# --------------------------------------------------

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# Convert environment variable into a logging level.
NUMERIC_LOG_LEVEL = getattr(logging, LOG_LEVEL, logging.INFO)


# --------------------------------------------------
# 3. Structured JSON formatter
# --------------------------------------------------

class JSONFormatter(logging.Formatter):
    """
    Convert log records into structured JSON.
    """

    def format(self, record):
        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Include HTTP request-specific fields.
        request_fields = [
            "request_id",
            "method",
            "path",
            "status_code",
            "duration_ms",
        ]

        # Include LLM execution and retry metrics.
        llm_fields = [
            "model",
            "duration_seconds",
            "total_duration_seconds",
            "prompt_tokens",
            "output_tokens",
            "attempt",
            "max_attempts",
        ]

        # Add optional fields only when supplied by the logger.
        for field in request_fields + llm_fields:
            if hasattr(record, field):
                log_data[field] = getattr(record, field)

        # Include exception details when available.
        if record.exc_info:
            log_data["exception"] = self.formatException(
                record.exc_info
            )

        return json.dumps(log_data, ensure_ascii=False)


# --------------------------------------------------
# 4. Logging initialization
# --------------------------------------------------

def configure_logging():
    """
    Configure application-wide logging.

    Features:
    - Console output
    - Rotating log file
    - Structured JSON format
    - Configurable log level
    - HTTP request and LLM execution metrics
    """

    root_logger = logging.getLogger()

    # Prevent duplicate handlers when configuration
    # is initialized more than once.
    if getattr(root_logger, "_eaiirp_configured", False):
        return

    root_logger.setLevel(NUMERIC_LOG_LEVEL)

    formatter = JSONFormatter()

    # Console handler.
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(NUMERIC_LOG_LEVEL)

    # Rotating file handler.
    file_handler = RotatingFileHandler(
        LOG_DIR / "eaiirp.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )

    file_handler.setFormatter(formatter)
    file_handler.setLevel(NUMERIC_LOG_LEVEL)

    # Register handlers.
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    # Mark logging as configured.
    root_logger._eaiirp_configured = True
