"""Textos de los consumibles (game/items/, game/render/consumables.py), por idioma.

Aparte de es.py y en.py para que cada archivo quede chico: cada uno los suma a sus
`STRINGS` y se validan con el resto.
"""

STRINGS_ES: dict[str, str] = {
    "item.flare.name": "Bengala",
    "item.holy_water.name": "Agua bendita",
    "item.oil.name": "Frasco de aceite",
    "item.tonic.name": "Tónico",
    "items.hint": "Espacio: usar · Tab: cambiar",
}

STRINGS_EN: dict[str, str] = {
    "item.flare.name": "Flare",
    "item.holy_water.name": "Holy water",
    "item.oil.name": "Oil flask",
    "item.tonic.name": "Tonic",
    "items.hint": "Space: use · Tab: switch",
}
