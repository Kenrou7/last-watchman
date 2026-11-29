"""Mejoras que se ofrecen al subir de nivel (datos de balance).

`effect` elige cómo se aplica (ver game/upgrades.py → EFFECTS) y `value` es lo
que suma cada nivel. Para agregar una mejora: una entrada nueva acá; si el
efecto es nuevo, una función más en EFFECTS.
"""

UPGRADE_DEFS: dict[str, dict] = {
    "damage": {
        "name": "Poder",
        "description": "+20% daño",
        "effect": "damage_mult",
        "value": 0.20,
        "max_level": 5,
    },
    "fire_rate": {
        "name": "Cadencia",
        "description": "+15% velocidad de disparo",
        "effect": "fire_rate_mult",
        "value": 0.15,
        "max_level": 5,
    },
    "move_speed": {
        "name": "Botas",
        "description": "+10% velocidad de movimiento",
        "effect": "move_speed_mult",
        "value": 0.10,
        "max_level": 5,
    },
    "max_hp": {
        "name": "Vitalidad",
        "description": "+20 vida máxima (y cura 20)",
        "effect": "max_hp",
        "value": 20,
        "max_level": 5,
    },
    "pickup": {
        "name": "Imán",
        "description": "+30% radio de recolección",
        "effect": "pickup_mult",
        "value": 0.30,
        "max_level": 5,
    },
    "projectiles": {
        "name": "Multidisparo",
        "description": "+1 proyectil por disparo",
        "effect": "extra_projectiles",
        "value": 1,
        "max_level": 5,
    },
}
