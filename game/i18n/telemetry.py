"""Textos del permiso de métricas anónimas (game/telemetry/), por idioma.

Aparte de es.py y en.py para que cada archivo quede chico: cada uno los suma a sus
`STRINGS` y se validan con el resto.
"""

STRINGS_ES: dict[str, str] = {
    "menu.analytics": "Enviar datos anónimos: {value}",
    "consent.yes": "Sí",
    "consent.no": "No",
    "consent.title": "Datos anónimos",
    "consent.question": (
        "¿Nos ayudás a mejorar el juego enviando datos anónimos de tus partidas "
        "(nivel, muertes, tiempo)?"
    ),
    "consent.note": "No se envía nada personal. Podés cambiarlo en el menú.",
    "consent.hint": "Esc: ahora no",
    "consent.hint.touch": "Tocá un botón para elegir",
}

STRINGS_EN: dict[str, str] = {
    "menu.analytics": "Send anonymous data: {value}",
    "consent.yes": "Yes",
    "consent.no": "No",
    "consent.title": "Anonymous data",
    "consent.question": (
        "Help us improve the game by sending anonymous data about your runs (level, deaths, time)?"
    ),
    "consent.note": "Nothing personal is sent. You can change it in the menu.",
    "consent.hint": "Esc: not now",
    "consent.hint.touch": "Tap a button to choose",
}
