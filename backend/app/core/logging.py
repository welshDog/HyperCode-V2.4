import logging
import re
import sys

try:
    from pythonjsonlogger import jsonlogger as _jsonlogger
    _HAS_JSON_LOGGER = True
except ImportError:
    _HAS_JSON_LOGGER = False


# Everything a terminal or log viewer may treat as a new line or a command: control characters and Unicode line ends.
_UNSAFE = re.compile(r"[\x00-\x08\x0a-\x1f\x7f-\x9f\u2028\u2029]")


class OneLineFormatter(logging.Formatter):
    """Plain-text logs where each entry starts on a line of its own.

    Text from a request can end up in a message. A line break in it would let someone write a fake log entry, so
    line breaks are shown as ``\\n`` instead. Tracebacks keep their lines, each marked with ``  | ``.
    """

    def formatMessage(self, record: logging.LogRecord) -> str:
        return _UNSAFE.sub(lambda m: m[0].encode("unicode_escape").decode(), super().formatMessage(record))

    def format(self, record: logging.LogRecord) -> str:
        entry, *details = super().format(record).splitlines() or [""]
        return "\n".join([entry, *(f"  | {_UNSAFE.sub('', line)}" for line in details)])


def setup_logging(log_level: str = "INFO") -> None:
    """Configure structured JSON logging for all services.
    Falls back to plain text if python-json-logger is not installed."""
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    if _HAS_JSON_LOGGER:
        formatter = _jsonlogger.JsonFormatter(
            fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    else:
        formatter = OneLineFormatter(
            fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    handler.setFormatter(formatter)

    # Remove default handlers, add ours
    logger.handlers.clear()
    logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Get a named structured logger."""
    return logging.getLogger(name)
