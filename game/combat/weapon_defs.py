"""Definiciones de armas (datos de balance).

Para sumar un arma nueva basta con agregar una entrada acá. `kind` elige la
clase que implementa el comportamiento (ver game/combat/weapons.py → WEAPON_KINDS,
que valida que exista); el resto son sus atributos.

Los proyectiles se multiplican por la velocidad de movimiento del jugador
(`Modifiers.move_speed_mult`): como ambos escalan igual, alcanza con que a
velocidad base cada arma supere al jugador por PROJECTILE_SPEED_MARGIN.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from game.core.validation import require, require_non_negative, require_positive
from game.entities.entity_config import PLAYER_SPEED

# Mínimo de (velocidad del proyectil / velocidad del jugador), con cualquier mejora.
PROJECTILE_SPEED_MARGIN = 1.5


@dataclass(frozen=True)
class WeaponDef:
    kind: str
    name: str
    damage: float
    cooldown: float  # s entre disparos (cadencia)
    projectile_speed: float  # px/s
    range: float  # px: radio para elegir objetivo y distancia máxima del proyectil
    projectile_radius: float
    spread: float  # rad entre proyectiles cuando dispara varios (mejora Multidisparo)

    def __post_init__(self) -> None:
        owner = f"arma {self.name!r}"
        require_positive(
            owner,
            damage=self.damage,
            cooldown=self.cooldown,
            projectile_speed=self.projectile_speed,
            range=self.range,
            projectile_radius=self.projectile_radius,
        )
        require_non_negative(owner, spread=self.spread)


WEAPON_DEFS: dict[str, WeaponDef] = {
    "magic_bolt": WeaponDef(
        kind="projectile",
        name="Chispa del alba",
        damage=10,
        cooldown=0.8,
        projectile_speed=520.0,
        range=450.0,
        projectile_radius=5,
        spread=0.2,
    ),
}


def validate_speed_margin(
    defs: Mapping[str, WeaponDef],
    player_speed: float = PLAYER_SPEED,
    margin: float = PROJECTILE_SPEED_MARGIN,
) -> None:
    """Cada arma dispara al menos `margin` veces más rápido que el jugador base."""
    require_positive("armas", margin=margin)
    for wid, d in defs.items():
        require(
            d.projectile_speed >= margin * player_speed,
            f"arma {wid!r}",
            f"projectile_speed tiene que ser >= {margin} x velocidad del jugador ({player_speed})",
        )


validate_speed_margin(WEAPON_DEFS)  # al importar: falla al arrancar, no al disparar
