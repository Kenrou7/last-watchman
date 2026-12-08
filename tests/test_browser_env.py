"""Lecturas del `window` del navegador (pygbag), simulando `sys.platform` y `platform.window`."""

import platform
import sys
from types import SimpleNamespace

import pytest

from game.core.debug import current_host
from game.ui.touch import is_portrait


@pytest.fixture
def browser(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    window = SimpleNamespace(
        innerWidth=800, innerHeight=600, location=SimpleNamespace(hostname="dev.example")
    )
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setattr(platform, "window", window, raising=False)
    return window


def test_desktop_has_no_host_and_is_never_portrait() -> None:
    assert current_host() is None
    assert is_portrait() is False


def test_browser_host_comes_from_window_location(browser: SimpleNamespace) -> None:
    assert current_host() == "dev.example"


@pytest.mark.parametrize(
    ("w", "h", "portrait"), [(800, 600, False), (600, 800, True), (700, 700, False)]
)
def test_browser_portrait_is_taller_than_wide(
    browser: SimpleNamespace, w: int, h: int, portrait: bool
) -> None:
    browser.innerWidth, browser.innerHeight = w, h
    assert is_portrait() is portrait
