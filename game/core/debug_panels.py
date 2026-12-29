"""Contenido de los paneles de datos del modo debug (game/core/debug.py). Sin dibujado.

Cada valor sale de la misma lógica que usa el juego (modificadores, escalado del nivel,
radio de recogida); acá solo se lee y se da formato. El dibujado está en
game/render/debug_panels.py.
"""

import heapq
from collections.abc import Callable
from dataclasses import dataclass

from game.core import config
from game.core.debug import Panel
from game.core.state import GameState
from game.entities.affix_defs import AFFIX_DEFS
from game.entities.enemy import Enemy
from game.entities.enemy_defs import ENEMY_DEFS
from game.i18n import t
from game.progression.shop import level_of
from game.progression.upgrades import pickup_radius


@dataclass(frozen=True)
class DebugPanelContent:
    title: str
    lines: list[str]


def _levels(names: dict[str, int], key: str) -> str:
    return ", ".join(f"{t(f'{key}.{i}.name')} {lv}" for i, lv in names.items() if lv > 0) or "-"


def own_stats(state: GameState) -> DebugPanelContent:
    p, mods, xp = state.player, state.upgrades.mods, state.experience
    shop = {i: level_of(state.profile, i) for i in state.profile.shop_levels}
    lines = [
        f"vida {p.hp}/{p.max_hp}  regen {p.regen:.2f}/s",
        f"armadura {p.armor:.2f}  daño recibido x{p.damage_taken:.2f}",
        f"velocidad {p.speed:.0f}  radio de recogida {pickup_radius(mods):.0f}",
        f"daño x{mods.damage_mult:.2f}  cadencia x{mods.fire_rate_mult:.2f}",
        f"movimiento x{mods.move_speed_mult:.2f}  recogida x{mods.pickup_mult:.2f}",
        f"proyectiles extra {mods.extra_projectiles}  perforación {mods.pierce}",
        f"nivel {xp.level}  xp {xp.xp}/{xp.needed}",
        f"mejoras: {_levels(state.upgrades.levels, 'upgrade')}",
        f"tienda: {_levels(shop, 'shop')}",
    ]
    for w in state.weapons:
        lines.append(
            f"arma {w.stats.name}: daño {w.damage(mods):.1f}  espera {w.cooldown(mods):.2f}s"
        )
    return DebugPanelContent(Panel.SELF.value, lines)


def _enemy_line(e: Enemy) -> str:
    definition = ENEMY_DEFS.get(e.kind)
    name = definition.name if definition else e.kind
    affixes = " ".join(AFFIX_DEFS[a].name for a in e.affixes)
    line = f"{name} {e.hp:.0f}/{e.max_hp:.0f} daño {e.damage} vel {e.speed:.0f}"
    return f"{line} [{affixes}]" if affixes else line


def nearest_enemies(
    state: GameState, count: int = config.DEBUG_NEAREST_ENEMIES
) -> DebugPanelContent:
    px, py = state.player.x, state.player.y
    near = heapq.nsmallest(count, state.enemies, key=lambda e: (e.x - px) ** 2 + (e.y - py) ** 2)
    sc = state.game_level.scaling
    lines = [
        f"nivel: vida x{sc.hp_mult:.2f}  daño x{sc.damage_mult:.2f}  "
        f"velocidad x{sc.speed_mult:.2f} (tope {sc.speed_cap:.0f})"
    ]
    lines += [_enemy_line(e) for e in near] or ["sin enemigos"]
    return DebugPanelContent(Panel.ENEMIES.value, lines)


def level_data(state: GameState) -> DebugPanelContent:
    gl = state.game_level
    goal = "nivel de jefe" if gl.boss_level else f"bajas {gl.kills}/{gl.quota}"
    lines = [
        f"nivel de juego {gl.level}  {goal}",
        f"enemigos vivos {len(state.enemies)}",
        f"gemas en el piso {len(state.gems)}  monedas en el piso {len(state.coins)}",
        f"FPS {state.debug.fps:.0f}",
    ]
    return DebugPanelContent(Panel.LEVEL.value, lines)


PANEL_CONTENT: dict[Panel, Callable[[GameState], DebugPanelContent]] = {
    Panel.SELF: own_stats,
    Panel.ENEMIES: nearest_enemies,
    Panel.LEVEL: level_data,
}


def panel_content(state: GameState, panel: Panel) -> DebugPanelContent:
    return PANEL_CONTENT[panel](state)
