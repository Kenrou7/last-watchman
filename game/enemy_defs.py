"""Tipos de enemigo (datos de balance).

hp: vida base (se multiplica por `hp_mult` de la oleada; el jefe no).
xp: valor de la gema que suelta al morir.
"""

ENEMY_DEFS: dict[str, dict] = {
    "basic": {
        "name": "Básico", "hp": 20, "speed": 110.0, "radius": 14, "damage": 10,
        "xp": 1, "color": (220, 80, 90),
    },
    "fast": {
        "name": "Rápido", "hp": 10, "speed": 185.0, "radius": 11, "damage": 6,
        "xp": 1, "color": (245, 170, 60),
    },
    "tank": {
        "name": "Tanque", "hp": 90, "speed": 65.0, "radius": 22, "damage": 20,
        "xp": 4, "color": (150, 80, 190),
    },
    "boss": {
        "name": "Jefe", "hp": 2500, "speed": 85.0, "radius": 56, "damage": 30,
        "xp": 0, "color": (190, 25, 45),
        "death_gems": 30, "death_gem_value": 5,  # lluvia de gemas al morir
        "is_boss": True,
    },
}
