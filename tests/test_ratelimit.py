from app.ratelimit import RateLimiter


def test_requests_under_the_limit_are_allowed():
    limiter = RateLimiter(limit=3, window_seconds=60)
    results = [limiter.allow("a", now=t) for t in (0, 1, 2)]
    assert results == [True, True, True]


def test_request_over_the_limit_is_blocked():
    limiter = RateLimiter(limit=2, window_seconds=60)
    limiter.allow("a", now=0)
    limiter.allow("a", now=1)
    assert limiter.allow("a", now=2) is False


def test_window_slides_so_old_requests_stop_counting():
    limiter = RateLimiter(limit=2, window_seconds=60)
    limiter.allow("a", now=0)
    limiter.allow("a", now=10)
    assert limiter.allow("a", now=30) is False
    assert limiter.allow("a", now=61) is True


def test_clients_are_counted_separately():
    limiter = RateLimiter(limit=1, window_seconds=60)
    assert limiter.allow("a", now=0) is True
    assert limiter.allow("b", now=0) is True
    assert limiter.allow("a", now=1) is False


def test_retry_after_says_how_long_to_wait():
    limiter = RateLimiter(limit=1, window_seconds=60)
    limiter.allow("a", now=100)
    assert limiter.retry_after("a", now=110) == 50