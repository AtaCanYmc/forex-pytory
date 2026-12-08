from datetime import datetime, timezone
from decimal import Decimal

from forex_pytory.core.export import export_events
from forex_pytory.core.history import HistoricalQueryEngine
from forex_pytory.core.indicators import IndicatorMetadata, IndicatorRegistry
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.surprise import compute_historical_surprise_stats


def test_indicator_registry_resolution_variants_and_ambiguity():
    reg = IndicatorRegistry()

    cpi_mom = reg.resolve("CPI m/m")
    assert cpi_mom.status == "resolved"
    assert cpi_mom.indicator_id == "CPI_MOM"

    cpi_yoy = reg.resolve("CPI y/y")
    assert cpi_yoy.status == "resolved"
    assert cpi_yoy.indicator_id == "CPI_YOY"

    core_cpi = reg.resolve("Core CPI m/m")
    assert core_cpi.status == "resolved"
    assert core_cpi.indicator_id == "CORE_CPI_MOM"

    assert reg.resolve("Unknown Indicator XYZ").status == "unresolved"

    # Ambiguous alias registration
    reg.register(
        IndicatorMetadata(
            id="CUSTOM_CPI",
            name="Custom CPI",
            category="inflation",
            frequency="monthly",
            aliases=["CPI m/m"],
        )
    )
    ambig = reg.resolve("CPI m/m")
    assert ambig.status == "ambiguous"
    assert "CPI_MOM" in ambig.candidates and "CUSTOM_CPI" in ambig.candidates


def test_historical_query_engine_revisions_and_point_in_time(tmp_path):
    db_path = tmp_path / "intel.sqlite"
    t1 = datetime(2025, 1, 6, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2025, 1, 6, 13, 35, tzinfo=timezone.utc)

    ev_pre = EconomicEvent(
        ID="10",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI m/m",
        Forecast="0.3%",
        Actual="n/a",
        Impact="high",
        FetchedAt=t1,
    )
    ev_post = EconomicEvent(
        ID="10",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI m/m",
        Forecast="0.3%",
        Actual="0.4%",
        Impact="high",
        FetchedAt=t2,
    )
    export_events([ev_pre], db_path)
    export_events([ev_post], db_path)

    engine = HistoricalQueryEngine(db_path)
    first = engine.get_first_release("forex|10")
    assert first is not None and first["actual"] == "n/a"

    revs = engine.get_revisions("forex|10")
    assert len(revs) == 2

    # Point-in-time before t2 must not see 0.4% (no look-ahead bias)
    pit_before = engine.query_events(
        currency="USD",
        indicator_id="CPI_MOM",
        as_of=datetime(2025, 1, 6, 12, 0, tzinfo=timezone.utc),
    )
    assert len(pit_before) == 1
    assert pit_before[0]["actual"] == "n/a"


def test_historical_surprise_stats_edge_cases():
    # Insufficient samples
    insuff = compute_historical_surprise_stats("0.4%", "0.3%", [("0.2%", "0.2%")])
    assert insuff.status == "insufficient_samples"

    # Zero variance
    zv = compute_historical_surprise_stats(
        "0.4%", "0.3%", [("0.2%", "0.2%"), ("0.3%", "0.3%")]
    )
    assert zv.status == "zero_variance"
    assert zv.std_dev == Decimal("0")

    # Normal distribution
    stats = compute_historical_surprise_stats(
        "0.5%",
        "0.3%",
        [("0.3%", "0.3%"), ("0.4%", "0.3%"), ("n/a", "0.3%")],
        higher_is_better=True,
    )
    assert stats.status == "ok"
    assert stats.sample_count == 2
    assert stats.missing_count == 1
    assert stats.z_score is not None and stats.z_score > 0
