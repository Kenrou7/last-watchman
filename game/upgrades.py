"""Mejoras: modificadores del jugador, efectos y tiradas. Sin dibujado."""

import random
from dataclasses import dataclass

from game.upgrade_defs import UPGRADE_DEFS


@dataclass
class Modifiers:
    """Multiplicadores que leen las armas y el resto de la lógica."""
    damage_mult: float = 1.0
    fire_rate_mult: float = 1.0
    move_speed_mult: float = 1.0
    pickup_mult: float = 1.0
    extra_projectiles: int = 0


def _damage(player, mods, v): mods.damage_mult += v
def _fire_rate(player, mods, v): mods.fire_rate_mult += v
def _pickup(player, mods, v): mods.pickup_mult += v
def _projectiles(player, mods, v): mods.extra_projectiles += v


def _move_speed(player, mods, v):
    mods.move_speed_mult += v
    player.speed = player.base_speed * mods.move_speed_mult


def _max_hp(player, mods, v):
    player.max_hp += v
    player.hp = min(player.max_hp, player.hp + v)


EFFECTS = {
    "damage_mult": _damage,
    "fire_rate_mult": _fire_rate,
    "move_speed_mult": _move_speed,
    "max_hp": _max_hp,
    "pickup_mult": _pickup,
    "extra_projectiles": _projectiles,
}


def available_upgrades(levels: dict[str, int], defs: dict = UPGRADE_DEFS) -> list[str]:
    return [uid for uid, d in defs.items() if levels.get(uid, 0) < d["max_level"]]


def roll_offer(rng: random.Random, levels: dict[str, int], n: int,
               defs: dict = UPGRADE_DEFS) -> list[str]:
    """Hasta n mejoras distintas, ninguna al máximo."""
    pool = available_upgrades(levels, defs)
    return rng.sample(pool, min(n, len(pool)))


def apply_upgrade(uid: str, player, mods: Modifiers, levels: dict[str, int],
                  defs: dict = UPGRADE_DEFS) -> None:
    d = defs[uid]
    if levels.get(uid, 0) >= d["max_level"]:
        raise ValueError(f"La mejora {uid} ya está al máximo")
    EFFECTS[d["effect"]](player, mods, d["value"])
    levels[uid] = levels.get(uid, 0) + 1
