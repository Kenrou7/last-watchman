"""Jefes por nivel: categorías, patrones de ataque y escalado (datos de balance).

Cada nivel múltiplo de `wave_defs.BOSS_EVERY` tiene un jefe propio, generado en
game/bosses/gen.py con una semilla que sale solo del número de nivel. La
categoría es la de mayor `every` que divide al nivel (el 100 es mega jefe, no jefe).

Cada categoría suma complejidad:
  slots:    patrones corriendo a la vez;
  set_size: patrones distintos por fase (siempre más que `slots`);
  phases:   umbrales de vida (fracción de la vida máxima) donde cambia el set;
  tempo:    > 1 acorta los cooldowns y acelera proyectiles y rayos. El aviso
            (`windup`) no cambia: siempre se llega a leer.

Patrones (lógica en game/bosses/patterns.py, por nombre):
  ring:   `count` proyectiles en anillo; el primero va al jugador.
  burst:  ráfaga dirigida: `count` proyectiles en abanico de `spread` rad.
  charge: embestida en línea recta a `speed` px/s hasta `distance` px; el daño
          es el de contacto del jefe.
  summon: `count` súbditos a `distance` px del jefe (círculos de aviso de `radius`).
  zone:   `count` zonas de `radius` px (una sobre el jugador, el resto a
          `distance` px de él); dañan durante `duration` s después del aviso.
  beam:   rayo de `length` px y medio ancho `radius` que gira `turn` rad/s
          durante `duration` s.
"""

import math
from dataclasses import dataclass

from game.core.validation import require, require_known, require_non_negative, require_positive
from game.i18n import require_keys, t
from game.render import palette
from game.render.palette import Color
from game.world import wave_defs

BOSS_KIND = "boss"  # `Enemy.kind` del jefe: sus datos están en su BossSpec, no en ENEMY_DEFS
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


PATTERNS: dict[str, PatternDef] = {
    "ring": PatternDef(
        windup=0.9, cooldown=4.0, damage=15, count=14, speed=210.0, radius=8, distance=900
    ),
    "burst": PatternDef(
        windup=0.6,
        cooldown=3.0,
        damage=12,
        count=5,
        speed=260.0,
        radius=7,
        distance=900,
        spread=0.6,
    ),
    "charge": PatternDef(windup=0.8, cooldown=4.5, speed=620.0, distance=520),
    "summon": PatternDef(windup=1.0, cooldown=7.0, count=4, radius=24, distance=150),
    "zone": PatternDef(
        windup=1.1, cooldown=5.0, damage=20, count=3, radius=70, distance=170, duration=0.4
    ),
    "beam": PatternDef(
        windup=1.2, cooldown=8.0, damage=18, radius=14, duration=3.0, length=520, turn=1.1
    ),
}

_BASIC_PATTERNS = ("ring", "burst", "charge", "summon", "zone")

# De mayor a menor `every`: la primera que divide al nivel es su categoría.
TIERS: tuple[BossTierDef, ...] = (
    BossTierDef(
        label="Divinidad",
        key="divine",
        spawn_rate=0.0,
        every=500,
        hp=30000,
        damage=50,
        speed=115.0,
        radius=76,
        slots=3,
        set_size=4,
        phases=(0.66, 0.33),
        tempo=1.5,
        patterns=(*_BASIC_PATTERNS, "beam"),
        titles=("god", "goddess", "deity"),
        places=("last_night", "endless_wake", "dawnless_mist"),
        robes=palette.BOSS_ROBES_DIVINE,
        crown=True,
        wings=2,
        halo=True,
        coins=400,
        death_gems=60,
        death_gem_value=50,
    ),
    BossTierDef(
        label="Mega jefe",
        key="mega",
        spawn_rate=0.0,
        every=100,
        hp=12000,
        damage=42,
        speed=105.0,
        radius=68,
        slots=2,
        set_size=3,
        phases=(0.66, 0.33),
        tempo=1.3,
        patterns=(*_BASIC_PATTERNS, "beam"),
        titles=("archlich", "lich_king", "necromancer"),
        places=("", "necropolis", "black_sepulchre"),
        robes=palette.BOSS_ROBES_MEGA,
        crown=True,
        wings=1,
        halo=True,
        coins=120,
        death_gems=50,
        death_gem_value=20,
    ),
    BossTierDef(
        label="Super jefe",
        key="super",
        spawn_rate=0.05,
        every=50,
        hp=6000,
        damage=36,
        speed=95.0,
        radius=62,
        slots=1,
        set_size=3,
        phases=(0.5,),
        tempo=1.15,
        patterns=_BASIC_PATTERNS,
        titles=("lord", "baron", "count"),
        places=("ossuaries", "deep_crypts", "graveyard"),
        robes=palette.BOSS_ROBES_SUPER,
        crown=True,
        wings=1,
        coins=60,
        death_gems=40,
        death_gem_value=10,
    ),
    BossTierDef(
        label="Jefe",
        key="boss",
        spawn_rate=0.1,
        every=10,
        hp=2500,
        damage=30,
        speed=85.0,
        radius=56,
        slots=1,
        set_size=2,
        phases=(),
        tempo=1.0,
        patterns=_BASIC_PATTERNS,
        titles=("warden", "jailer", "sentinel", "keeper"),
        places=("crypt", "ossuary", "tombstones", "mausoleum"),
        robes=palette.BOSS_ROBES,
        coins=25,
        death_gems=30,
        death_gem_value=5,
    ),
)

