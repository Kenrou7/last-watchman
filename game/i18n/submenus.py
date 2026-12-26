"""Textos de los submenús del menú de inicio (Historia, Opciones), por idioma.

Aparte de es.py y en.py para que cada archivo quede chico: cada uno los suma a sus
`STRINGS` y se validan con el resto.
"""

STRINGS_ES: dict[str, str] = {
    "menu.options": "Opciones",
    "menu.submenu": "{name} ›",
    "menu.new_mark": " · ¡nuevo!",
    "story.prologue": "Prólogo",
    "submenu.back": "Volver",
    "submenu.hint": "Clic o Enter para elegir · Esc: volver",
    "submenu.hint.touch": "Tocá un botón para elegir",
}

STRINGS_EN: dict[str, str] = {
    "menu.options": "Options",
    "menu.submenu": "{name} ›",
    "menu.new_mark": " · NEW!",
    "story.prologue": "Prologue",
    "submenu.back": "Back",
    "submenu.hint": "Click or Enter to choose · Esc: back",
    "submenu.hint.touch": "Tap a button to choose",
}
