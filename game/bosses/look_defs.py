"""Aspecto de los jefes: siluetas, rasgos y semillas (datos). Lógica en game/bosses/looks.py."""

import math

from game.core.validation import require

# Aspecto (game/bosses/looks.py; dibujo en game/render/art/boss_*.py). Los jefes comunes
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


def _validate() -> None:
    validate_shapes(BOSS_SHAPES)
    validate_shapes(SPECIAL_SHAPES)
    require(not set(BOSS_SHAPES) & set(SPECIAL_SHAPES), "jefes", "silueta común y especial")
    require(TRAIT_VARIANTS >= 2, "jefes", "TRAIT_VARIANTS < 2")
    validate_special_stride(SPECIAL_STRIDE, special_combinations())


_validate()
