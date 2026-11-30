"""Tipos de enemigo (datos de balance).

hp: vida base (se multiplica por `hp_mult` de la oleada; el jefe no).
xp: valor de la gema que suelta al morir.
coin_chance / coins: probabilidad de soltar monedas al morir y cuántas.
death_gems / death_gem_value: lluvia de gemas en anillo al morir (jefe) en vez
de la gema única de `xp`.
ranged: ataque a distancia opcional (game/attack_defs.py); si lo tiene, se
mueve según el ataque y no según `movement`.
movement: comportamiento de movimiento (game/movement_defs.py).
"""

from dataclasses import dataclass

from game import palette
from game.attack_defs import RangedAttackDef
from game.movement_defs import (
    ChargeDef,
    ChaseDef,
    InterceptDef,
    MovementDef,
    SurroundDef,
)
from game.validation import (
    require,
    require_non_negative,
    require_positive,
    require_probability,
)


@dataclass(frozen=True)
class EnemyDef:
    name: str
    hp: float
    speed: float
    radius: float
    damage: int
    xp: int
    color: tuple[int, int, int]  # tono principal del sprite, de game/palette.py
    sprite: str  # silueta en game/sprites.py
    coin_chance: float = 0.0
    coins: int = 0
    death_gems: int = 0
    death_gem_value: int = 0
    is_boss: bool = False
    ranged: RangedAttackDef | None = None
    movement: MovementDef = ChaseDef()

    def __post_init__(self) -> None:
        owner = f"enemigo {self.name!r}"
        require_positive(owner, hp=self.hp, radius=self.radius)
        require_non_negative(
            owner, speed=self.speed, damage=self.damage, xp=self.xp, death_gems=self.death_gems
        )
        require_probability(owner, "coin_chance", self.coin_chance)
        require(self.coin_chance == 0 or self.coins >= 1, owner, "coin_chance > 0 sin coins")
        require(
            self.death_gems == 0 or self.death_gem_value >= 1,
            owner,
            "death_gems > 0 sin death_gem_value",
        )
        require(
            len(self.color) == 3 and all(0 <= c <= 255 for c in self.color),
            owner,
            f"color inválido: {self.color}",
        )


# Rodeo de los enemigos comunes: cada uno entra por su propio ángulo, no en fila.
SURROUND = SurroundDef(radius=250, ratio=0.9)

ENEMY_DEFS: dict[str, EnemyDef] = {
    "basic": EnemyDef(
        name="Esqueleto",
        hp=20,
        speed=110.0,
        radius=14,
        damage=12,
        xp=1,
        color=palette.BONE,
        sprite="skeleton",
        coin_chance=0.10,
        coins=1,
        movement=SURROUND,
    ),
    "fast": EnemyDef(
        name="Murciélago",
        hp=6,
        speed=320.0,
        radius=11,
        damage=7,
        xp=1,
        color=palette.BAT_VIOLET,
        sprite="bat",
        coin_chance=0.08,
        coins=1,
        movement=SURROUND,
    ),
    "wolf": EnemyDef(
        name="Lobo espectral",
        hp=12,
        speed=250.0,  # más lento que el jugador (300): si cambiás de dirección, lo dejás atrás
        radius=13,
        damage=10,
        xp=2,
        color=palette.WOLF_SPECTRAL,
        sprite="wolf",
        coin_chance=0.12,
        coins=1,
        movement=InterceptDef(lead_time=0.8, max_lead=260),
    ),
    "tank": EnemyDef(
        name="Gólem de lápidas",
        hp=90,
        speed=65.0,
        radius=22,
        damage=22,
        xp=4,
        color=palette.GOLEM_STONE,
        sprite="golem",
        coin_chance=0.50,
        coins=2,
        movement=ChargeDef(
            trigger_range=300,
            windup=0.6,
            speed=560.0,
            distance=420,
            stun=1.0,
            cooldown=2.5,
            approach=SURROUND,
        ),
    ),
    "archer": EnemyDef(
        name="Arquero esqueleto",
        hp=14,
        speed=120.0,
        radius=14,
        damage=8,
        xp=2,
        color=palette.BONE_SHADE,
        sprite="archer",
        coin_chance=0.15,
        coins=1,
        ranged=RangedAttackDef(
            pattern="aimed",
            cooldown=2.2,
            windup=0.5,
            speed=230.0,  # más lento que el jugador (300): se esquiva
            damage=10,
            radius=6,
            max_distance=750,
            trigger_range=520,
            preferred_distance=340,
            distance_slack=50,
        ),
    ),
    "boss": EnemyDef(
        name="Lich",
        hp=2500,
        speed=85.0,
        radius=56,
        damage=30,
        xp=0,
        color=palette.LICH_ROBE,
        sprite="lich",
        coin_chance=1.0,
        coins=25,
        death_gems=30,
        death_gem_value=5,
        is_boss=True,
        ranged=RangedAttackDef(
            pattern="ring",
            cooldown=6.0,
            windup=0.9,
            speed=210.0,
            damage=15,
            radius=8,
            max_distance=900,
            trigger_range=800,
            needs_sight=False,
            count=14,
        ),
    ),
}
