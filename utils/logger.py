"""Logging configuration and setup."""
import logging
import sys
from pathlib import Path

from config.constants import LOG_FORMAT, LOG_FILE, LOG_LEVEL


def get_logger(name: str) -> logging.Logger:
    """Get or create a logger with consistent formatting."""
    logger = logging.getLogger(name)

    # Only configure if not already configured
    if not logger.handlers:
        logger.setLevel(getattr(logging, LOG_LEVEL))

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, LOG_LEVEL))
        console_formatter = logging.Formatter(LOG_FORMAT)
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

        # File handler
        log_file_path = Path(__file__).parent.parent / LOG_FILE
        try:
            file_handler = logging.FileHandler(log_file_path)
            file_handler.setLevel(getattr(logging, LOG_LEVEL))
            file_formatter = logging.Formatter(LOG_FORMAT)
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)
        except IOError:
            # If file handler fails, log it but continue
            logger.warning(f"Could not create file handler for {log_file_path}")

    return logger


def setup_logging():
    """Setup root logger configuration."""
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, LOG_LEVEL))

    # Suppress verbose logging from external libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("anthropic").setLevel(logging.WARNING)
