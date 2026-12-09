from services.api.response_cache import TTLCache


def test_hit_and_miss_and_copy_isolation():
    now = [0.0]
    cache = TTLCache(5, clock=lambda: now[0])
    calls = []

    def load():
        calls.append(1)
        return {"items": [1]}

    first, hit = cache.get_or_set("x", load)
    assert hit is False
    first["items"].append(2)
    second, hit = cache.get_or_set("x", load)
    assert hit is True
    assert second == {"items": [1]}
    assert len(calls) == 1


def test_ttl_expiry():
    now = [0.0]
    cache = TTLCache(2, clock=lambda: now[0])
    assert cache.get_or_set("key", lambda: 1) == (1, False)
    now[0] = 2.01
    assert cache.get_or_set("key", lambda: 2) == (2, False)


def test_invalidation_after_write():
    now = [0.0]
    cache = TTLCache(10, clock=lambda: now[0])
    records = [{"id": "a"}]
    cache.get_or_set("records", lambda: list(records))
    records.append({"id": "b"})
    cache.invalidate()
    value, hit = cache.get_or_set("records", lambda: list(records))
    assert hit is False
    assert len(value) == 2
