"""Veredicto del smoke test web (scripts/web_smoke.py), sin abrir un navegador."""

import urllib.request
from pathlib import Path

import pytest

from scripts.web_smoke import PageSnapshot, evaluate, find_traceback, game_url, serve

K_A_TRACEBACK = (
    "default.tmpl: done# 862: evalTraceback (most recent call last):"
    '  File "/data/data/app/assets/game/input.py", line 8, in <module>'
    "AttributeError: module 'pygame' has no attribute 'K_a'>>>"
)


def _snap(terminal: str = "pygame-ce 2.5.7 >>>", width: int = 1280, height: int = 720):
    return PageSnapshot(terminal, "", width, height)


def test_healthy_game_passes():
    verdict = evaluate(_snap())
    assert verdict.ok
    assert "1280x720" in verdict.reason


def test_traceback_in_terminal_fails_even_if_canvas_started():
    verdict = evaluate(_snap(terminal=K_A_TRACEBACK))
    assert not verdict.ok
    assert "K_a" in verdict.reason


def test_canvas_still_1x1_fails():
    verdict = evaluate(_snap(width=1, height=1))
    assert not verdict.ok
    assert "1x1" in verdict.reason


def test_find_traceback_returns_text_from_first_traceback():
    found = find_traceback(K_A_TRACEBACK)
    assert found is not None
    assert found.startswith("Traceback")
    assert find_traceback("todo bien") is None


def _fail_build() -> None:
    raise AssertionError("no debería buildear")


def test_game_url_with_published_url_skips_build_and_server(tmp_path: Path):
    published = "https://rpg-survival-game.pages.dev"
    with game_url(published, tmp_path / "no-existe", _fail_build) as url:
        assert url == published


def test_game_url_without_url_builds_and_serves_local(tmp_path: Path):
    built: list[bool] = []

    def fake_build() -> None:
        (tmp_path / "index.html").write_text("ok", encoding="utf-8")
        built.append(True)

    with game_url(None, tmp_path, fake_build) as url:
        assert built == [True]
        assert url.startswith("http://127.0.0.1:")


def test_game_url_without_build_output_fails(tmp_path: Path):
    with (
        pytest.raises(FileNotFoundError, match="index.html"),
        game_url(None, tmp_path, lambda: None),
    ):
        pass


def test_serve_exposes_build_dir(tmp_path: Path):
    (tmp_path / "index.html").write_text("<canvas id=canvas>", encoding="utf-8")
    with serve(tmp_path) as url, urllib.request.urlopen(url + "index.html", timeout=5) as resp:
        assert resp.read() == b"<canvas id=canvas>"
