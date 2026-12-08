import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import tempfile
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from forex_pytory.core.export import _compute_event_key, export_events
from forex_pytory.core.indicators import IndicatorRegistry
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper import (
    crypto_craft_scraper,
    energy_exch_scraper,
    forex_factory_scraper,
    metals_mine_scraper,
)
from forex_pytory.core.surprise import compute_surprise

_SCRAPERS = {
    "forex": forex_factory_scraper,
    "crypto": crypto_craft_scraper,
    "energy": energy_exch_scraper,
    "metals": metals_mine_scraper,
}

SCHEMA_VERSION = "1.0.0"


def _atomic_write_json(path: Path, payload: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2)
    checksum = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(serialized)
        os.replace(tmp_name, path)
    except Exception:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return checksum


def _normalize_record(
    ev: EconomicEvent, source: str, registry: IndicatorRegistry, observed_at: str
) -> Dict[str, Any]:
    res = registry.resolve(ev.event or "", currency=ev.currency, source=source)
    higher_is_better: Optional[bool] = None
    if res.metadata and res.metadata.interpretation == "higher_positive":
        higher_is_better = True
    elif res.metadata and res.metadata.interpretation == "lower_positive":
        higher_is_better = False
    surprise = compute_surprise(
        ev.actual, ev.forecast, higher_is_better=higher_is_better
    )
    return {
        "event_key": _compute_event_key(
            {
                "ID": ev.id,
                "Time": ev.time,
                "Currency": ev.currency,
                "Event": ev.event,
            },
            source=source,
        ),
        "provider": source,
        "currency": ev.currency,
        "event": ev.event,
        "scheduled_time": ev.time,
        "observed_at": observed_at,
        "impact": ev.impact,
        "actual": ev.actual,
        "forecast": ev.forecast,
        "previous": ev.previous,
        "indicator_id": res.indicator_id,
        "resolution_status": res.status,
        "surprise_absolute": (
            str(surprise.absolute) if surprise.absolute is not None else None
        ),
        "surprise_directional": surprise.directional,
    }


