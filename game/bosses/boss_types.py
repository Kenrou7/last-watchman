"""Tipos de las definiciones de jefes (game/bosses/boss_defs.py), con su validación."""

from dataclasses import dataclass

from game.core.validation import require, require_known, require_non_negative, require_positive
from game.i18n import require_keys, t
from game.render.palette import Color

PATTERN_NAMES = ("ring", "burst", "charge", "summon", "zone", "beam")


@dataclass(frozen=True)
class PatternDef:
    windup: float  # s de aviso antes del efecto
    cooldown: float  # s entre el fin del patrón y el próximo de ese slot
    damage: int = 0
    count: int = 1
    speed: float = 0.0  # px/s del proyectil o de la embestida
    radius: float = 0.0  # px: proyectil, zona, círculo de invocación o medio ancho del rayo
    distance: float = 0.0  # px: alcance del proyectil, embestida, separación de zonas/súbditos
    spread: float = 0.0  # rad: abanico de la ráfaga
    duration: float = 0.0  # s activo después del aviso (zona, rayo)
    length: float = 0.0  # px del rayo
    turn: float = 0.0  # rad/s del rayo

    def check(self, name: str) -> None:
        owner = f"patrón de jefe {name!r}"
        require_positive(owner, windup=self.windup, cooldown=self.cooldown, count=self.count)
        require_non_negative(owner, damage=self.damage, spread=self.spread)
        needs = {
            "ring": ("speed", "radius", "distance"),
            "burst": ("speed", "radius", "distance"),
            "charge": ("speed", "distance"),
            "summon": ("radius", "distance"),
            "zone": ("radius", "distance", "duration"),
            "beam": ("radius", "duration", "length", "turn"),
        }[name]
        require_positive(owner, **{field: getattr(self, field) for field in needs})


@dataclass(frozen=True)
class BossTierDef:
    label: str  # id interno ("Jefe", "Super jefe"…): mensajes de validación y música
    key: str  # su nombre visible es el texto `boss.tier.<key>` (game/i18n)
    every: int  # niveles múltiplos de esto son de esta categoría (gana el mayor)
    hp: float  # vida en el nivel `BOSS_EVERY`; después escala con BOSS_SCALING
    damage: int  # daño de contacto base
    speed: float
    radius: float
    slots: int
    set_size: int
    phases: tuple[float, ...]
    tempo: float
    patterns: tuple[str, ...]
    titles: tuple[str, ...]  # claves `boss.title.<x>`; nombre = título + lugar
    places: tuple[str, ...]  # claves `boss.place.<x>`; "" = solo el título ("Archilich")
    robes: tuple[Color, ...]  # color de túnica: uno por jefe
    crown: bool = False
    wings: int = 0  # pares de alas
    halo: bool = False
    coins: int = 0
    death_gems: int = 0
    death_gem_value: int = 1
    # Ritmo de los enemigos comunes durante la pelea: 1 = el del nivel, 0 = no aparece
    # nadie. Los súbditos del jefe (patrón summon) no cuentan.
    spawn_rate: float = 0.0

    def __post_init__(self) -> None:
        owner = f"categoría de jefe {self.label!r}"
        require_positive(
            owner,
            every=self.every,
            hp=self.hp,
            speed=self.speed,
            radius=self.radius,
            slots=self.slots,
            tempo=self.tempo,
            death_gem_value=self.death_gem_value,
        )
        require_non_negative(
            owner, damage=self.damage, wings=self.wings, coins=self.coins, gems=self.death_gems
        )
        for name in self.patterns:
            require_known(owner, "patrón", name, PATTERN_NAMES)
        require(
            self.slots < self.set_size <= len(set(self.patterns)),
            owner,
            "hace falta slots < set_size <= patrones distintos",
        )
        require(
            all(0 < t < 1 for t in self.phases) and list(self.phases) == sorted(self.phases)[::-1],
            owner,
            "phases: umbrales en (0, 1), de mayor a menor",
        )
        require(bool(self.titles) and bool(self.places) and bool(self.robes), owner, "sin nombres")
        require(0 <= self.spawn_rate <= 1, owner, "spawn_rate fuera de [0, 1]")
        require_keys(
            owner,
            (
                f"boss.tier.{self.key}",
                *(f"boss.title.{x}" for x in self.titles),
                *(f"boss.place.{x}" for x in self.places if x),
            ),
        )

    @property
    def name(self) -> str:
        """Nombre visible de la categoría, en el idioma activo."""
        return t(f"boss.tier.{self.key}")


@dataclass(frozen=True)
class BossScalingDef:
    """Multiplicador de vida y daño del jefe: 1 + per_level * (nivel - BOSS_EVERY)."""

    hp_per_level: float
    damage_per_level: float

    def __post_init__(self) -> None:
        require_non_negative(
            "escalado de jefes",
            hp_per_level=self.hp_per_level,
            damage_per_level=self.damage_per_level,
        )
