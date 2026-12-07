"""Aspecto de cada jefe: silueta y rasgos (carta 38). Sale solo del número de nivel.

- Jefes comunes: silueta de `BOSS_SHAPES` por bloques (dos seguidos nunca la
  comparten) y rasgos de su propia semilla. Pueden repetirse entre jefes lejanos.
- Jefes especiales (super jefe, mega jefe, divinidad: múltiplos de 50): silueta de
  `SPECIAL_SHAPES`, que ningún común usa, y una combinación de silueta y rasgos
  que no se repite. Pasadas todas las combinaciones (más allá del nivel 36.000),
  cada vuelta suma un matiz de color (`tone`) distinto: el aspecto sigue siendo único.

Usa semillas propias: no altera el nombre, el color ni los stats del jefe.
"""

import random
from dataclasses import dataclass

from game.bosses import boss_defs, look_defs
from game.bosses.look_defs import SPECIAL_SHAPES, TRAIT_NAMES, TRAIT_VARIANTS
from game.core.validation import require
from game.world import wave_defs
from game.world.waves import is_boss_level


@dataclass(frozen=True)
class Traits:
    """Variante de cada rasgo, en [0, TRAIT_VARIANTS). Cada silueta los interpreta."""

    horns: int = 0  # cuernos o púas en la cabeza
    eyes: int = 0  # ojos: rendijas, cuencas o tres ojos
    limbs: int = 0  # brazos, garras, tentáculos o arma
    marks: int = 0  # marcas del torso: costillas, runa o tajos
    build: int = 0  # proporciones: normal, ancho y bajo, alto y flaco

    def __post_init__(self) -> None:
        for name in TRAIT_NAMES:
            value = getattr(self, name)
            require(0 <= value < TRAIT_VARIANTS, "rasgos de jefe", f"{name} fuera de rango")


@dataclass(frozen=True)
class BossLook:
    shape: str  # BOSS_SHAPES o SPECIAL_SHAPES
    traits: Traits
    tone: int = 0  # vuelta de las combinaciones especiales (0 = color tal cual)


def is_special_level(level: int) -> bool:
    """Nivel de jefe especial: lo divide el `every` de alguna categoría mayor a la común."""
    return is_boss_level(level) and level > 0 and level % _special_every() == 0


def look_for_level(level: int) -> BossLook:
    if not is_boss_level(level) or level <= 0:
        raise ValueError(f"el nivel {level} no es de jefe")
    if is_special_level(level):
        return _special_look(level // _special_every() - 1)
    rng = random.Random(level * look_defs.BOSS_LOOK_SALT)
    traits = Traits(*(rng.randrange(TRAIT_VARIANTS) for _ in TRAIT_NAMES))
    return BossLook(shape_for_level(level), traits)


def shape_for_level(level: int) -> str:
    """Silueta común que le toca al nivel por bloques (los especiales usan otra)."""
    if not is_boss_level(level) or level <= 0:
        raise ValueError(f"el nivel {level} no es de jefe")
    block, pos = divmod(level // wave_defs.BOSS_EVERY - 1, len(look_defs.BOSS_SHAPES))
    return look_defs.BOSS_SHAPES[_block_order(block)[pos]]


def _special_look(k: int) -> BossLook:
    """El especial número k (0 = nivel 50): una combinación distinta por especial."""
    total = look_defs.special_combinations()
    tone, index = divmod(k, total)
    index = (index * look_defs.SPECIAL_STRIDE) % total
    index, shape = divmod(index, len(SPECIAL_SHAPES))
    digits = []
    for _ in TRAIT_NAMES:
        index, digit = divmod(index, TRAIT_VARIANTS)
        digits.append(digit)
    return BossLook(SPECIAL_SHAPES[shape], Traits(*digits), tone)


def _special_every() -> int:
    return boss_defs.TIERS[-2].every


def _block_order(block: int) -> list[int]:
    """Orden de las siluetas en un bloque, sin repetir la última del bloque anterior."""
    order = _shuffled(block)
    if block > 0 and order[0] == _shuffled(block - 1)[-1]:
        # Cambiar los dos primeros no toca el último (hay >= 3): el arreglo no se encadena.
        order[0], order[1] = order[1], order[0]
    return order


def _shuffled(block: int) -> list[int]:
    order = list(range(len(look_defs.BOSS_SHAPES)))
    random.Random((block + 1) * look_defs.BOSS_SHAPE_SALT).shuffle(order)
    return order
