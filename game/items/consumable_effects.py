"""Efectos de los consumibles: bengala, agua bendita, frasco de aceite y tónico. Sin dibujado.

Igual que las habilidades (game/skills/effects.py): cada efecto es una función
`(params, ctx) -> bool` en CONSUMABLE_EFFECTS, elegida por `ConsumableDef.effect`.
Devuelve si el consumible se usó: si no, no se gasta. Reusan el campo de las
habilidades (`SkillField`): sus charcos, explosiones y destellos.

El jefe recibe el daño pero es inmune a la ralentización, como al aturdimiento.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from game.combat.weapons import LineOfSight, nearest_enemy
from game.core.validation import require_known
from game.entities.enemy import Enemy
from game.entities.player import Player
from game.items.consumable_defs import (
    CONSUMABLE_DEFS,
    ConsumableDef,
    FlareParams,
    HolyWaterParams,
    OilParams,
    TonicParams,
)
from game.skills.effects import Puddle, SkillField, in_radius


@dataclass(frozen=True)
class ConsumableContext:
    """Lo que un consumible lee del estado al usarse."""

    player: Player
    enemies: Sequence[Enemy]
    boss: Enemy | None
    sees: LineOfSight
    field: SkillField


def _flare(p: FlareParams, ctx: ConsumableContext) -> bool:
    """Siempre se usa (aunque no haya nadie): daño y ralentización alrededor del jugador."""
    x, y = ctx.player.x, ctx.player.y
    for e in in_radius(ctx.enemies, x, y, p.radius):
        e.take_damage(p.damage)
        if e is not ctx.boss:
            e.slow_for(p.slow_time, p.slow_factor)
    ctx.field.flash("flare", ((x, y),), p.radius)
    return True


def _holy_water(p: HolyWaterParams, ctx: ConsumableContext) -> bool:
    """Siempre se usa: un charco bendito en los pies del jugador."""
    x, y = ctx.player.x, ctx.player.y
    puddle = Puddle(x, y, p.radius, p.dps * p.tick, p.tick, p.duration, kind="holy")
    ctx.field.puddles.append(puddle)
    return True


def _oil(p: OilParams, ctx: ConsumableContext) -> bool:
    """Explota sobre el enemigo más cercano a la vista; sin ninguno al alcance no se gasta."""
    x, y = ctx.player.x, ctx.player.y
    target = nearest_enemy(x, y, ctx.enemies, p.range, ctx.sees)
    if target is None:
        return False
    ctx.field.blast(ctx.enemies, target.x, target.y, p.radius, p.damage)
    return True


def _tonic(p: TonicParams, ctx: ConsumableContext) -> bool:
    """Cura una fracción de la vida máxima; con la vida llena no se gasta."""
    player = ctx.player
    if player.hp >= player.max_hp:
        return False
    player.heal(round(player.max_hp * p.heal_fraction))
    return True


ConsumableEffect = Callable[[Any, ConsumableContext], bool]

CONSUMABLE_EFFECTS: dict[str, ConsumableEffect] = {
    "flare": _flare,
    "holy_water": _holy_water,
    "oil": _oil,
    "tonic": _tonic,
}


def validate_effects(defs: dict[str, ConsumableDef]) -> None:
    """Cada consumible usa un efecto que existe en CONSUMABLE_EFFECTS."""
    for kind, d in defs.items():
        require_known(f"consumible {kind!r}", "effect", d.effect, CONSUMABLE_EFFECTS)


validate_effects(CONSUMABLE_DEFS)  # al importar: falla al arrancar, no al usarlo
