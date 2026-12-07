"""Testy warstwy sieciowej BaseScraper (retry, `Retry-After`)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import httpx
import pytest

from evradar.config import SourceConfig
from evradar.models import RawListing
from evradar.robots import RobotsGuard
from evradar.scrapers.base import BaseScraper, _retry_after


def _status_error(status: int, headers: dict[str, str]) -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "https://example.pl/")
    response = httpx.Response(status, headers=headers, request=request)
    return httpx.HTTPStatusError(f"HTTP {status}", request=request, response=response)


def test_retry_after_seconds() -> None:
    assert _retry_after(_status_error(429, {"Retry-After": "7"})) == 7.0
    assert _retry_after(_status_error(503, {"Retry-After": "2.5"})) == 2.5


def test_retry_after_ignored_when_missing_or_not_numeric() -> None:
    assert _retry_after(_status_error(503, {})) is None
    # daty (format HTTP) nie są obsługiwane — wracamy do wykładniczego backoffu
    http_date = "Wed, 21 Oct 2026 07:28:00 GMT"
    assert _retry_after(_status_error(429, {"Retry-After": http_date})) is None


def test_retry_after_negative_is_ignored() -> None:
    assert _retry_after(_status_error(429, {"Retry-After": "-5"})) is None


def test_retry_after_other_exceptions() -> None:
    assert _retry_after(httpx.ConnectError("brak połączenia")) is None


@pytest.mark.parametrize("value", ["0", "120"])
def test_retry_after_valid_edge_values(value: str) -> None:
    assert _retry_after(_status_error(429, {"Retry-After": value})) == float(value)


class _DummyScraper(BaseScraper):
    source_id = "dummy"

    async def fetch(self) -> list[RawListing]:
        return []


def _scraper(handler: Callable[[httpx.Request], httpx.Response]) -> _DummyScraper:
    cfg = SourceConfig(id="dummy", name="Dummy", url="https://x.pl", delay_min_s=0, delay_max_s=0)
    scraper = _DummyScraper(cfg)
    scraper._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    scraper._robots = RobotsGuard(scraper._client, fetch=_no_robots)
    return scraper


async def _no_robots(_: str) -> tuple[int, str]:
    return 404, ""


async def test_too_long_retry_after_gives_up_without_waiting() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(503, headers={"Retry-After": "3600"})

    scraper = _scraper(handler)
    with pytest.raises(httpx.HTTPStatusError):
        await asyncio.wait_for(scraper.get_text("https://x.pl/a"), timeout=5)
    assert calls == 1
