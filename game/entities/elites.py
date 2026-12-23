"""Élites: tirada de afijos y sus efectos. Sin dibujado.

Los datos (afijos, probabilidades por nivel, botín, tope) están en
game/entities/affix_defs.py. Cada efecto se reconoce por el tipo de sus parámetros:
  al aparecer:   Blindado (menos daño recibido) y Veloz (más velocidad, con tope).
  por frame:     Regenerante.
  al pegar:      Vampírico.
  al morir:      Explosivo (aviso y después daño) y Divisor (hijos sin "divisor").
"""

import math
import random
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from game.combat import damage_causes
from game.entities.affix_defs import (
    AFFIX_DEFS,
    ELITE_TIERS,
    AffixDef,
    AffixEffect,
    ArmoredDef,
    EliteTierDef,
    ExplosiveDef,
    RegenDef,
    SplitterDef,
    SwiftDef,
    VampiricDef,
)
from game.entities.enemy import Enemy
from game.entities.player import Player
from game.world.spawner import build_enemy
from game.world.waves import EnemyScaling

AffixDefs = Mapping[str, AffixDef]


# --- Tirada ----------------------------------------------------------------------


def tier_for_level(level: int, tiers: Sequence[EliteTierDef] = ELITE_TIERS) -> EliteTierDef | None:
    """Fila de élites vigente en el nivel de juego `level` (None: todavía no hay élites)."""
    current = None
    for t in tiers:
        if t.level <= level:
            current = t
    return current


def unlocked_affixes(level: int, affixes: AffixDefs = AFFIX_DEFS) -> list[str]:
    return [a for a, d in affixes.items() if d.unlock_level <= level]


def roll_affixes(
    level: int,
    rng: random.Random,
    tiers: Sequence[EliteTierDef] = ELITE_TIERS,
    affixes: AffixDefs = AFFIX_DEFS,
) -> tuple[str, ...]:
    """Afijos de un enemigo que aparece en `level`: () si sale común.

    Antes del primer nivel de élites no consume números del `rng` (las
    partidas con semilla de los primeros niveles no cambian).
    """
    tier = tier_for_level(level, tiers)
    if tier is None or rng.random() >= tier.chance:
        return ()
    pool = unlocked_affixes(level, affixes)
    if not pool:
        return ()
    count = rng.randint(1, min(tier.max_affixes, len(pool)))
    return tuple(rng.sample(pool, count))


def effects(enemy: Enemy, affixes: AffixDefs = AFFIX_DEFS) -> Iterable[AffixEffect]:
    return (affixes[a].effect for a in enemy.affixes)


# --- Al aparecer ------------------------------------------------------------------


def make_elite(
    enemy: Enemy, affixes: tuple[str, ...], speed_cap: float, defs: AffixDefs = AFFIX_DEFS
) -> None:
    """Le pone los afijos a un enemigo recién armado y aplica los que cambian sus stats."""
    enemy.affixes = affixes
    for eff in effects(enemy, defs):
        if isinstance(eff, ArmoredDef):
            enemy.damage_taken *= eff.damage_taken
        elif isinstance(eff, SwiftDef):
            # Como el escalado por nivel: el tope frena, pero nunca baja la velocidad base.
            enemy.speed = max(enemy.speed, min(enemy.speed * eff.speed_mult, speed_cap))


# --- Por frame y al pegar -------------------------------------------------------------


def regenerate(enemies: Iterable[Enemy], dt: float) -> None:
    """Los regenerantes vivos se curan si hace rato que no reciben daño."""
    for e in enemies:
        if not e.affixes or e.hp <= 0:
            continue
        for eff in effects(e):
            if isinstance(eff, RegenDef) and e.since_hit >= eff.delay:
                e.hp = min(e.max_hp, e.hp + e.max_hp * eff.heal_rate * dt)


def drain(enemy: Enemy) -> None:
    """El enemigo acaba de dañar al jugador: los vampíricos se curan."""
    for eff in effects(enemy):
        if isinstance(eff, VampiricDef):
            enemy.hp = min(enemy.max_hp, enemy.hp + enemy.max_hp * eff.heal)


# --- Al morir ------------------------------------------------------------------------


@dataclass
class Blast:
    """Explosión de un élite explosivo: primero aviso (`fuse` s), después daño una vez."""

    x: float
    y: float
    radius: float
    damage: int
    fuse: float
    flash: float  # s que se ve la explosión después del daño

    @property
    def warning(self) -> bool:
        return self.fuse > 0

    @property
    def done(self) -> bool:
        return self.fuse <= 0 and self.flash <= 0

    def hits(self, px: float, py: float, pr: float) -> bool:
        return math.hypot(px - self.x, py - self.y) < self.radius + pr


def blasts_from(enemy: Enemy) -> list[Blast]:
    """Avisos de explosión que deja un élite al morir (vacío si no es explosivo)."""
    return [
        Blast(
            enemy.x,
            enemy.y,
            eff.radius,
            round(enemy.damage * eff.damage_mult),
            eff.fuse,
            eff.flash,
        )
        for eff in effects(enemy)
        if isinstance(eff, ExplosiveDef)
    ]


def update_blasts(blasts: list[Blast], player: Player, dt: float) -> list[Blast]:
    """Avanza los avisos; al terminar uno, daña al jugador si está adentro."""
    for b in blasts:
        if b.fuse > 0:
            b.fuse -= dt
            if b.fuse <= 0 and b.hits(player.x, player.y, player.radius):
                player.take_damage(b.damage, damage_causes.affix("explosive"))
        else:
            b.flash -= dt
    return [b for b in blasts if not b.done]


def split(enemy: Enemy, scaling: EnemyScaling) -> list[Enemy]:
    """Hijos de un élite divisor al morir: más chicos y con sus afijos menos "divisor".

    Los hijos nunca heredan el divisor: no se puede encadenar sin fin.
    """
    splitter = next((e for e in effects(enemy) if isinstance(e, SplitterDef)), None)
    if splitter is None:
        return []
    inherited = tuple(a for a in enemy.affixes if not isinstance(AFFIX_DEFS[a].effect, SplitterDef))
    children = []
    for i in range(splitter.children):
        angle = 2 * math.pi * i / splitter.children
        dist = enemy.radius * 0.6
        x, y = enemy.x + math.cos(angle) * dist, enemy.y + math.sin(angle) * dist
        child = build_enemy(enemy.kind, x, y, scaling)
        child.max_hp = child.hp = enemy.max_hp * splitter.hp_mult
        child.radius = enemy.radius * splitter.radius_mult
        child.xp = round(enemy.xp * splitter.xp_mult)
        make_elite(child, inherited, scaling.speed_cap)
        children.append(child)
    return children