@contextlib.contextmanager
def _process_lock(lock_path: Optional[Path]) -> Iterator[None]:
    if lock_path is None:
        yield
        return
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+", encoding="utf-8") as fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError(f"Collector lock already held: {lock_path}") from exc
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def _prune_old_generations(
    calendar_dir: Path, keep: int, active_filename: Optional[str] = None
) -> None:
    files = sorted(
        calendar_dir.glob("events-*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old in files[keep:]:
        if active_filename and old.name == active_filename:
            continue
        old.unlink(missing_ok=True)


def generate_dataset(
    output_dir: Path,
    providers: List[str],
    target_date: Optional[date] = None,
    demo: bool = False,
    db_path: Optional[Path] = None,
    keep_generations: int = 5,
    lock_file: Optional[Path] = None,
) -> Dict[str, Any]:
    """Generate versioned static JSON datasets with full-lifecycle locking."""
    effective_lock = lock_file or (
        db_path.with_suffix(".lock") if db_path is not None else None
    )
    with _process_lock(effective_lock):
        now_iso = datetime.now(timezone.utc).isoformat()
        dt = target_date or date.today()
        registry = IndicatorRegistry()
        calendar_path = output_dir / "calendar" / "latest.json"
        manifest_path = output_dir / "manifest.json"

        records: List[Dict[str, Any]] = []
        provider_status: Dict[str, str] = {}

        if demo:
            demo_events = [
                EconomicEvent(
                    ID="demo-1",
                    Time="2025-01-06 13:30",
                    Currency="USD",
                    Event="Core CPI m/m",
                    Impact="high",
                    Actual="0.4%",
                    Forecast="0.3%",
                    Previous="0.2%",
                ),
                EconomicEvent(
                    ID="demo-2",
                    Time="2025-01-06 15:00",
                    Currency="USD",
                    Event="ISM Manufacturing PMI",
                    Impact="high",
                    Actual="49.3",
                    Forecast="48.4",
                    Previous="48.4",
                ),
            ]
            for ev in demo_events:
                records.append(_normalize_record(ev, "forex", registry, now_iso))
            provider_status["demo"] = "ok"
            outcome = "SUCCESS"
        elif not providers:
            outcome = "DISABLED"
        else:
            unknown = [p for p in providers if p not in _SCRAPERS]
            if len(unknown) == len(providers):
                for p in unknown:
                    provider_status[p] = "unknown_provider"
                outcome = "INVALID_CONFIGURATION"
            else:
                for prov in providers:
                    scraper = _SCRAPERS.get(prov)
                    if scraper is None:
                        provider_status[prov] = "unknown_provider"
                        continue
                    try:
                        url = scraper.get_url(
                            day=dt.day, month=dt.month, year=dt.year, timeline="day"
                        )
                        fetched = scraper.get_records(url, timezone="UTC")
                        for ev in fetched:
                            if ev.source is None:
                                ev.source = prov
                            records.append(
                                _normalize_record(ev, prov, registry, now_iso)
                            )
                        if db_path and fetched:
                            export_events(fetched, db_path, fmt="sqlite")
                        provider_status[prov] = "ok"
                    except Exception as exc:
                        provider_status[prov] = f"error: {type(exc).__name__}"

                ok_count = sum(1 for s in provider_status.values() if s == "ok")
                if ok_count == len(providers):
                    outcome = "SUCCESS"
                elif ok_count > 0:
                    outcome = "PARTIAL_SUCCESS"
                else:
                    outcome = "FAILED"

        if outcome in ("FAILED", "INVALID_CONFIGURATION") and manifest_path.exists():
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest = {
                "schema_version": SCHEMA_VERSION,
                "generation_id": existing.get("generation_id"),
                "generated_at": now_iso,
                "last_attempted_collection": now_iso,
                "last_successful_collection": existing.get(
                    "last_successful_collection"
                ),
                "dataset_type": existing.get("dataset_type", "published"),
                "collection_outcome": outcome,
                "provider_status": provider_status,
                "record_count": existing.get("record_count", 0),
                "stale": True,
                "dataset_path": existing.get("dataset_path", "calendar/latest.json"),
                "dataset_checksum": existing.get("dataset_checksum"),
            }
            _atomic_write_json(manifest_path, manifest)
            return manifest

        gen_id = uuid.uuid4().hex[:12]
        gen_rel_path = f"calendar/events-{gen_id}.json"
        dataset_payload = {
            "schema_version": SCHEMA_VERSION,
            "generation_id": gen_id,
            "records": records,
        }
        checksum = _atomic_write_json(output_dir / gen_rel_path, dataset_payload)
        _atomic_write_json(calendar_path, dataset_payload)
        _prune_old_generations(
            output_dir / "calendar",
            keep=keep_generations,
            active_filename=f"events-{gen_id}.json",
        )
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "generation_id": gen_id,
            "generated_at": now_iso,
            "last_attempted_collection": now_iso,
            "last_successful_collection": now_iso if outcome != "DISABLED" else None,
            "dataset_type": "demonstration" if demo else "published",
            "collection_outcome": outcome,
            "provider_status": provider_status,
            "record_count": len(records),
            "stale": False,
            "dataset_path": gen_rel_path,
            "dataset_checksum": checksum,
        }
        _atomic_write_json(manifest_path, manifest)
        return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate static web datasets.")
    parser.add_argument("--output-dir", type=Path, default=Path("site/data"))
    parser.add_argument("--db-path", type=Path, default=None)
    parser.add_argument("--lock-file", type=Path, default=None)
    parser.add_argument("--providers", type=str, default="")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    provs = [p.strip() for p in args.providers.split(",") if p.strip()]
    manifest = generate_dataset(
        args.output_dir,
        providers=provs,
        demo=args.demo,
        db_path=args.db_path,
        lock_file=args.lock_file,
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
