import json
from unittest.mock import MagicMock, patch

import pytest

from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper import filter_events
from forex_pytory.core.webhook import dispatch_webhook, format_webhook_payload


def _sample_events():
    return [
        EconomicEvent(
            ID="1",
            Time="06/01/2025 13:30",
            Currency="USD",
            Event="Core CPI m/m",
            Impact="high",
            Forecast="0.3%",
            Previous="0.2%",
        ),
        EconomicEvent(
            ID="2",
            Time="06/01/2025 14:00",
            Currency="EUR",
            Event="German Retail Sales m/m",
            Impact="medium",
            Forecast="0.1%",
            Previous="-0.3%",
        ),
        EconomicEvent(
            ID="3",
            Time="06/01/2025 16:00",
            Currency="GBP",
            Event="MPC Member Speaks",
            Impact="low",
        ),
    ]


def test_filter_events_by_currency_impact_and_keyword():
    events = _sample_events()

    usd_only = filter_events(events, currencies=["usd"])
    assert [e.id for e in usd_only] == ["1"]

    high_med = filter_events(events, impacts=["high", "MEDIUM"])
    assert [e.id for e in high_med] == ["1", "2"]

    cpi_only = filter_events(events, keywords=["cpi"])
    assert [e.id for e in cpi_only] == ["1"]

    combined = filter_events(
        events, currencies=["USD", "EUR"], impacts=["medium"], keywords=["retail"]
    )
    assert [e.id for e in combined] == ["2"]


def test_format_webhook_payload_providers():
    events = _sample_events()[:1]

    generic = format_webhook_payload(events, provider="generic")
    assert isinstance(generic, list)
    assert generic[0]["Currency"] == "USD"

    slack = format_webhook_payload(events, provider="slack")
    assert "text" in slack and "Core CPI" in slack["text"]

    discord = format_webhook_payload(events, provider="discord")
    assert "content" in discord and "Core CPI" in discord["content"]

    telegram = format_webhook_payload(events, provider="telegram", chat_id="12345")
    assert telegram["chat_id"] == "12345"
    assert "Core CPI" in telegram["text"]

    with pytest.raises(ValueError, match="Unsupported webhook provider"):
        format_webhook_payload(events, provider="teams")


def test_dispatch_webhook_sends_post_and_validates_scheme():
    events = _sample_events()[:1]

    with pytest.raises(ValueError, match="Invalid webhook URL scheme"):
        dispatch_webhook("ftp://example.com/hook", events)

    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.__enter__.return_value = mock_resp

    mock_opener = MagicMock()
    mock_opener.open.return_value = mock_resp

    with (
        patch(
            "forex_pytory.core.webhook.urllib.request.build_opener",
            return_value=mock_opener,
        ),
        patch(
            "forex_pytory.core.webhook.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("93.184.216.34", 443))],
        ),
    ):
        status = dispatch_webhook(
            "https://hooks.slack.com/services/T00/B00/XXX",
            events,
            provider="slack",
        )

    assert status == 200
    req = mock_opener.open.call_args[0][0]
    body = json.loads(req.data.decode("utf-8"))
    assert "text" in body
