"""Élites: afijos, cuándo aparecen y qué sueltan (datos de balance).

Un élite es un enemigo común con uno o más afijos. Los jefes nunca reciben
afijos (sus habilidades son los patrones de game/bosses/boss_defs.py). La lógica que
aplica cada efecto está en game/entities/elites.py.

AFFIX_DEFS: id → afijo. `effect` trae los parámetros de su efecto (una
dataclass por tipo de efecto); `unlock_level` es el primer nivel de juego en
el que puede salir.
ELITE_TIERS: desde qué nivel de juego rige cada fila (como game/world/wave_defs.py):
probabilidad de que un enemigo salga élite y máximo de afijos por élite.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from game.core.validation import require, require_positive, require_probability
from game.render import palette


@dataclass(frozen=True)
class ArmoredDef:
    """Recibe `damage_taken` del daño (0.6 = 40 % menos)."""

    damage_taken: float

    def __post_init__(self) -> None:
        require(0 < self.damage_taken < 1, "afijo blindado", "damage_taken fuera de (0, 1)")


@dataclass(frozen=True)
class SwiftDef:
    """Velocidad × `speed_mult`, sin pasar el tope de velocidad del nivel (ScalingDef)."""

    speed_mult: float

    def __post_init__(self) -> None:
        require(self.speed_mult > 1, "afijo veloz", "speed_mult debe ser > 1")


@dataclass(frozen=True)
class ExplosiveDef:
    """Al morir deja un aviso de `radius` px; a los `fuse` s explota.

    Daño = daño de contacto del enemigo × `damage_mult`. `flash`: s que se ve
    la explosión después del daño.
    """

    radius: float
    fuse: float
    damage_mult: float
    flash: float

    def __post_init__(self) -> None:
        require_positive(
            "afijo explosivo",
            radius=self.radius,
            fuse=self.fuse,
            damage_mult=self.damage_mult,
            flash=self.flash,
        )


@dataclass(frozen=True)
class RegenDef:
    """Cura `heal_rate` de su vida máxima por segundo tras `delay` s sin recibir daño."""

    heal_rate: float
    delay: float

    def __post_init__(self) -> None:
        require_positive("afijo regenerante", heal_rate=self.heal_rate, delay=self.delay)


@dataclass(frozen=True)
class SplitterDef:
    """Al morir se parte en `children` copias chicas (que no heredan este afijo)."""

    children: int
    hp_mult: float  # de la vida máxima del padre
    radius_mult: float
    xp_mult: float

    def __post_init__(self) -> None:
        owner = "afijo divisor"
        require(self.children >= 1, owner, "children debe ser >= 1")
        require(0 < self.hp_mult <= 1, owner, "hp_mult fuera de (0, 1]")
        require(0 < self.radius_mult <= 1, owner, "radius_mult fuera de (0, 1]")
        require(0 <= self.xp_mult <= 1, owner, "xp_mult fuera de [0, 1]")


@dataclass(frozen=True)
class VampiricDef:
    """Al dañar al jugador cura `heal` de su vida máxima."""

    heal: float

    def __post_init__(self) -> None:
        require(0 < self.heal <= 1, "afijo vampírico", "heal fuera de (0, 1]")


AffixEffect = ArmoredDef | SwiftDef | ExplosiveDef | RegenDef | SplitterDef | VampiricDef


@dataclass(frozen=True)
class AffixDef:
    name: str
    unlock_level: int
    color: tuple[int, int, int]  # anillo del aura, de game/render/palette.py
    effect: AffixEffect

    def __post_init__(self) -> None:
        owner = f"afijo {self.name!r}"
        require(self.unlock_level >= 1, owner, "unlock_level debe ser >= 1")
        require(
            len(self.color) == 3 and all(0 <= c <= 255 for c in self.color),
            owner,
            f"color inválido: {self.color}",
        )


@dataclass(frozen=True)
class EliteTierDef:
    level: int
    chance: float  # probabilidad de que un enemigo común salga élite
    max_affixes: int

    def __post_init__(self) -> None:
        owner = f"élites nivel={self.level}"
        require(self.level >= 1, owner, "level debe ser >= 1")
        require_probability(owner, "chance", self.chance)
        require(self.max_affixes >= 1, owner, "max_affixes debe ser >= 1")


@dataclass(frozen=True)
class EliteLootDef:
    """Botín extra por afijo: gemas de su XP y monedas seguras."""

    gems_per_affix: int
    coins_per_affix: int

    def __post_init__(self) -> None:
        require(self.gems_per_affix >= 1, "botín de élite", "gems_per_affix debe ser >= 1")
        require(self.coins_per_affix >= 1, "botín de élite", "coins_per_affix debe ser >= 1")


AFFIX_DEFS: dict[str, AffixDef] = {
    "armored": AffixDef("Blindado", 15, palette.AFFIX_ARMORED, ArmoredDef(damage_taken=0.6)),
    "swift": AffixDef("Veloz", 15, palette.AFFIX_SWIFT, SwiftDef(speed_mult=1.35)),
    "regen": AffixDef("Regenerante", 20, palette.AFFIX_REGEN, RegenDef(heal_rate=0.12, delay=2.0)),
    "vampiric": AffixDef("Vampírico", 25, palette.AFFIX_VAMPIRIC, VampiricDef(heal=0.3)),
    "explosive": AffixDef(
        "Explosivo",
        30,
        palette.AFFIX_EXPLOSIVE,
        ExplosiveDef(radius=90, fuse=0.8, damage_mult=1.5, flash=0.2),
    ),
    "splitter": AffixDef(
        "Divisor",
        35,
        palette.AFFIX_SPLITTER,
        SplitterDef(children=2, hp_mult=0.35, radius_mult=0.75, xp_mult=0.5),
    ),
}

ELITE_TIERS: list[EliteTierDef] = [
    EliteTierDef(level=15, chance=0.04, max_affixes=1),
    EliteTierDef(level=40, chance=0.06, max_affixes=2),
    EliteTierDef(level=100, chance=0.08, max_affixes=3),
]

ELITE_LOOT = EliteLootDef(gems_per_affix=2, coins_per_affix=2)

MAX_ELITES = 12  # élites vivos a la vez: rendimiento y legibilidad


def validate_tiers(tiers: Sequence[EliteTierDef], affixes: dict[str, AffixDef]) -> None:
    """Niveles crecientes y, en cada fila, al menos `max_affixes` afijos desbloqueados."""
    levels = [t.level for t in tiers]
    require(levels == sorted(set(levels)), "élites", f"niveles no crecientes: {levels}")
    for t in tiers:
        unlocked = sum(1 for a in affixes.values() if a.unlock_level <= t.level)
        require(
            unlocked >= t.max_affixes,
            f"élites nivel={t.level}",
            f"pide {t.max_affixes} afijos y hay {unlocked} desbloqueados",
        )


validate_tiers(ELITE_TIERS, AFFIX_DEFS)
require(MAX_ELITES >= 1, "élites", "MAX_ELITES debe ser >= 1")
