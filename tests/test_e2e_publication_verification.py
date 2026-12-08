import contextlib
import importlib.util
import json
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

from forex_pytory.core.export import export_events
from forex_pytory.core.history import HistoricalQueryEngine
from forex_pytory.core.models import EconomicEvent

_SPEC = importlib.util.spec_from_file_location(
    "generate_web_data",
    Path(__file__).resolve().parent.parent / "scripts" / "generate_web_data.py",
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
generate_dataset = _MOD.generate_dataset


def test_late_observation_t1_a_t3_b_t2_b_query_at_t2_returns_b(tmp_path):
    db_path = tmp_path / "late_b.sqlite"
    t1 = datetime(2025, 1, 6, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2025, 1, 6, 11, 0, tzinfo=timezone.utc)
    t3 = datetime(2025, 1, 6, 12, 0, tzinfo=timezone.utc)

    ev_t1 = EconomicEvent(
        ID="77",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Actual="A",
        FetchedAt=t1,
    )
    ev_t3 = EconomicEvent(
        ID="77",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Actual="B",
        FetchedAt=t3,
    )
    ev_t2 = EconomicEvent(
        ID="77",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Actual="B",
        FetchedAt=t2,
    )

    export_events([ev_t1], db_path)
    export_events([ev_t3], db_path)
    export_events([ev_t2], db_path)

    engine = HistoricalQueryEngine(db_path)
    at_t2 = engine.get_event_as_of("forex|77", t2)
    assert at_t2 is not None
    assert at_t2["actual"] == "B"


def test_web_and_sqlite_event_key_parity_without_provider_id(tmp_path):
    db_path = tmp_path / "parity.sqlite"
    ev_no_id = EconomicEvent(
        ID=None,
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="Unnamed Release",
        Actual="1.0%",
    )
    with patch.object(
        _MOD,
        "_SCRAPERS",
        {
            "forex": type(
                "S",
                (),
                {
                    "get_url": staticmethod(lambda **kw: "https://ex"),
                    "get_records": staticmethod(lambda url, timezone=None: [ev_no_id]),
                },
            )()
        },
    ):
        manifest = generate_dataset(
            tmp_path / "web",
            providers=["forex"],
            target_date=date(2025, 1, 6),
            db_path=db_path,
        )

    web_payload = json.loads(
        (tmp_path / "web" / manifest["dataset_path"]).read_text(encoding="utf-8")
    )
    web_key = web_payload["records"][0]["event_key"]

    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        sql_key = conn.execute("SELECT event_key FROM economic_events").fetchone()[0]

    assert web_key == sql_key
    assert web_key is not None
