"""Regla de "host de producción": Pages y itch.io sí; desktop, local y previews no."""

import pytest

from game.core.hosts import is_production_host


@pytest.mark.parametrize(
    "host",
    [
        "last-watchman.pages.dev",
        "html-classic.itch.zone",
        "Last-Watchman.pages.dev",
        "HTML-CLASSIC.ITCH.ZONE",
    ],
)
def test_production_hosts(host: str) -> None:
    assert is_production_host(host)


@pytest.mark.parametrize(
    "host",
    [
        None,  # desktop
        "dev.last-watchman.pages.dev",
        "card-41-metrics.last-watchman.pages.dev",
        "localhost",
        "127.0.0.1",
        "itch.zone.evil.example",
        "notlast-watchman.pages.dev",
        "DEV.Last-Watchman.pages.dev",
    ],
)
def test_other_hosts(host: str | None) -> None:
    assert not is_production_host(host)
