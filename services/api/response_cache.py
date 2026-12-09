"""Small thread-safe in-process TTL cache for explicitly public API reads."""
from __future__ import annotations

from copy import deepcopy
import logging
from threading import RLock
from time import monotonic
from typing import Callable, TypeVar

T = TypeVar("T")
logger = logging.getLogger("api.cache")


class TTLCache:
    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = monotonic):
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._lock = RLock()
        self._entries: dict[object, tuple[float, object]] = {}

    def get_or_set(self, key: object, factory: Callable[[], T]) -> tuple[T, bool]:
        now = self._clock()
        with self._lock:
            entry = self._entries.get(key)
            if entry is not None and entry[0] > now:
                logger.info("CACHE HIT key=%r", key)
                return deepcopy(entry[1]), True  # type: ignore[return-value]
            self._entries.pop(key, None)
        logger.info("CACHE MISS key=%r", key)
        value = factory()
        with self._lock:
            self._entries[key] = (
                self._clock() + self.ttl_seconds, deepcopy(value))
        return value, False

    def invalidate(self) -> None:
        with self._lock:
            self._entries.clear()

    def clear(self) -> None:
        self.invalidate()
