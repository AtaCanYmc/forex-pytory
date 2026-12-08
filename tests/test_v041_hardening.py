import hashlib
import importlib.util
import json
from datetime import date
from pathlib import Path
from unittest.mock import patch

from forex_pytory.core.models import EconomicEvent

_SPEC = importlib.util.spec_from_file_location(
    "generate_web_data",
    Path(__file__).resolve().parent.parent / "scripts" / "generate_web_data.py",
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
generate_dataset = _MOD.generate_dataset


def test_outcomes_disabled_invalid_and_partial_success(tmp_path):
    disabled = generate_dataset(tmp_path / "d1", providers=[], demo=False)
    assert disabled["collection_outcome"] == "DISABLED"

    invalid = generate_dataset(
        tmp_path / "d2", providers=["nonexistent_provider"], demo=False
    )
    assert invalid["collection_outcome"] == "INVALID_CONFIGURATION"

    ok_scraper = type(
        "OK",
        (),
        {
            "get_url": staticmethod(lambda **kw: "https://ex"),
            "get_records": staticmethod(
                lambda url, timezone=None: [
                    EconomicEvent(
                        ID="1",
                        Time="06/01/2025 13:30",
                        Currency="USD",
                        Event="CPI",
                        Impact="high",
                    )
                ]
            ),
        },
    )()
    bad_scraper = type(
        "BAD",
        (),
        {
            "get_url": staticmethod(lambda **kw: "https://ex"),
            "get_records": staticmethod(
                lambda url, timezone=None: (_ for _ in ()).throw(RuntimeError("down"))
            ),
        },
    )()

    with patch.object(_MOD, "_SCRAPERS", {"forex": ok_scraper, "crypto": bad_scraper}):
        partial = generate_dataset(
            tmp_path / "d3",
            providers=["forex", "crypto"],
            target_date=date(2025, 1, 6),
        )
    assert partial["collection_outcome"] == "PARTIAL_SUCCESS"
    assert partial["record_count"] == 1


def test_manifest_checksum_and_generation_id_match_payload(tmp_path):
    manifest = generate_dataset(tmp_path, providers=[], demo=True)
    ds_file = tmp_path / manifest["dataset_path"]
    raw = ds_file.read_text(encoding="utf-8")
    assert (
        hashlib.sha256(raw.encode("utf-8")).hexdigest() == manifest["dataset_checksum"]
    )
    payload = json.loads(raw)
    assert payload["generation_id"] == manifest["generation_id"]
