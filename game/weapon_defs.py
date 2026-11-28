"""Definiciones de armas (datos de balance).

Para sumar un arma nueva basta con agregar una entrada acá. `kind` elige la
clase que implementa el comportamiento (ver game/weapons.py → WEAPON_KINDS);
el resto son sus atributos.
"""

WEAPON_DEFS: dict[str, dict] = {
    "magic_bolt": {
        "kind": "projectile",
        "name": "Proyectil mágico",
        "damage": 10,
        "cooldown": 0.8,           # s entre disparos (cadencia)
        "projectile_speed": 520.0,  # px/s
        "range": 450.0,            # px: radio para elegir objetivo y distancia máxima del proyectil
        "projectile_radius": 5,
        "spread": 0.2,             # rad entre proyectiles cuando dispara varios (mejora Multidisparo)
    },
}
