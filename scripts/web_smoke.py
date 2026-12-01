"""Smoke test del build web: abre el juego en Chromium headless y verifica que arranque.

`pytest` corre en desktop y no ve los fallos que solo pasan en el navegador
(bug #25: en Pages faltaba pygame y el juego quedaba gris). Este script sirve
`build/web` localmente, hace clic en "Ready to start", recorre menú → partida →
pausa → partida con el teclado y falla si en la terminal de pygbag aparece un
`Traceback` o si el canvas sigue en 1x1 (el juego nunca llamó a `set_mode`).

Uso local (ver README):

    python scripts/web_smoke.py            # buildea con pygbag y prueba
    python scripts/web_smoke.py --no-build # prueba el build/web existente
    python scripts/web_smoke.py --url https://rpg-survival-game.pages.dev  # el publicado

Necesita `playwright` (requirements-dev.txt), `python -m playwright install chromium`
e internet: el index.html de pygbag baja el runtime de su CDN.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import logging
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Page

log = logging.getLogger("web_smoke")

ROOT = Path(__file__).resolve().parent.parent
READY_TEXT = "Ready to start"
TERMINAL_SELECTOR = ".xterm-rows"
# Tiempos en segundos. La carga de pygbag es lenta (baja el runtime de un CDN),
# pero el job entero no debería pasar de ~3 min.
READY_TIMEOUT = 75.0
START_TIMEOUT = 45.0
SETTLE_SECONDS = 5.0
POLL_SECONDS = 0.5
# Teclas que recorren el flujo (carta 11): Enter = "Jugar" en el menú, Escape pausa y
# reanuda. Si el clic de "Ready to start" ya cayó sobre "Jugar", Enter no hace nada.
FLOW_KEYS = ("Enter", "Escape", "Escape")
FLOW_KEY_GAP_MS = 1500


@dataclass(frozen=True)
class PageSnapshot:
    """Lo que se observa del juego en un momento dado."""

    terminal_text: str
    infobox_text: str
    canvas_width: int
    canvas_height: int


@dataclass(frozen=True)
class Verdict:
    ok: bool
    reason: str


def find_traceback(terminal_text: str) -> str | None:
    """Devuelve el texto desde el primer `Traceback` de la terminal, o None si no hay."""
    index = terminal_text.find("Traceback")
    return None if index < 0 else terminal_text[index:]


def canvas_started(snapshot: PageSnapshot) -> bool:
    """pygbag crea el canvas en 1x1; crece cuando el juego abre la ventana."""
    return snapshot.canvas_width > 1 and snapshot.canvas_height > 1


def evaluate(snapshot: PageSnapshot) -> Verdict:
    """Veredicto final del smoke test a partir de lo observado tras arrancar."""
    traceback = find_traceback(snapshot.terminal_text)
    if traceback is not None:
        return Verdict(False, f"Traceback en la terminal de pygbag:\n{traceback}")
    if not canvas_started(snapshot):
        size = f"{snapshot.canvas_width}x{snapshot.canvas_height}"
        return Verdict(False, f"El canvas sigue en {size}: el juego no abrió la ventana")
    size = f"{snapshot.canvas_width}x{snapshot.canvas_height}"
    return Verdict(True, f"El juego arrancó (canvas {size}, sin Traceback)")


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        log.debug(format, *args)


@contextmanager
def serve(directory: Path) -> Iterator[str]:
    """Sirve `directory` por HTTP en un puerto libre y devuelve la URL base."""
    handler = functools.partial(_QuietHandler, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        server.server_close()


def snapshot(page: Page) -> PageSnapshot:
    terminal = page.locator(TERMINAL_SELECTOR)
    # text_content y no inner_text: la terminal puede estar oculta y seguir teniendo texto.
    text = "\n".join(t or "" for t in terminal.all_text_contents())
    # Se lee el texto y no la visibilidad: en headless el infobox puede quedar oculto.
    infobox = page.eval_on_selector("#infobox", "e => e.textContent") or ""
    width, height = page.eval_on_selector("#canvas", "c => [c.width, c.height]")
    return PageSnapshot(text, infobox, int(width), int(height))


def _wait_for(page: Page, done: Callable[[PageSnapshot], bool], timeout: float) -> PageSnapshot:
    """Espera hasta que `done(snapshot)` sea verdadero, haya Traceback o venza el tiempo."""
    deadline = time.monotonic() + timeout
    while True:
        snap = snapshot(page)
        if done(snap) or find_traceback(snap.terminal_text) or time.monotonic() > deadline:
            return snap
        page.wait_for_timeout(POLL_SECONDS * 1000)


def check_game(url: str, screenshot: Path | None) -> Verdict:
    """Abre el juego, hace clic en "Ready to start" y devuelve el veredicto."""
    # Import diferido: playwright es solo de dev/CI y el job de pytest no lo instala.
    from playwright.sync_api import sync_playwright  # noqa: PLC0415

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.on("console", lambda msg: log.debug("console %s: %s", msg.type, msg.text))
            page.goto(url)
            # En headless Chromium a veces pygbag desbloquea el audio solo y no muestra el
            # "Ready to start": se espera cualquiera de los dos, y el clic es inofensivo.
            _wait_for(
                page, lambda s: READY_TEXT in s.infobox_text or canvas_started(s), READY_TIMEOUT
            )
            log.info("Página cargada, clic en %r", READY_TEXT)
            page.mouse.click(640, 360)
            _wait_for(page, canvas_started, START_TIMEOUT)
            for key in FLOW_KEYS:
                page.wait_for_timeout(FLOW_KEY_GAP_MS)
                log.info("Tecla %s", key)
                page.keyboard.press(key)
            # Unos segundos más con el juego corriendo, para ver crashes en los primeros frames.
            snap = _wait_for(page, lambda _: False, SETTLE_SECONDS)
            if screenshot is not None:
                page.screenshot(path=str(screenshot))
            return evaluate(snap)
        finally:
            browser.close()


def build_web() -> None:
    subprocess.run([sys.executable, "-m", "pygbag", "--build", str(ROOT)], check=True)


@contextmanager
def game_url(
    url: str | None, build_dir: Path, build: Callable[[], None] = build_web
) -> Iterator[str]:
    """URL a probar: la publicada si se pasa `url`; si no, el build local servido por HTTP."""
    if url is not None:
        yield url
        return
    build()
    if not (build_dir / "index.html").is_file():
        raise FileNotFoundError(f"no existe {build_dir / 'index.html'}: corré sin --no-build")
    with serve(build_dir) as local_url:
        yield local_url


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--url", help="probar el juego ya publicado en esta URL (no buildea ni sirve local)"
    )
    parser.add_argument("--no-build", action="store_true", help="no correr pygbag --build")
    parser.add_argument("--build-dir", type=Path, default=ROOT / "build" / "web")
    parser.add_argument("--screenshot", type=Path, help="guardar captura del juego acá")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="loguear consola del navegador"
    )
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    build = (lambda: None) if args.no_build else build_web
    with game_url(args.url, args.build_dir, build) as url:
        log.info("Probando %s", url)
        verdict = check_game(url, args.screenshot)
    (log.info if verdict.ok else log.error)("%s", verdict.reason)
    return 0 if verdict.ok else 1


if __name__ == "__main__":
    sys.exit(main())
