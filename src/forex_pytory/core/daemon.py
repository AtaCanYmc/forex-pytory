import asyncio
from datetime import date
from typing import Dict, List, Optional, Tuple

from .models import EconomicEvent
from .scraper.async_client import AsyncCalendarClient
from .webhook import dispatch_webhook


def _event_key(event: EconomicEvent) -> Tuple[str, str, str]:
    if event.id:
        return (event.id, "", "")
    return (event.time or "", event.currency or "", event.event or "")


def detect_event_diffs(
    previous: List[EconomicEvent], current: List[EconomicEvent]
) -> List[EconomicEvent]:
    """Return events with newly released Actual values or revised Previous figures."""
    prev_map: Dict[Tuple[str, str, str], EconomicEvent] = {
        _event_key(ev): ev for ev in previous
    }
    diffs: List[EconomicEvent] = []
    for ev in current:
        old = prev_map.get(_event_key(ev))
        if old is None:
            continue
        actual_changed = (ev.actual or "") != (old.actual or "") and bool(
            ev.actual and ev.actual.lower() != "n/a"
        )
        previous_revised = (ev.previous or "") != (old.previous or "") and bool(
            ev.previous and ev.previous.lower() != "n/a"
        )
        if actual_changed or previous_revised:
            diffs.append(ev)
    return diffs


async def poll_and_notify(
    source: str = "forex",
    target_date: Optional[date] = None,
    timezone: Optional[str] = None,
    currencies: Optional[List[str]] = None,
    impacts: Optional[List[str]] = None,
    keywords: Optional[List[str]] = None,
    webhook_url: Optional[str] = None,
    webhook_provider: str = "generic",
    telegram_chat_id: Optional[str] = None,
    interval_seconds: float = 60.0,
    max_iterations: Optional[int] = None,
    client: Optional[AsyncCalendarClient] = None,
) -> List[EconomicEvent]:
    """Poll calendar events on an interval and dispatch webhook alerts on diffs."""
    active_client = client or AsyncCalendarClient()
    baseline: Optional[List[EconomicEvent]] = None
    all_diffs: List[EconomicEvent] = []
    iteration = 0

    while max_iterations is None or iteration < max_iterations:
        current = await active_client.get_records(
            source=source,
            target_date=target_date,
            timezone=timezone,
            currencies=currencies,
            impacts=impacts,
            keywords=keywords,
        )
        if baseline is not None:
            diffs = detect_event_diffs(baseline, current)
            if diffs:
                all_diffs.extend(diffs)
                if webhook_url:
                    dispatch_webhook(
                        webhook_url,
                        diffs,
                        provider=webhook_provider,
                        chat_id=telegram_chat_id,
                    )
        baseline = current
        iteration += 1
        if max_iterations is None or iteration < max_iterations:
            await asyncio.sleep(interval_seconds)

    return all_diffs
