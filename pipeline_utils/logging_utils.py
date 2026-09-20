"""UTC logging and credential-safe diagnostics shared by pipeline entrypoints."""
from __future__ import annotations

import logging
import re
import time
import traceback
from urllib.parse import urlsplit

_URL = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s<>\"']+")
_SECRET = re.compile(
    r"(?i)(\b(?:api[_-]?key|api[_-]?token|access[_-]?token|token|password|passwd|secret|authorization)\b"
    r"[\"']?\s*[:=]\s*[\"']?)(?:bearer\s+)?[^\s,;\"'\]}]+"
)


def redact_url(url: str) -> str:
    """Expose proxy origin only; paths, queries and fragments may also be secrets."""
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        if not parsed.scheme or not host:
            return "<redacted-url>"
        if ":" in host:
            host = f"[{host}]"
        port = f":{parsed.port}" if parsed.port is not None else ""
        return f"{parsed.scheme}://{host}{port}"
    except (TypeError, ValueError):
        return "<redacted-url>"


def sanitize_log_text(value: object) -> str:
    """Remove URL credentials (including encoded query values) and secret fields."""
    text = _URL.sub(lambda match: redact_url(match.group()), str(value))
    return _SECRET.sub(r"\1<redacted>", text)


class UTCFormatter(logging.Formatter):
    """A literal Z suffix always refers to UTC, independent of host TZ."""
    converter = time.gmtime

    def format(self, record: logging.LogRecord) -> str:
        return sanitize_log_text(super().format(record))


class _SafeLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = sanitize_log_text(record.getMessage())
        record.args = ()
        if record.exc_info:
            record.exc_text = sanitize_log_text("".join(traceback.format_exception(*record.exc_info)))
            record.exc_info = None
        if record.stack_info:
            record.stack_info = sanitize_log_text(record.stack_info)
        return True


def configure_logging(name: str) -> logging.Logger:
    """Configure a CLI default without replacing an embedding application's handlers."""
    handler = logging.StreamHandler()
    handler.setFormatter(UTCFormatter("%(asctime)s [%(levelname)s] %(message)s", "%Y-%m-%dT%H:%M:%SZ"))
    logging.basicConfig(handlers=[handler], level=logging.INFO)
    logger = logging.getLogger(name)
    # A host application may have configured the root logger before importing
    # ingestion. basicConfig is then a no-op: repair explicitly UTC-labelled
    # formatters in place rather than leaving their literal Z on local time.
    for existing in [*logging.getLogger().handlers, *logger.handlers]:
        formatter = existing.formatter
        if formatter is not None and formatter.datefmt and "Z" in formatter.datefmt.replace("%Z", ""):
            formatter.converter = time.gmtime
    if not any(isinstance(item, _SafeLogFilter) for item in logger.filters):
        logger.addFilter(_SafeLogFilter())
    return logger
