"""Textos de las novedades (game/news/, game/ui/scenes/news.py), por idioma.

Aparte de es.py y en.py para que cada archivo quede chico: cada uno los suma a sus
`STRINGS` y se validan con el resto. `news.group.*` lleva el valor de `ChangeType`.
"""

STRINGS_ES: dict[str, str] = {
    "menu.news": "Novedades",
    "menu.news_new": "Novedades · ¡nuevo!",
    "news.title": "Novedades",
    "news.back": "Volver",
    "news.hint": "Flechas: recorrer · Esc: volver",
    "news.hint.touch": "Deslizá para recorrer",
    "news.group.nuevo": "Nuevo",
    "news.group.mejora": "Mejoras",
    "news.group.arreglo": "Arreglos",
    "news.group.interno": "Mejoras internas",
    "news.minor": "Arreglos menores",
    "news.date": "{day} de {month} de {year}",
    "news.month.1": "enero",
    "news.month.2": "febrero",
    "news.month.3": "marzo",
    "news.month.4": "abril",
    "news.month.5": "mayo",
    "news.month.6": "junio",
    "news.month.7": "julio",
    "news.month.8": "agosto",
    "news.month.9": "septiembre",
    "news.month.10": "octubre",
    "news.month.11": "noviembre",
    "news.month.12": "diciembre",
}

STRINGS_EN: dict[str, str] = {
    "menu.news": "What's new",
    "menu.news_new": "What's new · NEW!",
    "news.title": "What's new",
    "news.back": "Back",
    "news.hint": "Arrows: scroll · Esc: back",
    "news.hint.touch": "Swipe to scroll",
    "news.group.nuevo": "New",
    "news.group.mejora": "Improvements",
    "news.group.arreglo": "Fixes",
    "news.group.interno": "Under the hood",
    "news.minor": "Minor fixes",
    "news.date": "{month} {day}, {year}",
    "news.month.1": "January",
    "news.month.2": "February",
    "news.month.3": "March",
    "news.month.4": "April",
    "news.month.5": "May",
    "news.month.6": "June",
    "news.month.7": "July",
    "news.month.8": "August",
    "news.month.9": "September",
    "news.month.10": "October",
    "news.month.11": "November",
    "news.month.12": "December",
}
