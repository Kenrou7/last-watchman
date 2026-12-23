"""Plantilla web propia de pygbag (web/last-watchman.tmpl, carta 70).

Sin navegador: que todos los builds la usen, que no vaya dentro del juego empaquetado y
que sus colores y textos sigan a la paleta y al cartel que espera el smoke test.
"""

import re
import tomllib
from pathlib import Path

import pytest

from game.render import palette
from scripts.web_smoke import READY_TEXT, TEMPLATE

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_ARG = "--template web/last-watchman.tmpl"


def _template() -> str:
    return TEMPLATE.read_text(encoding="utf-8")


def _hex(color: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*color)


def test_template_is_based_on_the_pygbag_version_in_use():
    assert "Template Version : 0.9.3" in _template()


def test_ci_build_uses_the_template():
    workflow = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
    builds = re.findall(r"pygbag[^\n]*--build", workflow)
    assert builds
    assert all(TEMPLATE_ARG in line for line in builds)


def test_agent_build_command_uses_the_template():
    config = tomllib.loads((ROOT / ".agent" / "config.toml").read_text(encoding="utf-8"))
    assert TEMPLATE_ARG in config["commands"]["build"]


def test_template_is_not_packed_into_the_game():
    ini = (ROOT / "pygbag.ini").read_text(encoding="utf-8")
    assert '"/web"' in ini


@pytest.mark.parametrize("name", ["NIGHT", "PANEL", "TEXT", "ACCENT"])
def test_template_colors_come_from_the_palette(name: str):
    assert _hex(getattr(palette, name)) in _template().lower()


def test_canvas_keeps_16_9_over_pygbag_inline_size():
    css = _template()
    assert "calc(100vh * 16 / 9)) !important" in css
    assert "calc(100vw * 9 / 16)) !important" in css


def test_ready_text_in_both_languages_and_english_matches_smoke_test():
    texts = re.search(r"const LW_TEXTS = \{(.*?)\n\}", _template(), re.S)
    assert texts is not None
    english = re.search(r'en: \{ loading: "[^"]+", ready: "([^"]+)" \}', texts.group(1))
    spanish = re.search(r'es: \{ loading: "[^"]+", ready: "([^"]+)" \}', texts.group(1))
    assert english is not None and spanish is not None
    assert english.group(1).startswith(READY_TEXT)
    assert "dataset.state = state" in _template()
