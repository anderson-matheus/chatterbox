"""Centralised logging setup (stdlib ``logging``, no extra dependencies).

``configure_logging`` is called once from the app factory. It installs a single
console handler on the root logger and aligns uvicorn's own loggers with it so
the output isn't a mix of formats. Set ``LOG_LEVEL`` in the environment to tune
verbosity (default ``INFO``).
"""

from __future__ import annotations

import logging
import os
from logging.config import dictConfig

_LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def configure_logging() -> None:
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {"default": {"format": _FORMAT}},
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                    "stream": "ext://sys.stdout",
                }
            },
            "root": {"handlers": ["console"], "level": _LOG_LEVEL},
            "loggers": {
                # Let uvicorn's records flow through the root handler instead of
                # its own, so every line shares one format. propagate=True +
                # empty handlers avoids duplicate output.
                "uvicorn": {"handlers": [], "level": _LOG_LEVEL, "propagate": True},
                "uvicorn.error": {"handlers": [], "level": _LOG_LEVEL, "propagate": True},
                "uvicorn.access": {"handlers": [], "level": _LOG_LEVEL, "propagate": True},
                "chatterbox": {"level": _LOG_LEVEL, "propagate": True},
            },
        }
    )
    logging.getLogger("chatterbox").info("Logging configured (level=%s)", _LOG_LEVEL)
