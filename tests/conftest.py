import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


import pytest  # noqa: E402  # después de preparar el entorno de SDL

from game import i18n  # noqa: E402


@pytest.fixture(autouse=True)
def spanish():
    """Los tests leen los textos en español salvo que pidan otro idioma."""
    i18n.set_language("es")
    yield
    i18n.set_language("es")


@pytest.fixture
def ask_consent() -> None:
    """Pide el cartel de permiso de métricas: lo usan solo los tests de esa pantalla."""


@pytest.fixture(autouse=True)
def consent_already_asked(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch):
    """Los tests de menús y pantallas no pasan por el permiso de métricas de la primera vez.

    Sin esto, el primer `show_menu()` de cada `GameState` nuevo iría al cartel de permiso
    (guardado sin respuesta). Los tests de esa pantalla piden `ask_consent` y lo ven.
    """
    if "ask_consent" not in request.fixturenames:
        from game.core.state import GameState  # noqa: PLC0415

        monkeypatch.setattr(GameState, "consent_pending", property(lambda _: False))
