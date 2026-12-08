import ipaddress
import json
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from .models import EconomicEvent


def _format_event_lines(events: List[EconomicEvent]) -> str:
    lines = []
    for ev in events:
        impact = (ev.impact or "n/a").upper()
        lines.append(
            f"• [{ev.time or 'n/a'}] {ev.currency or 'n/a'} | {ev.event or 'n/a'} "
            f"(Impact: {impact}, Forecast: {ev.forecast or 'n/a'}, Previous: {ev.previous or 'n/a'})"
        )
    return "\n".join(lines)


def format_webhook_payload(
    events: List[EconomicEvent],
    provider: str = "generic",
    chat_id: Optional[str] = None,
) -> Any:
    """Build a provider-specific JSON-serializable payload for economic events."""
    prov = provider.strip().lower()
    if prov == "generic":
        return [e.model_dump(by_alias=True) for e in events]

    summary = (
        f"Economic Calendar Alert ({len(events)} events):\n"
        + _format_event_lines(events)
    )
    if prov == "slack":
        return {"text": summary}
    if prov == "discord":
        return {"content": summary[:2000]}
    if prov == "telegram":
        payload: Dict[str, Any] = {"text": summary}
        if chat_id:
            payload["chat_id"] = chat_id
        return payload

    raise ValueError(
        f"Unsupported webhook provider {provider!r}. Expected: generic, slack, discord, telegram."
    )


def _validate_webhook_url(url: str, allow_private: bool = False) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(
            f"Invalid webhook URL scheme: {parsed.scheme!r}. Only HTTP and HTTPS are allowed."
        )
    if not allow_private and parsed.hostname:
        host = parsed.hostname.lower()
        if host in ("localhost", "127.0.0.1", "::1"):
            raise ValueError(f"Blocked private/loopback webhook host: {host!r}")
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise ValueError(f"Blocked private/internal webhook IP: {host!r}")
        except ValueError as exc:
            if "Blocked private" in str(exc):
                raise


def dispatch_webhook(
    url: str,
    events: List[EconomicEvent],
    provider: str = "generic",
    chat_id: Optional[str] = None,
    timeout: int = 10,
    max_retries: int = 2,
    backoff_factor: float = 0.5,
    allow_private: bool = False,
) -> int:
    """Send economic events to an external webhook endpoint with SSRF protection and retry."""
    _validate_webhook_url(url, allow_private=allow_private)

    payload = format_webhook_payload(events, provider=provider, chat_id=chat_id)
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "forex-pytory"},
        method="POST",
    )
    last_exc: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
                return int(resp.status)
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code not in (429, 500, 502, 503, 504) or attempt >= max_retries:
                raise
        except urllib.error.URLError as exc:
            last_exc = exc
            if attempt >= max_retries:
                raise
        time.sleep(backoff_factor * (2**attempt))

    raise RuntimeError(f"Webhook delivery failed: {last_exc}")
