import importlib.util
import json
from datetime import date
from pathlib import Path
from unittest.mock import patch

_SPEC = importlib.util.spec_from_file_location(
    "generate_web_data",
    Path(__file__).resolve().parent.parent / "scripts" / "generate_web_data.py",
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
SCHEMA_VERSION = _MOD.SCHEMA_VERSION
generate_dataset = _MOD.generate_dataset


def test_generate_demo_dataset_and_schema(tmp_path):
    manifest = generate_dataset(tmp_path, providers=[], demo=True)
    assert manifest["schema_version"] == SCHEMA_VERSION
    assert manifest["dataset_type"] == "demonstration"
    assert manifest["record_count"] == 2
    assert manifest["stale"] is False

    cal = json.loads(
        (tmp_path / "calendar" / "latest.json").read_text(encoding="utf-8")
    )
    assert len(cal["records"]) == 2
    assert cal["records"][0]["indicator_id"] == "CORE_CPI_MOM"
    assert cal["records"][0]["surprise_absolute"] == "0.1"


def test_generate_dataset_preserves_last_known_good_on_failure(tmp_path):
    generate_dataset(tmp_path, providers=[], demo=True)

    with patch.object(
        _MOD,
        "_SCRAPERS",
        {
            "forex": type(
                "S",
                (),
                {
                    "get_url": staticmethod(lambda **kw: "https://ex"),
                    "get_records": staticmethod(
                        lambda url, timezone=None: (_ for _ in ()).throw(
                            RuntimeError("down")
                        )
                    ),
                },
            )()
        },
    ):
        manifest = generate_dataset(
            tmp_path, providers=["forex"], target_date=date(2025, 1, 6), demo=False
        )

    assert manifest["stale"] is True
    assert manifest["record_count"] == 2
    assert manifest["provider_status"]["forex"] == "error: RuntimeError"
    cal = json.loads(
        (tmp_path / "calendar" / "latest.json").read_text(encoding="utf-8")
    )
    assert len(cal["records"]) == 2
