"""Configure logging for console commands. Library callers configure their own."""

import logging
import os
import sys


class ConsoleFormatter(logging.Formatter):
    """Highlight severity labels in streams that support ANSI color."""

    _COLORS = {
        logging.DEBUG: "\033[36m",
        logging.INFO: "\033[32m",
        logging.WARNING: "\033[33m",
        logging.ERROR: "\033[31m",
        logging.CRITICAL: "\033[1;31m",
    }
    _RESET = "\033[0m"

    def __init__(self, *, color: bool = False) -> None:
        super().__init__("%(levelname)s %(name)s: %(message)s")
        self.color = color

    def format(self, record: logging.LogRecord) -> str:
        message = super().format(record)
        ansi = self._COLORS.get(record.levelno)
        if self.color and ansi:
            return f"{ansi}{record.levelname}{self._RESET}{message[len(record.levelname) :]}"
        return message


def configure_console_logging(level: str, color: str) -> None:
    """Send command diagnostics to stderr so stdout remains available for MCP."""
    use_color = color == "always" or (
        color == "auto" and sys.stderr.isatty() and not os.environ.get("NO_COLOR")
    )
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(ConsoleFormatter(color=use_color))
    logger = logging.getLogger("docindex_mcp")
    logger.handlers[:] = [handler]
    logger.setLevel(level)
    logger.propagate = False
