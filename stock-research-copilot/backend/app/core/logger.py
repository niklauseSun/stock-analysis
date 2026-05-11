import logging
import sys


def setup_logging(log_level: str) -> None:
    """Configure application logging.

    Keep logging centralized so future request IDs, JSON formatting, or log
    shipping can be added without touching application code.
    """

    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        stream=sys.stdout,
        force=True,
    )


def get_logger(name: str) -> logging.Logger:
    """Return a named logger for application modules."""

    return logging.getLogger(name)
