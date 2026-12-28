"""Configuración de consumibles y cofres. Balance: consumable_defs.py y chest_defs.py."""

from game.core.edge_marker import MarkerStyle

# Consumibles en el piso
ITEM_RADIUS = 10  # px del consumible suelto
MAX_FLOOR_PER_KIND = 20  # por tipo en el piso; si hay más, se fusionan los más viejos

# Cofres
CHEST_SPAWN_TRIES = 20  # lugares que se prueban por intento (si no hay, se reintenta)
CHEST_EDGE_MARGIN = 60  # px del borde del mapa donde no aparecen
CHEST_WALL_CLEARANCE = 12  # px libres alrededor, para poder rodearlo
CHEST_SCATTER = 44  # px del cofre a los que caen los consumibles y monedas

# Flecha que apunta al cofre más cercano fuera de la pantalla
CHEST_ARROW_SIZE = 11  # px de largo (desde el centro) de la flecha
CHEST_MARKER = MarkerStyle(
    margin=28,
    top=150,  # más abajo que la del jefe (120): los dos pueden verse a la vez
    angles=32,
    fade=2500,
    alpha_min=90,
    alpha_max=220,
)
