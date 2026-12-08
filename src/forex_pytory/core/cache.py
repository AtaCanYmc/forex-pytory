import hashlib
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .models import EconomicEvent


class TTLCache:
    """In-memory and optional disk-backed TTL cache for EconomicEvent lists."""

    def __init__(
        self, ttl_seconds: int = 300, cache_dir: Optional[Path] = None
    ) -> None:
        if ttl_seconds < 0:
            raise ValueError("ttl_seconds must be >= 0.")
        self.ttl_seconds = ttl_seconds
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._memory: Dict[str, Tuple[float, List[EconomicEvent]]] = {}

    @staticmethod
    def _key_hash(key: str) -> str:
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[List[EconomicEvent]]:
        """Return cached events if present and not expired, else None."""
        if self.ttl_seconds == 0:
            return None

        now = time.time()
        entry = self._memory.get(key)
        if entry is not None:
            expires_at, events = entry
            if now < expires_at:
                return events
            del self._memory[key]

        if self.cache_dir:
            disk_path = self.cache_dir / f"{self._key_hash(key)}.json"
            if disk_path.exists():
                try:
                    raw = json.loads(disk_path.read_text(encoding="utf-8"))
                    if now < raw["expires_at"]:
                        events = [EconomicEvent(**item) for item in raw["events"]]
                        self._memory[key] = (raw["expires_at"], events)
                        return events
                    disk_path.unlink(missing_ok=True)
                except Exception:
                    disk_path.unlink(missing_ok=True)
        return None

    def set(self, key: str, events: List[EconomicEvent]) -> None:
        """Store events in memory (and on disk if cache_dir is configured)."""
        if self.ttl_seconds == 0:
            return
        expires_at = time.time() + self.ttl_seconds
        self._memory[key] = (expires_at, events)
        if self.cache_dir:
            disk_path = self.cache_dir / f"{self._key_hash(key)}.json"
            payload = {
                "expires_at": expires_at,
                "events": [e.model_dump(by_alias=True) for e in events],
            }
            disk_path.write_text(json.dumps(payload), encoding="utf-8")
