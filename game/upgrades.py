"""Mejoras: modificadores del jugador, efectos y tiradas. Sin dibujado."""

import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from game.upgrade_defs import UPGRADE_DEFS, UpgradeDef
from game.validation import require_known

if TYPE_CHECKING:
    from game.player import Player


@dataclass
class Modifiers:
    """Multiplicadores que leen las armas y el resto de la lógica."""

    damage_mult: float = 1.0
    fire_rate_mult: float = 1.0
    move_speed_mult: float = 1.0
    pickup_mult: float = 1.0
    extra_projectiles: int = 0


def _damage(player: "Player", mods: Modifiers, v: float) -> None:
    mods.damage_mult += v


def _fire_rate(player: "Player", mods: Modifiers, v: float) -> None:
    mods.fire_rate_mult += v


def _pickup(player: "Player", mods: Modifiers, v: float) -> None:
    mods.pickup_mult += v


def _projectiles(player: "Player", mods: Modifiers, v: float) -> None:
    mods.extra_projectiles += int(v)


def _move_speed(player: "Player", mods: Modifiers, v: float) -> None:
    mods.move_speed_mult += v
    player.speed = player.base_speed * mods.move_speed_mult


def _max_hp(player: "Player", mods: Modifiers, v: float) -> None:
    player.max_hp += int(v)
    player.hp = min(player.max_hp, player.hp + int(v))


Effect = Callable[["Player", Modifiers, float], None]

EFFECTS: dict[str, Effect] = {
    "damage_mult": _damage,
    "fire_rate_mult": _fire_rate,
    "move_speed_mult": _move_speed,
    "max_hp": _max_hp,
    "pickup_mult": _pickup,
    "extra_projectiles": _projectiles,
}


UpgradeDefs = Mapping[str, UpgradeDef]


def validate_effects(defs: UpgradeDefs) -> None:
    """Cada mejora usa un efecto que existe en EFFECTS."""
    for uid, d in defs.items():
        require_known(f"mejora {uid!r}", "effect", d.effect, EFFECTS)


validate_effects(UPGRADE_DEFS)  # al importar: falla al arrancar, no al elegir la mejora


def available_upgrades(levels: dict[str, int], defs: UpgradeDefs = UPGRADE_DEFS) -> list[str]:
    return [uid for uid, d in defs.items() if levels.get(uid, 0) < d.max_level]


def roll_offer(
    rng: random.Random, levels: dict[str, int], n: int, defs: UpgradeDefs = UPGRADE_DEFS
) -> list[str]:
    """Hasta n mejoras distintas, ninguna al máximo."""
    pool = available_upgrades(levels, defs)
    return rng.sample(pool, min(n, len(pool)))


def apply_upgrade(
    uid: str,
    player: "Player",
    mods: Modifiers,
    levels: dict[str, int],
    defs: UpgradeDefs = UPGRADE_DEFS,
) -> None:
    d = defs[uid]
    if levels.get(uid, 0) >= d.max_level:
        raise ValueError(f"La mejora {uid} ya está al máximo")
    EFFECTS[d.effect](player, mods, d.value)
    levels[uid] = levels.get(uid, 0) + 1