BOSS_SCALING = BossScalingDef(hp_per_level=0.1, damage_per_level=0.03)
# Semilla del jefe = nivel * esto. Cambiarla cambia los jefes de todos los niveles.
BOSS_SEED_SALT = 22_000_003
SIZE_JITTER = 0.1  # ± fracción del radio: jefes de la misma categoría no miden igual
# Aspecto (game/bosses/looks.py; dibujo en game/art_boss_*.py). Los jefes comunes
# van en bloques de len(BOSS_SHAPES) seguidos que usan cada silueta una vez, en un
# orden que sale de BOSS_SHAPE_SALT: dos jefes seguidos nunca comparten silueta.
BOSS_SHAPES = ("wraith", "mummy", "bone_golem", "naga", "ooze", "ghoul", "vampire")
BOSS_SHAPE_SALT = 7_000_013
# Siluetas solo de jefes especiales (super jefe, mega jefe y divinidad): ningún
# jefe común las usa, y cada especial tiene una combinación propia de silueta y rasgos.
SPECIAL_SHAPES = ("dracolich", "death_knight", "archlich")
# Rasgos que varían dentro de una silueta, cada uno con TRAIT_VARIANTS opciones.
TRAIT_NAMES = ("horns", "eyes", "limbs", "marks", "build")
TRAIT_VARIANTS = 3
BOSS_LOOK_SALT = 31_000_037  # rasgos de los jefes comunes
# El especial número k usa la combinación (k * SPECIAL_STRIDE) % combinaciones:
# coprimo con ese total, recorre todas sin repetir; si no es múltiplo de la
# cantidad de siluetas especiales, dos especiales seguidos cambian de silueta.
SPECIAL_STRIDE = 589
INTRO_TIME = 3.0  # s del aviso de entrada en pantalla
FIRST_ATTACK = 1.5  # s hasta el primer patrón; cada slot siguiente espera `SLOT_STAGGER` más
SLOT_STAGGER = 0.8
MAX_SPEED = 290.0  # px/s: los jefes nunca alcanzan al jugador (300)


def _validate() -> None:
    for name in PATTERN_NAMES:
        require_known("patrones de jefe", "patrón", name, PATTERNS)
        PATTERNS[name].check(name)
    everys = [t.every for t in TIERS]
    require(everys == sorted(everys, reverse=True), "jefes", "TIERS de mayor a menor every")
    require(everys[-1] == wave_defs.BOSS_EVERY, "jefes", "la última categoría va cada BOSS_EVERY")
    require(all(t.speed <= MAX_SPEED for t in TIERS), "jefes", "un jefe más rápido que MAX_SPEED")
    require_positive(
        "jefes",
        INTRO_TIME=INTRO_TIME,
        FIRST_ATTACK=FIRST_ATTACK,
    )
    require(0 <= SIZE_JITTER < 1, "jefes", "SIZE_JITTER fuera de [0, 1)")
    validate_shapes(BOSS_SHAPES)
    validate_shapes(SPECIAL_SHAPES)
    require(not set(BOSS_SHAPES) & set(SPECIAL_SHAPES), "jefes", "silueta común y especial")
    require(TRAIT_VARIANTS >= 2, "jefes", "TRAIT_VARIANTS < 2")
    validate_special_stride(SPECIAL_STRIDE, special_combinations())
    special = [t.every for t in TIERS[:-1]]
    require(all(e % special[-1] == 0 for e in special), "jefes", "every especiales no múltiplos")


def special_combinations() -> int:
    """Combinaciones de silueta especial y rasgos: especiales distintos por vuelta."""
    return len(SPECIAL_SHAPES) * TRAIT_VARIANTS ** len(TRAIT_NAMES)


def validate_special_stride(stride: int, combinations: int) -> None:
    require(math.gcd(stride, combinations) == 1, "jefes", "SPECIAL_STRIDE repetiría especiales")
    require(stride % len(SPECIAL_SHAPES) != 0, "jefes", "SPECIAL_STRIDE repetiría silueta")


def validate_shapes(shapes: tuple[str, ...]) -> None:
    # Con menos de 3, el arreglo entre bloques (game/bosses/gen.py) movería el último.
    require(len(shapes) >= 3, "jefes", "hacen falta al menos 3 siluetas")
    require(len(set(shapes)) == len(shapes), "jefes", "siluetas repetidas")


_validate()
