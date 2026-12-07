"""Estructura de game/: paquetes por dominio y módulos chicos (docs/arquitectura.md).

Los límites están en pyproject.toml, [tool.last-watchman.structure].
"""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = ROOT / "game"
LIMITS = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"][
    "last-watchman"
]["structure"]


def test_nothing_loose_in_the_root_of_game():
    loose = sorted(p.name for p in GAME.glob("*.py") if p.name not in LIMITS["root_modules"])
    assert loose == [], f"van en el paquete de su dominio (docs/arquitectura.md): {loose}"


def test_no_module_over_the_line_limit():
    limit = LIMITS["max_module_lines"]
    lines = {
        str(p.relative_to(GAME)): len(p.read_text(encoding="utf-8").splitlines())
        for p in sorted(GAME.rglob("*.py"))
    }
    long = {name: n for name, n in lines.items() if n > limit}
    assert long == {}, f"módulos de más de {limit} líneas: partirlos por responsabilidad"


def test_every_package_has_an_init_with_its_purpose():
    for d in sorted(p for p in GAME.rglob("*") if p.is_dir() and p.name != "__pycache__"):
        init = d / "__init__.py"
        assert init.exists(), f"{d.relative_to(ROOT)} sin __init__.py"
        assert init.read_text(encoding="utf-8").strip(), f"{init.relative_to(ROOT)} sin docstring"
