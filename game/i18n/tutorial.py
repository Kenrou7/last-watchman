"""Textos del tutorial (game/tutorial/tutorial_defs.py), por idioma.

Aparte de es.py y en.py para que cada archivo quede chico: cada uno los suma a
sus `STRINGS` y se validan con el resto. {option} es el nombre del botón de la pausa.
"""

STRINGS_ES: dict[str, str] = {
    "tutorial.you": (
        "Este sos vos. Te movés con las flechas y disparás solo: no hace falta apuntar."
    ),
    "tutorial.enemy": (
        "Este es un enemigo: te hace daño si te toca. Más adelante vas a encontrar "
        "enemigos que atacan de otras formas."
    ),
    "tutorial.gem": "Esto es una gema de experiencia. Aparece cuando matás a un enemigo: agarrala.",
    "tutorial.xp_bar": "Con cada gema crece tu barra de experiencia.",
    "tutorial.level": "Cuando se llena, subís de nivel. Acá ves tu nivel.",
    "tutorial.level_up": "¡Subiste de nivel! Poné pausa con P o Esc.",
    "tutorial.open_upgrades": "Entrá en «{option}».",
    "tutorial.choose_upgrade": "Elegí la mejora que quieras.",
    "tutorial.coin": (
        "Esto es una moneda. Con las monedas comprás mejoras permanentes en la tienda."
    ),
    "tutorial.coin_pause": "Poné pausa con P o Esc.",
    "tutorial.open_shop": "Abrí «{option}».",
    "tutorial.shop": "Cuando tengas suficientes monedas, vas a poder comprar mejoras acá.",
    "tutorial.hint": "Enter o Espacio: seguir · S: saltear tutorial",
    "tutorial.hint_action": "S: saltear tutorial",
    "tutorial.you.touch": (
        "Este sos vos. Arrastrá el dedo para moverte; disparás solo: no hace falta apuntar."
    ),
    "tutorial.level_up.touch": "¡Subiste de nivel! Tocá el botón de pausa.",
    "tutorial.coin_pause.touch": "Tocá el botón de pausa.",
    "tutorial.hint.touch": "Tocá para seguir",
    "tutorial.hint_action.touch": "Hacelo para seguir",
    "tutorial.skip": "Saltear tutorial",
}

STRINGS_EN: dict[str, str] = {
    "tutorial.you": (
        "This is you. Move with the arrow keys; you shoot on your own, no aiming needed."
    ),
    "tutorial.enemy": (
        "This is an enemy: it hurts you if it touches you. Later you will meet enemies "
        "that attack in other ways."
    ),
    "tutorial.gem": "This is an experience gem. It drops when you kill an enemy: pick it up.",
    "tutorial.xp_bar": "Every gem fills your experience bar.",
    "tutorial.level": "When it is full, you level up. Your level is shown here.",
    "tutorial.level_up": "You leveled up! Pause with P or Esc.",
    "tutorial.open_upgrades": "Open “{option}”.",
    "tutorial.choose_upgrade": "Pick the upgrade you want.",
    "tutorial.coin": "This is a coin. Coins buy permanent upgrades in the shop.",
    "tutorial.coin_pause": "Pause with P or Esc.",
    "tutorial.open_shop": "Open “{option}”.",
    "tutorial.shop": "When you have enough coins, you can buy upgrades here.",
    "tutorial.hint": "Enter or Space: next · S: skip tutorial",
    "tutorial.hint_action": "S: skip tutorial",
    "tutorial.you.touch": (
        "This is you. Drag your finger to move; you shoot on your own, no aiming needed."
    ),
    "tutorial.level_up.touch": "You leveled up! Tap the pause button.",
    "tutorial.coin_pause.touch": "Tap the pause button.",
    "tutorial.hint.touch": "Tap to continue",
    "tutorial.hint_action.touch": "Do it to continue",
    "tutorial.skip": "Skip tutorial",
}
