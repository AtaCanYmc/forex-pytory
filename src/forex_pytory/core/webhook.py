import json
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


def dispatch_webhook(
    url: str,
    events: List[EconomicEvent],
    provider: str = "generic",
    chat_id: Optional[str] = None,
    timeout: int = 10,
) -> int:
    """Send economic events to an external webhook endpoint and return HTTP status."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(
            f"Invalid webhook URL scheme: {parsed.scheme!r}. Only HTTP and HTTPS are allowed."
        )

    payload = format_webhook_payload(events, provider=provider, chat_id=chat_id)
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "forex-pytory"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
        return int(resp.status)
