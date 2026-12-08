import json
from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from forex_pytory.core.backfill import run_backfill
from forex_pytory.core.export import export_events
from forex_pytory.core.history import HistoricalQueryEngine
from forex_pytory.core.indicators import IndicatorRegistry
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.surprise import (
    compute_historical_surprise_stats,
    compute_surprise,
)
from forex_pytory.core.webhook import format_webhook_payload


def test_out_of_order_chronological_ordering_and_aba_transitions(tmp_path):
    db_path = tmp_path / "chrono.sqlite"
    t10 = datetime(2025, 1, 6, 10, 0, tzinfo=timezone.utc)
    t11 = datetime(2025, 1, 6, 11, 0, tzinfo=timezone.utc)
    t12 = datetime(2025, 1, 6, 12, 0, tzinfo=timezone.utc)

    # Insert 12:00 first, then 10:00 out-of-order
    ev_12 = EconomicEvent(
        ID="1",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Actual="3.4%",
        FetchedAt=t12,
    )
    ev_10 = EconomicEvent(
        ID="1",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Actual="3.2%",
        FetchedAt=t10,
    )
    export_events([ev_12], db_path)
    export_events([ev_10], db_path)

    engine = HistoricalQueryEngine(db_path)
    as_of_13 = engine.get_event_as_of(
        "forex|1", datetime(2025, 1, 6, 13, 0, tzinfo=timezone.utc)
    )
    assert as_of_13 is not None
    assert as_of_13["actual"] == "3.4%"

    # A -> B -> A transition
    ev_11_b = EconomicEvent(
        ID="2",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Actual="3.5%",
        FetchedAt=t11,
    )
    ev_12_a = EconomicEvent(
        ID="2",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Actual="3.2%",
        FetchedAt=t12,
    )
    ev_10_a = EconomicEvent(
        ID="2",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Actual="3.2%",
        FetchedAt=t10,
    )
    export_events([ev_10_a], db_path)
    export_events([ev_11_b], db_path)
    export_events([ev_12_a], db_path)
    assert len(engine.get_revisions("forex|2")) == 3


def test_point_in_time_no_future_currency_or_title_leakage(tmp_path):
    db_path = tmp_path / "leak.sqlite"
    t1 = datetime(2025, 1, 6, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2025, 1, 6, 14, 0, tzinfo=timezone.utc)

    ev_old = EconomicEvent(
        ID="55",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="Old Title",
        Actual="1.0%",
        FetchedAt=t1,
    )
    ev_new = EconomicEvent(
        ID="55",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="EUR",
        Event="New Title",
        Actual="2.0%",
        FetchedAt=t2,
    )
    export_events([ev_old], db_path)
    export_events([ev_new], db_path)

    engine = HistoricalQueryEngine(db_path)
    assert engine.get_original_release("forex|55") is None

    pit = engine.query_events(
        currency="USD", as_of=datetime(2025, 1, 6, 12, 0, tzinfo=timezone.utc)
    )
    assert len(pit) == 1
    assert pit[0]["currency"] == "USD"
    assert pit[0]["event"] == "Old Title"
    assert pit[0]["actual"] == "1.0%"


def test_distinct_indicator_series_not_conflated():
    reg = IndicatorRegistry()
    assert reg.resolve("PPI m/m").indicator_id == "PPI_MOM"
    assert reg.resolve("Core PPI m/m").indicator_id == "CORE_PPI_MOM"
    assert reg.resolve("Retail Sales m/m").indicator_id == "RETAIL_SALES_MOM"
    assert reg.resolve("Core Retail Sales m/m").indicator_id == "CORE_RETAIL_SALES_MOM"
    assert reg.resolve("ISM Manufacturing PMI").indicator_id == "ISM_MANUFACTURING_PMI"
    assert (
        reg.resolve("Flash Manufacturing PMI").indicator_id == "FLASH_MANUFACTURING_PMI"
    )
    assert reg.resolve("Services PMI").indicator_id == "SERVICES_PMI"


def test_surprise_scale_normalization_1000k_equals_1m():
    res = compute_surprise("1000K", "1M", higher_is_better=True)
    assert res.status == "ok"
    assert res.absolute == Decimal("0")
    assert res.relative == Decimal("0")
    assert res.directional == "neutral"


def test_backfill_resume_after_first_date_failure_with_null_checkpoint(tmp_path):
    db_path = tmp_path / "first_fail.sqlite"
    mock_scraper = MagicMock()
    mock_scraper.get_url.return_value = "https://ex/day"
    mock_scraper.get_records.side_effect = [
        RuntimeError("first day failed"),
        [EconomicEvent(ID="1", Time="06/01/2025 13:30", Currency="USD", Event="CPI")],
    ]

    with pytest.raises(RuntimeError, match="first day failed"):
        run_backfill(
            mock_scraper,
            source="forex",
            start_date=date(2025, 1, 6),
            end_date=date(2025, 1, 6),
            db_path=db_path,
            delay=0,
        )

    res = run_backfill(
        mock_scraper,
        source="forex",
        start_date=date(2025, 1, 6),
        end_date=date(2025, 1, 6),
        db_path=db_path,
        delay=0,
    )
    assert res["status"] == "completed"
    assert res["processed"] == 1


def test_webhook_generic_payload_serializes_datetimes():
    ev = EconomicEvent(
        ID="1",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        ScheduledAt=datetime(2025, 1, 6, 13, 30, tzinfo=timezone.utc),
        FetchedAt=datetime(2025, 1, 6, 13, 31, tzinfo=timezone.utc),
    )
    payload = format_webhook_payload([ev], provider="generic")
    dumped = json.dumps(payload)
    assert "2025-01-06T13:30:00" in dumped


def test_historical_surprise_exact_numerical_calculations():
    # Historical surprises: [0.1, 0.2, 0.3] -> mean = 0.2, sample std_dev = 0.1
    # Current surprise: 0.4 - 0.1 = 0.3 -> z_score = (0.3 - 0.2) / 0.1 = 1.0, percentile = 100.0
    stats = compute_historical_surprise_stats(
        "0.4%",
        "0.1%",
        [("0.2%", "0.1%"), ("0.3%", "0.1%"), ("0.4%", "0.1%")],
        higher_is_better=True,
    )
    assert stats.status == "ok"
    assert stats.mean == Decimal("0.2")
    assert stats.std_dev == Decimal("0.1")
    assert stats.z_score == Decimal("1")
    assert stats.percentile == Decimal("100")
