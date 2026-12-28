"""Caché de sprites: cada figura se dibuja una vez y por frame solo se blitea.

`SpriteBank` arma al arrancar los sprites de todos los tipos de enemigo (falla
si un `EnemyDef.sprite` no tiene dibujo) y del jugador; los de radio variable
(proyectiles, gemas, monedas) se crean la primera vez que se piden.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass

import pygame

from game.bosses.gen import BossSpec
from game.core.validation import require_known
from game.entities import entity_config
from game.entities.affix_defs import AFFIX_DEFS
from game.entities.enemy_defs import ENEMY_DEFS, EnemyDef
from game.render import render_config
from game.render.art.affix_rings import AFFIX_MARKS, affix_ring
from game.render.art.bosses import boss_art, hazard_area, hazard_dot
from game.render.art.common import silhouette
from game.render.art.consumables import CONSUMABLE_ART, chest
from game.render.art.enemies import ENEMY_ART
from game.render.art.items import (
    attack_warning,
    curse_bolt,
    old_coin,
    sereno,
    soul_shard,
    spark,
)
from game.render.palette import HIT_FLASH


@dataclass(frozen=True)
class Sprite:
    """Imagen normal y su silueta de impacto, con el desplazamiento al centro."""

    image: pygame.Surface
    flash: pygame.Surface
    half_w: int
    half_h: int

    def topleft(self, x: float, y: float) -> tuple[int, int]:
        """Esquina donde blitear para que el sprite quede centrado en (x, y)."""
        return round(x) - self.half_w, round(y) - self.half_h


def make_sprite(surf: pygame.Surface) -> Sprite:
    """Sprite listo para blitear rápido: convertido al formato de la pantalla si hay una."""
    flash = silhouette(surf, HIT_FLASH)
    if pygame.display.get_surface() is not None:
        surf, flash = surf.convert_alpha(), flash.convert_alpha()
    w, h = surf.get_size()
    return Sprite(surf, flash, w // 2, h // 2)


def enemy_sprite(d: EnemyDef) -> Sprite:
    require_known(f"enemigo {d.name!r}", "sprite", d.sprite, ENEMY_ART)
    return make_sprite(ENEMY_ART[d.sprite](d.radius, d.color))


class SpriteBank:
    def __init__(self, enemy_defs: Mapping[str, EnemyDef] = ENEMY_DEFS) -> None:
        self.enemies = {kind: enemy_sprite(d) for kind, d in enemy_defs.items()}
        self.player = make_sprite(sereno(entity_config.PLAYER_RADIUS))
        self._by_size: dict[tuple[str, float], Sprite] = {}
        self._bosses: dict[int, Sprite] = {}  # por nivel: el mismo nivel, el mismo jefe

    def _cached(
        self, kind: str, radius: float, draw: Callable[..., pygame.Surface], *args: object
    ) -> Sprite:
        key = (kind, radius)
        sprite = self._by_size.get(key)
        if sprite is None:
            sprite = self._by_size[key] = make_sprite(draw(radius, *args))
        return sprite

    def projectile(self, radius: float) -> Sprite:
        return self._cached("spark", radius, spark)

    def enemy_projectile(self, radius: float) -> Sprite:
        return self._cached("curse", radius, curse_bolt)

    def attack_warning(self, radius: float) -> Sprite:
        """Anillo de aviso para un enemigo de este radio."""
        return self._cached("warning", radius, attack_warning)

    def affix_ring(self, radius: float, affix: str) -> Sprite:
        """Anillo de un afijo (su color y su marca) alrededor de un élite."""
        return self._cached(
            f"ring:{affix}", radius, affix_ring, AFFIX_DEFS[affix].color, AFFIX_MARKS[affix]
        )

    def boss(self, spec: BossSpec) -> Sprite:
        sprite = self._bosses.get(spec.level)
        if sprite is None:
            sprite = self._bosses[spec.level] = make_sprite(boss_art(spec))
        return sprite

    def hazard(self, radius: float, area: bool, warning: bool) -> Sprite:
        """Peligro de un patrón de jefe: círculo entero (`area`) o tramo de línea."""
        kind = ("area" if area else "dot") + ("_warn" if warning else "")
        return self._cached(kind, radius, hazard_area if area else hazard_dot, warning)

    def gem(self, radius: float, big: bool) -> Sprite:
        """Gema de XP; las fusionadas (big) se dibujan más grandes y de otro color."""
        if big:
            return self._cached(
                "soul_big", radius + render_config.GEM_BIG_EXTRA_RADIUS, soul_shard, True
            )
        return self._cached("soul", radius, soul_shard, False)

    def coin(self, radius: float) -> Sprite:
        return self._cached("coin", radius, old_coin)

    def consumable(self, kind: str, radius: float) -> Sprite:
        """Ícono de un consumible (en el piso y en el HUD)."""
        return self._cached(f"item:{kind}", radius, CONSUMABLE_ART[kind])

    def chest(self, radius: float) -> Sprite:
        return self._cached("chest", radius, chest)
