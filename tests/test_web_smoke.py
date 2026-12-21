"""Veredicto del smoke test web (scripts/web_smoke.py), sin abrir un navegador."""

import urllib.request
from pathlib import Path

import pytest

from scripts.web_smoke import (
    IFRAME_PAGE,
    IFRAME_SOURCE,
    READY_STATE,
    PageSnapshot,
    center_of,
    evaluate,
    find_traceback,
    game_url,
    iframe_host,
    main,
    ready_shown,
    screen_ratio_ok,
    serve,
)

K_A_TRACEBACK = (
    "default.tmpl: done# 862: evalTraceback (most recent call last):"
    '  File "/data/data/app/assets/game/ui/input.py", line 8, in <module>'
    "AttributeError: module 'pygame' has no attribute 'K_a'>>>"
)


def _snap(
    terminal: str = "pygame-ce 2.5.7 >>>",
    width: int = 1280,
    height: int = 720,
    shown: tuple[float, float] = (1244.4375, 700),
):
    return PageSnapshot(terminal, "", width, height, *shown)


def test_canvas_stretched_on_screen_fails():
    """Carta 70: pygbag lo estiraba a un cuadrado (861x861 en itch)."""
    verdict = evaluate(_snap(shown=(861, 861)))
    assert not verdict.ok
    assert "16:9" in verdict.reason


@pytest.mark.parametrize(
    ("width", "height", "ok"),
    [(1280, 720, True), (600, 337, True), (693.33, 390, True), (1280, 800, False), (0, 0, False)],
)
def test_screen_ratio_ok_allows_pixel_rounding(width: float, height: float, ok: bool):
    assert screen_ratio_ok(width, height) is ok


def test_ready_shown_by_state_in_any_language_or_by_original_text():
    spanish = PageSnapshot("", "Listo. Tocá o hacé clic", 1, 1, 0, 0, READY_STATE)
    original = PageSnapshot("", "Ready to start ! Please click/touch page", 1, 1, 0, 0)
    loading = PageSnapshot("", "Cargando…", 1, 1, 0, 0, "loading")
    assert ready_shown(spanish)
    assert ready_shown(original)
    assert not ready_shown(loading)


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
    published = "https://last-watchman.pages.dev"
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


def test_center_of_a_bounding_box():
    assert center_of({"x": 100.0, "y": 50.0, "width": 960.0, "height": 540.0}) == (580.0, 320.0)


def test_iframe_host_copies_the_page_and_removes_it_afterwards(tmp_path: Path):
    source = tmp_path / "fuente.html"
    source.write_text("<iframe>", encoding="utf-8")
    build = tmp_path / "web"
    build.mkdir()
    with iframe_host(build, source) as name:
        assert name == IFRAME_PAGE
        assert (build / name).read_text(encoding="utf-8") == "<iframe>"
    assert not (build / IFRAME_PAGE).exists()


def test_iframe_host_removes_the_page_even_if_the_test_fails(tmp_path: Path):
    source = tmp_path / "fuente.html"
    source.write_text("<iframe>", encoding="utf-8")
    with pytest.raises(RuntimeError), iframe_host(tmp_path, source):
        raise RuntimeError("falló el smoke test")
    assert not (tmp_path / IFRAME_PAGE).exists()


def test_iframe_page_embeds_the_game_like_itch():
    html = IFRAME_SOURCE.read_text(encoding="utf-8")
    assert 'src="index.html"' in html  # funciona al lado del index.html del build
    assert "clipboard-write" in html
    assert "fullscreen" in html


def test_iframe_needs_the_local_build():
    with pytest.raises(SystemExit):
        main(["--url", "https://last-watchman.pages.dev", "--iframe"])
