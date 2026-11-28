"""Reglas del punto de entrada que exige pygbag para correr en el navegador.

pygbag solo lee los imports de `main.py` para instalar paquetes en la web.
Si `game/` usa un paquete de terceros que `main.py` no importa, en desktop
anda pero en Pages falla (bug #25: `module 'pygame' has no attribute 'K_a'`).
"""

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL_PACKAGES = {"game"}


def _top_level_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods.add(node.module.split(".")[0])
    return mods


def _third_party(mods: set[str]) -> set[str]:
    return {m for m in mods if m not in sys.stdlib_module_names and m not in LOCAL_PACKAGES}


def test_main_imports_every_third_party_package_used_by_game():
    used = set()
    for path in (ROOT / "game").rglob("*.py"):
        used |= _third_party(_top_level_imports(path))

    declared = _third_party(_top_level_imports(ROOT / "main.py"))

    assert "pygame" in used
    assert used <= declared, f"faltan en main.py (pygbag no los instala): {sorted(used - declared)}"
