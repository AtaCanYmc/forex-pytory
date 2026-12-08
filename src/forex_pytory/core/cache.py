import hashlib
import json
import os
import tempfile
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .models import EconomicEvent


class TTLCache:
    """Thread-safe LRU in-memory and atomic disk-backed TTL cache."""

    def __init__(
        self,
        ttl_seconds: int = 300,
        cache_dir: Optional[Path] = None,
        max_size: int = 256,
    ) -> None:
        if ttl_seconds < 0:
            raise ValueError("ttl_seconds must be >= 0.")
        if max_size < 1:
            raise ValueError("max_size must be >= 1.")
        self.ttl_seconds = ttl_seconds
        self.max_size = max_size
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._memory: OrderedDict[str, Tuple[float, List[EconomicEvent]]] = (
            OrderedDict()
        )
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._expired = 0

    @staticmethod
    def _key_hash(key: str) -> str:
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[List[EconomicEvent]]:
        """Return cached events if present and not expired, else None."""
        if self.ttl_seconds == 0:
            with self._lock:
                self._misses += 1
            return None

        now = time.time()
        with self._lock:
            entry = self._memory.get(key)
            if entry is not None:
                expires_at, events = entry
                if now < expires_at:
                    self._memory.move_to_end(key)
                    self._hits += 1
                    return events
                del self._memory[key]
                self._expired += 1

        if self.cache_dir:
            disk_path = self.cache_dir / f"{self._key_hash(key)}.json"
            if disk_path.exists():
                try:
                    raw = json.loads(disk_path.read_text(encoding="utf-8"))
                    if now < raw["expires_at"]:
                        events = [EconomicEvent(**item) for item in raw["events"]]
                        with self._lock:
                            self._put_memory(key, raw["expires_at"], events)
                            self._hits += 1
                        return events
                    disk_path.unlink(missing_ok=True)
                    with self._lock:
                        self._expired += 1
                except Exception:
                    disk_path.unlink(missing_ok=True)

        with self._lock:
            self._misses += 1
        return None

    def _put_memory(
        self, key: str, expires_at: float, events: List[EconomicEvent]
    ) -> None:
        if key in self._memory:
            self._memory.move_to_end(key)
        self._memory[key] = (expires_at, events)
        while len(self._memory) > self.max_size:
            self._memory.popitem(last=False)
            self._evictions += 1

    def set(self, key: str, events: List[EconomicEvent]) -> None:
        """Store events in memory (and atomically on disk if cache_dir is configured)."""
        if self.ttl_seconds == 0:
            return
        expires_at = time.time() + self.ttl_seconds
        with self._lock:
            self._put_memory(key, expires_at, events)

        if self.cache_dir:
            disk_path = self.cache_dir / f"{self._key_hash(key)}.json"
            payload = {
                "expires_at": expires_at,
                "events": [e.model_dump(by_alias=True, mode="json") for e in events],
            }
            fd, tmp_name = tempfile.mkstemp(dir=self.cache_dir, suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(payload, fh)
                os.replace(tmp_name, disk_path)
            except Exception:
                Path(tmp_name).unlink(missing_ok=True)
                raise

    def invalidate(self, key: str) -> None:
        """Remove a single key from memory and disk."""
        with self._lock:
            self._memory.pop(key, None)
        if self.cache_dir:
            (self.cache_dir / f"{self._key_hash(key)}.json").unlink(missing_ok=True)

    def clear(self) -> None:
        """Clear all entries from memory and disk."""
        with self._lock:
            self._memory.clear()
        if self.cache_dir:
            for p in self.cache_dir.glob("*.json"):
                p.unlink(missing_ok=True)

    def stats(self) -> Dict[str, int]:
        """Return cache hit, miss, eviction, expiration, and size counters."""
        with self._lock:
            return {
                "hits": self._hits,
                "misses": self._misses,
                "evictions": self._evictions,
                "expired": self._expired,
                "size": len(self._memory),
            }
