"""Mejoras: modificadores del jugador, efectos y tiradas. Sin dibujado."""

import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from game.core.validation import require, require_known
from game.entities import entity_config
from game.i18n import t
from game.progression.upgrade_defs import FILLER_DEFS, UPGRADE_DEFS, FillerDef, UpgradeDef

if TYPE_CHECKING:
    from game.entities.player import Player


@dataclass
class Modifiers:
    """Multiplicadores que leen las armas y el resto de la lógica."""

    damage_mult: float = 1.0
    fire_rate_mult: float = 1.0
    move_speed_mult: float = 1.0
    pickup_mult: float = 1.0
    extra_projectiles: int = 0
    pierce: int = 0  # enemigos de más que atraviesa cada proyectil


def pickup_radius(mods: Modifiers) -> float:
    """Radio con el que el jugador junta gemas, monedas y objetos (base x mejoras)."""
    return entity_config.PICKUP_RADIUS * mods.pickup_mult


def _damage(player: "Player", mods: Modifiers, v: float) -> None:
    mods.damage_mult += v


def _fire_rate(player: "Player", mods: Modifiers, v: float) -> None:
    mods.fire_rate_mult += v


def _pickup(player: "Player", mods: Modifiers, v: float) -> None:
    mods.pickup_mult += v


def _projectiles(player: "Player", mods: Modifiers, v: float) -> None:
    mods.extra_projectiles += int(v)


def _pierce(player: "Player", mods: Modifiers, v: float) -> None:
    mods.pierce += int(v)


def _move_speed(player: "Player", mods: Modifiers, v: float) -> None:
    mods.move_speed_mult += v
    player.speed = player.base_speed * mods.move_speed_mult


def _max_hp(player: "Player", mods: Modifiers, v: float) -> None:
    player.max_hp += int(v)
    player.heal(int(v))


def _regen(player: "Player", mods: Modifiers, v: float) -> None:
    player.regen += v


def _armor(player: "Player", mods: Modifiers, v: float) -> None:
    player.armor += v


Effect = Callable[["Player", Modifiers, float], None]

EFFECTS: dict[str, Effect] = {
    "damage_mult": _damage,
    "fire_rate_mult": _fire_rate,
    "move_speed_mult": _move_speed,
    "max_hp": _max_hp,
    "pickup_mult": _pickup,
    "extra_projectiles": _projectiles,
    "regen": _regen,
    "armor": _armor,
    "pierce": _pierce,
}

# Efectos que truncan a entero: un valor reducido (x SOFT_CAP_FACTOR) no sumaría nada.
INTEGER_EFFECTS = frozenset({"extra_projectiles", "pierce"})


UpgradeDefs = Mapping[str, UpgradeDef]
FillerDefs = Mapping[str, FillerDef]


def validate_effects(defs: UpgradeDefs) -> None:
    """Cada mejora usa un efecto que existe en EFFECTS.

    Las de efecto entero no pueden pasar su techo blando: su techo duro es max_level.
    """
    for uid, d in defs.items():
        owner = f"mejora {uid!r}"
        require_known(owner, "effect", d.effect, EFFECTS)
        if d.effect in INTEGER_EFFECTS:
            require(
                d.hard_max_level == d.max_level,
                owner,
                "efecto entero: hard_max_level tiene que ser igual a max_level",
            )


validate_effects(UPGRADE_DEFS)  # al importar: falla al arrancar, no al elegir la mejora


def at_hard_cap(level: int, d: UpgradeDef) -> bool:
    return d.hard_max_level is not None and level >= d.hard_max_level


def available_upgrades(levels: dict[str, int], defs: UpgradeDefs = UPGRADE_DEFS) -> list[str]:
    return [uid for uid, d in defs.items() if not at_hard_cap(levels.get(uid, 0), d)]


def roll_offer(
    rng: random.Random,
    levels: dict[str, int],
    n: int,
    defs: UpgradeDefs = UPGRADE_DEFS,
    fillers: FillerDefs = FILLER_DEFS,
) -> list[str]:
    """n opciones distintas: mejoras que no estén en su techo duro y, si no
    alcanzan, rellenos (en el orden de `fillers`). Nunca vacía mientras haya rellenos.
    """
    pool = available_upgrades(levels, defs)
    offer = rng.sample(pool, min(n, len(pool)))
    offer.extend(list(fillers)[: n - len(offer)])
    return offer


def apply_upgrade(
    uid: str,
    player: "Player",
    mods: Modifiers,
    levels: dict[str, int],
    defs: UpgradeDefs = UPGRADE_DEFS,
) -> None:
    """Sube un nivel la mejora; pasado max_level suma el valor reducido."""
    d = defs[uid]
    level = levels.get(uid, 0)
    if at_hard_cap(level, d):
        raise ValueError(f"La mejora {uid} ya está en su techo duro")
    EFFECTS[d.effect](player, mods, d.value_at(level + 1))
    levels[uid] = level + 1


def apply_filler(fid: str, player: "Player", fillers: FillerDefs = FILLER_DEFS) -> int:
    """Aplica un relleno. Devuelve las monedas que da (las suma la partida)."""
    f = fillers[fid]
    player.heal(f.heal)
    return f.coins


@dataclass(frozen=True)
class CardText:
    """Lo que muestra la tarjeta de una opción."""

    title: str
    description: str
    level: str


def card_text(
    uid: str,
    levels: dict[str, int],
    defs: UpgradeDefs = UPGRADE_DEFS,
    fillers: FillerDefs = FILLER_DEFS,
) -> CardText:
    """Texto de la tarjeta: "Poder" / "Nivel 3 de 5" o, pasado el techo blando, "Poder +6"."""
    if uid in fillers:
        f = fillers[uid]
        desc = t(f"filler.{uid}.desc", heal=f.heal, coins=f.coins)
        return CardText(t(f"filler.{uid}.name"), desc, t("card.filler"))
    d = defs[uid]
    name = t(f"upgrade.{uid}.name")
    nxt = levels.get(uid, 0) + 1
    desc = t(f"upgrade.{uid}.desc", value=d.value_at(nxt))
    if nxt <= d.max_level:
        return CardText(name, desc, t("card.level", level=nxt, max=d.max_level))
    if d.hard_max_level is None:
        return CardText(f"{name} +{nxt}", desc, t("card.extra"))
    return CardText(f"{name} +{nxt}", desc, t("card.extra_capped", cap=d.hard_max_level))
