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

from game.bosses.boss_types import PATTERN_NAMES, BossScalingDef, BossTierDef, PatternDef
from game.core.validation import require, require_known, require_positive
from game.render import palette
from game.world import wave_defs

BOSS_KIND = "boss"  # `Enemy.kind` del jefe: sus datos están en su BossSpec, no en ENEMY_DEFS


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
    special = [t.every for t in TIERS[:-1]]
    require(all(e % special[-1] == 0 for e in special), "jefes", "every especiales no múltiplos")


_validate()
