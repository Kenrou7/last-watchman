"""Smoke test del build web: abre el juego en Chromium headless y verifica que arranque.

`pytest` corre en desktop y no ve los fallos que solo pasan en el navegador
(bug #25: en Pages faltaba pygame y el juego quedaba gris). Este script sirve
`build/web` localmente, hace clic en "Ready to start", recorre menú → partida →
pausa → partida con el teclado y falla si en la terminal de pygbag aparece un
`Traceback`, si el canvas sigue en 1x1 (el juego nunca llamó a `set_mode`) o si en
pantalla no se ve en 16:9 (carta 70: la plantilla de pygbag lo deformaba).

Uso local (ver README):

    python scripts/web_smoke.py            # buildea con pygbag y prueba
    python scripts/web_smoke.py --no-build # prueba el build/web existente
    python scripts/web_smoke.py --url https://last-watchman.pages.dev  # el publicado
    python scripts/web_smoke.py --no-build --iframe  # dentro de un iframe, como en itch.io

Necesita `playwright` (requirements-dev.txt), `python -m playwright install chromium`
e internet: el index.html de pygbag baja el runtime de su CDN.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import logging
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import ConsoleMessage, FloatRect, Frame, Page, ViewportSize

log = logging.getLogger("web_smoke")

ROOT = Path(__file__).resolve().parent.parent
READY_TEXT = "Ready to start"
# La plantilla propia (web/last-watchman.tmpl) marca el cartel con data-state="ready",
# y su texto va en el idioma del navegador.
READY_STATE = "ready"
TEMPLATE = ROOT / "web" / "last-watchman.tmpl"
# Proporción del juego (1280x720) y cuánto puede apartarse el canvas en pantalla: el
# tamaño en CSS se redondea a píxeles.
SCREEN_RATIO = 16 / 9
RATIO_TOLERANCE = 0.01
# Ventana 16:10 (notebook común) y no 16:9: si el canvas se estirara a la ventana, la
# proporción en pantalla lo delataría.
VIEWPORT: ViewportSize = {"width": 1280, "height": 800}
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
# Página que imita el embed de itch.io (scripts/itch_iframe.html): con --iframe se copia
# junto al index.html del build y se borra al terminar.
IFRAME_SOURCE = ROOT / "scripts" / "itch_iframe.html"
IFRAME_PAGE = "itch_iframe.html"
IFRAME_SELECTOR = "iframe"
# Pausa automática (carta 69): game/ui/auto_pause.py instala esta función en el window
# del juego; el smoke simula salir de la página (blur y pestaña oculta) y vuelve con P.
AUTO_PAUSE_PROBE = "typeof window.lwTakeAutoPause === 'function'"
LEAVE_PAGE_JS = """() => {
  window.dispatchEvent(new Event('blur'));
  document.dispatchEvent(new Event('visibilitychange'));
}"""
RESUME_KEY = "p"


@dataclass(frozen=True)
class PageSnapshot:
    """Lo que se observa del juego en un momento dado."""

    terminal_text: str
    infobox_text: str
    canvas_width: int
    canvas_height: int
    css_width: float  # tamaño del canvas en pantalla (no su resolución)
    css_height: float
    infobox_state: str = ""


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


def ready_shown(snapshot: PageSnapshot) -> bool:
    """El cartel de "tocá para empezar": por su estado (plantilla propia) o por el texto."""
    return snapshot.infobox_state == READY_STATE or READY_TEXT in snapshot.infobox_text


def screen_ratio_ok(css_width: float, css_height: float) -> bool:
    """Si el canvas se ve en 16:9 en pantalla, sin deformar."""
    if css_width <= 0 or css_height <= 0:
        return False
    return abs(css_width / css_height - SCREEN_RATIO) <= SCREEN_RATIO * RATIO_TOLERANCE


def evaluate(snapshot: PageSnapshot) -> Verdict:
    """Veredicto final del smoke test a partir de lo observado tras arrancar."""
    traceback = find_traceback(snapshot.terminal_text)
    if traceback is not None:
        return Verdict(False, f"Traceback en la terminal de pygbag:\n{traceback}")
    if not canvas_started(snapshot):
        size = f"{snapshot.canvas_width}x{snapshot.canvas_height}"
        return Verdict(False, f"El canvas sigue en {size}: el juego no abrió la ventana")
    size = f"{snapshot.canvas_width}x{snapshot.canvas_height}"
    shown = f"{snapshot.css_width:g}x{snapshot.css_height:g}"
    if not screen_ratio_ok(snapshot.css_width, snapshot.css_height):
        return Verdict(False, f"El canvas se ve en {shown}: no es 16:9, el juego se deforma")
    return Verdict(True, f"El juego arrancó (canvas {size}, en pantalla {shown}, sin Traceback)")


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


def center_of(box: FloatRect) -> tuple[float, float]:
    """Centro de un rectángulo `{x, y, width, height}` (el bounding_box de playwright)."""
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


@contextmanager
def iframe_host(build_dir: Path, source: Path = IFRAME_SOURCE) -> Iterator[str]:
    """Copia la página del iframe junto al build y la borra al salir (no va al deploy)."""
    target = build_dir / IFRAME_PAGE
    shutil.copyfile(source, target)
    try:
        yield IFRAME_PAGE
    finally:
        target.unlink(missing_ok=True)


def snapshot(page: Page | Frame) -> PageSnapshot:
    """Lo observable del juego, en la página o (con --iframe) en el frame que lo contiene."""
    terminal = page.locator(TERMINAL_SELECTOR)
    # text_content y no inner_text: la terminal puede estar oculta y seguir teniendo texto.
    text = "\n".join(t or "" for t in terminal.all_text_contents())
    # Se lee el texto y no la visibilidad: en headless el infobox puede quedar oculto.
    infobox, state = page.eval_on_selector(
        "#infobox", "e => [e.textContent, e.dataset.state || '']"
    )
    width, height, css_w, css_h = page.eval_on_selector(
        "#canvas",
        "c => { const r = c.getBoundingClientRect();"
        " return [c.width, c.height, r.width, r.height] }",
    )
    return PageSnapshot(
        text, infobox or "", int(width), int(height), float(css_w), float(css_h), state
    )


def _wait_for(
    page: Page, target: Page | Frame, done: Callable[[PageSnapshot], bool], timeout: float
) -> PageSnapshot:
    """Espera hasta que `done(snapshot)` sea verdadero, haya Traceback o venza el tiempo.

    `page` hace avanzar el navegador; `target` es donde corre el juego (la página o su iframe).
    """
    deadline = time.monotonic() + timeout
    while True:
        snap = snapshot(target)
        if done(snap) or find_traceback(snap.terminal_text) or time.monotonic() > deadline:
            return snap
        page.wait_for_timeout(POLL_SECONDS * 1000)


def _game_frame(page: Page) -> tuple[Frame, tuple[float, float]]:
    """El iframe que contiene el juego y el centro de su caja (donde hacer clic)."""
    handle = page.wait_for_selector(IFRAME_SELECTOR)
    frame = handle.content_frame() if handle is not None else None
    box = handle.bounding_box() if handle is not None else None
    if frame is None or box is None:
        raise RuntimeError(f"la página no tiene un <{IFRAME_SELECTOR}> con el juego")
    return frame, center_of(box)


def check_game(url: str, screenshot: Path | None, iframe: bool = False) -> Verdict:
    """Abre el juego, hace clic en "Ready to start" y devuelve el veredicto.

    Con `iframe`, `url` es la página que lo embebe (como itch.io): el juego se observa
    dentro del frame, el clic va al centro del iframe (le da el foco al teclado) y los
    errores de consola de cualquier frame se loguean.
    """
    # Import diferido: playwright es solo de dev/CI y el job de pytest no lo instala.
    from playwright.sync_api import sync_playwright  # noqa: PLC0415

    console_errors: list[str] = []

    def on_console(msg: ConsoleMessage) -> None:
        log.debug("console %s: %s", msg.type, msg.text)
        if msg.type == "error":
            console_errors.append(msg.text)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport=VIEWPORT)
            page.on("console", on_console)  # incluye los de los iframes
            page.goto(url)
            target: Page | Frame = page
            click_at = (VIEWPORT["width"] / 2, VIEWPORT["height"] / 2)
            if iframe:
                target, click_at = _game_frame(page)
            # En headless Chromium a veces pygbag desbloquea el audio solo y no muestra el
            # "Ready to start": se espera cualquiera de los dos, y el clic es inofensivo.
            _wait_for(
                page,
                target,
                lambda s: ready_shown(s) or canvas_started(s),
                READY_TIMEOUT,
            )
            log.info("Página cargada, clic en %r", READY_TEXT)
            page.mouse.click(*click_at)
            _wait_for(page, target, canvas_started, START_TIMEOUT)
            if iframe:  # sin foco en el iframe, el teclado no llega al juego
                has_focus = target.evaluate("document.hasFocus()")
                log.info("Foco en el iframe tras el clic: %s", has_focus)
            for key in FLOW_KEYS:
                page.wait_for_timeout(FLOW_KEY_GAP_MS)
                log.info("Tecla %s", key)
                page.keyboard.press(key)
            if not target.evaluate(AUTO_PAUSE_PROBE):
                return Verdict(False, "no se instaló la pausa automática (game/ui/auto_pause.py)")
            log.info("Salir de la página (blur) y volver con %s", RESUME_KEY)
            target.evaluate(LEAVE_PAGE_JS)
            page.wait_for_timeout(FLOW_KEY_GAP_MS)
            page.keyboard.press(RESUME_KEY)
            # Unos segundos más con el juego corriendo, para ver crashes en los primeros frames.
            snap = _wait_for(page, target, lambda _: False, SETTLE_SECONDS)
            if screenshot is not None:
                page.screenshot(path=str(screenshot))
            for error in console_errors:  # solo informativo: pygbag emite algunos por su cuenta
                log.warning("Error de consola: %s", error)
            return evaluate(snap)
        finally:
            browser.close()


def build_web() -> None:
    command = [sys.executable, "-m", "pygbag", "--template", str(TEMPLATE), "--build", str(ROOT)]
    subprocess.run(command, check=True)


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
        "--iframe",
        action="store_true",
        help="probar el build local dentro de un iframe, como lo embebe itch.io",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="loguear consola del navegador"
    )
    args = parser.parse_args(argv)
    if args.iframe and args.url is not None:
        parser.error("--iframe solo funciona con el build local (la página se copia ahí)")
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    build = (lambda: None) if args.no_build else build_web
    with game_url(args.url, args.build_dir, build) as base_url, ExitStack() as stack:
        url = base_url
        if args.iframe:
            url += stack.enter_context(iframe_host(args.build_dir))
        log.info("Probando %s", url)
        verdict = check_game(url, args.screenshot, args.iframe)
    (log.info if verdict.ok else log.error)("%s", verdict.reason)
    return 0 if verdict.ok else 1


if __name__ == "__main__":
    sys.exit(main())
