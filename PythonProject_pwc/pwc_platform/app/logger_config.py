"""
logger_config.py
-----------------
Centralized logging configuration for the entire platform.

Every module in the project pulls its logger from `get_logger(__name__)`
so that:
  * All logs share one consistent format (timestamp, level, module, message).
  * DEBUG-level logs are always written to a rotating file (logs/debug.log)
    for full traceability, even when the console only shows INFO/WARNING.
  * The console handler level can be toggled via the DEBUG_MODE env var
    or the --debug CLI flag, without touching any other code.

Usage:
    from app.logger_config import get_logger
    logger = get_logger(__name__)
    logger.debug("Detailed diagnostic info")
    logger.info("Normal operational message")
    logger.warning("Something unexpected but recoverable")
    logger.error("An operation failed")
"""

import logging
import logging.handlers
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "debug.log"

# ---------------------------------------------------------------------------
# Global switches
# ---------------------------------------------------------------------------
# DEBUG_MODE controls what shows up on the CONSOLE.
# The log FILE always captures DEBUG and above, regardless of this setting,
# so nothing is ever lost -- you can always go inspect logs/debug.log.
DEBUG_MODE = os.environ.get("PWC_DEBUG", "true").lower() in ("1", "true", "yes")

_CONFIGURED = False


def _configure_root_logger() -> None:
    """Configure the root logger exactly once (idempotent)."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    root = logging.getLogger("pwc_platform")
    root.setLevel(logging.DEBUG)  # capture everything; handlers filter down
    root.propagate = False

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-35s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # --- Console handler ---------------------------------------------------
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG if DEBUG_MODE else logging.INFO)
    console_handler.setFormatter(fmt)
    root.addHandler(console_handler)

    # --- Rotating file handler (always DEBUG level) -------------------------
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    _CONFIGURED = True
    root.debug("Logger configured. DEBUG_MODE=%s | log file=%s", DEBUG_MODE, LOG_FILE)


def get_logger(name: str) -> logging.Logger:
    """
    Return a namespaced logger (e.g. 'pwc_platform.app.services.client_service')
    that inherits the shared console + rotating-file handlers.
    """
    _configure_root_logger()
    return logging.getLogger(f"pwc_platform.{name}")


def set_debug_mode(enabled: bool) -> None:
    """Toggle console verbosity at runtime (e.g. from a --debug CLI flag)."""
    global DEBUG_MODE
    DEBUG_MODE = enabled
    root = logging.getLogger("pwc_platform")
    for handler in root.handlers:
        if isinstance(handler, logging.StreamHandler) and not isinstance(
            handler, logging.handlers.RotatingFileHandler
        ):
            handler.setLevel(logging.DEBUG if enabled else logging.INFO)
    root.debug("Console debug mode set to %s", enabled)
