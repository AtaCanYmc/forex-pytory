import logging
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
import cloudscraper

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def _retry_delay(
    attempt: int,
    backoff_factor: float,
    retry_after: str | None,
    max_delay: float = 60.0,
) -> float:
    if retry_after:
        try:
            return min(max_delay, max(0.0, float(retry_after)))
        except ValueError:
            try:
                target_dt = parsedate_to_datetime(retry_after)
                if target_dt.tzinfo is None:
                    target_dt = target_dt.replace(tzinfo=timezone.utc)
                delta = (target_dt - datetime.now(timezone.utc)).total_seconds()
                return min(max_delay, max(0.0, delta))
            except (TypeError, ValueError):
                logger.debug("Ignoring malformed Retry-After header: %r", retry_after)
    base = backoff_factor * (2**attempt)
    jitter = random.uniform(0, base * 0.25)  # nosec B311
    return min(max_delay, base + jitter)


def get_page_html(
    url,
    timeout=10,
    max_retries: int = 3,
    backoff_factor: float = 0.5,
):
    """Fetch page HTML using cloudscraper with bounded retry, backoff, and jitter.

    Raises RuntimeError on network errors (keeps behaviour of previous scrapers).
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(
            f"Invalid URL scheme: {parsed.scheme!r}. Only HTTP and HTTPS are allowed."
        )

    scraper = cloudscraper.create_scraper()
    last_exc: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            resp = scraper.get(url, timeout=timeout)
            status = getattr(resp, "status_code", 200)
            if status in _RETRYABLE_STATUS_CODES and attempt < max_retries:
                headers = getattr(resp, "headers", {}) or {}
                delay = _retry_delay(
                    attempt, backoff_factor, headers.get("Retry-After")
                )
                time.sleep(delay)
                continue
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            last_exc = e
            resp_obj = getattr(e, "response", None)
            status_code = getattr(resp_obj, "status_code", None)
            # Do not retry permanent 4xx client errors (except 429)
            if (
                status_code is not None
                and 400 <= status_code < 500
                and status_code != 429
            ):
                break
            if attempt < max_retries:
                time.sleep(_retry_delay(attempt, backoff_factor, None))
                continue

    logger.exception("Failed to fetch page HTML")
    raise RuntimeError(f"Failed to get URL {url}: {last_exc}")
