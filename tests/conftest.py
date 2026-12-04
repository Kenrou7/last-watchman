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
