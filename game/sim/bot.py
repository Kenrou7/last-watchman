"""Bots que juegan solos para medir la dificultad. Lógica pura, sin pantalla.

Un bot mira el `GameState` y devuelve la dirección de movimiento del frame;
cuando hay una oferta de mejoras, elige con una prioridad fija.

- quieto: no se mueve nunca (piso de dificultad).
- hábil: se aleja del centro de peligro (enemigos cercanos, ponderados por
  cercanía), se mantiene lejos de los bordes y de los muros y, sin peligro
  cerca, va a la gema más cercana que ve (sin un muro en el medio). Usa las
  habilidades listas y los consumibles (tónico con poca vida; bengala, agua o aceite
  cuando lo rodean muchos enemigos).
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from game.core.state import GameState
from game.progression.shop import next_cost
from game.progression.shop_defs import SHOP_DEFS
from game.sim.sim_defs import BOT, BotDef
from game.world.navigation import clear_line
from game.world.obstacles import ObstacleMap

Vec = tuple[float, float]

# Qué está haciendo el bot (se muestra en el modo visual, `scripts/simulate.py --watch`).
FLEE = "huir"
GEMS = "juntar gemas"
WALLS = "alejarse de bordes"
IDLE = "quieto"


@dataclass(frozen=True)
class Decision:
    """Lo que decidió el bot en un frame: hacia dónde va y por qué.

    move:   dirección de movimiento (la que recibe `GameState.update`).
    target: punto del mundo al que va (la gema), si va a alguno.
    threat: posición del enemigo más cercano, si hay alguno.
    """

    mode: str
    move: Vec
    target: Vec | None = None
    threat: Vec | None = None


class Bot(Protocol):
    def decide(self, state: GameState) -> Decision: ...

    def steer(self, state: GameState) -> Vec: ...

    def pick_upgrade(self, offer: Sequence[str]) -> int: ...

    def use_skills(self, state: GameState) -> None: ...

    def use_consumables(self, state: GameState) -> None: ...

    def shop(self, state: GameState) -> None: ...


def pick_by_priority(offer: Sequence[str], priority: Sequence[str]) -> int:
    """Índice de la mejora de la oferta que va primero en `priority`."""
    rank = {uid: i for i, uid in enumerate(priority)}
    return min(range(len(offer)), key=lambda i: (rank.get(offer[i], len(rank)), i))


def danger_push(x: float, y: float, enemies: Sequence[tuple[float, float]], radius: float) -> Vec:
    """Suma de empujes que alejan de cada enemigo a menos de `radius`.

    Cada enemigo empuja en la dirección opuesta, con peso (radius - d) / radius:
    los más cercanos pesan más. (0, 0) si no hay ninguno cerca.
    """
    px = py = 0.0
    for ex, ey in enemies:
        dx, dy = x - ex, y - ey
        d = math.hypot(dx, dy)
        if d >= radius:
            continue
        if d < 1e-6:
            dx, dy, d = 1.0, 0.0, 1.0
        w = (radius - d) / radius
        px += dx / d * w
        py += dy / d * w
    return px, py


def wall_push(x: float, y: float, map_w: float, map_h: float, margin: float) -> Vec:
    """Empuje hacia el centro que crece al acercarse a cada borde (0 a `margin` o más)."""

    def axis(pos: float, size: float) -> float:
        low = max(0.0, margin - pos) / margin
        high = max(0.0, margin - (size - pos)) / margin
        return low - high

    return axis(x, map_w), axis(y, map_h)


def obstacle_push(x: float, y: float, obstacles: ObstacleMap, margin: float) -> Vec:
    """Como `wall_push`, para cada muro a menos de `margin` px: aleja de su punto más cercano."""
    px = py = 0.0
    for ri in obstacles.rects_near(x - margin, y - margin, x + margin, y + margin):
        rx, ry, rw, rh = obstacles.rects[ri]
        dx = x - min(max(x, rx), rx + rw)
        dy = y - min(max(y, ry), ry + rh)
        d = math.hypot(dx, dy)
        if 1e-6 < d < margin:
            w = (margin - d) / margin
            px += dx / d * w
            py += dy / d * w
    return px, py


GEM_CANDIDATES = 5  # gemas más cercanas a las que se les mira la línea de vista


def nearest_visible(
    x: float, y: float, points: Sequence[tuple[float, float]], obstacles: ObstacleMap
) -> Vec | None:
    """El punto más cercano sin un muro en el medio (entre los más cercanos), o None."""
    near = sorted(points, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)[:GEM_CANDIDATES]
    return next((pt for pt in near if clear_line(obstacles, x, y, *pt)), None)


class IdleBot:
    """No se mueve. Elige mejoras igual que el hábil."""

    def __init__(self, params: BotDef = BOT) -> None:
        self.params = params

    def decide(self, state: GameState) -> Decision:
        return Decision(IDLE, (0.0, 0.0), threat=nearest_enemy(state))

    def steer(self, state: GameState) -> Vec:
        return self.decide(state).move

    def pick_upgrade(self, offer: Sequence[str]) -> int:
        return pick_by_priority(offer, self.params.upgrade_priority)

    def use_skills(self, state: GameState) -> None:
        """El quieto es el piso de dificultad: no usa habilidades."""

    def use_consumables(self, state: GameState) -> None:
        """Tampoco usa consumibles."""

    def shop(self, state: GameState) -> None:
        """El quieto no compra en la tienda entre intentos."""


def nearest_enemy(state: GameState) -> Vec | None:
    """Posición del enemigo más cercano al jugador, o None si no hay ninguno."""
    p = state.player
    if not state.enemies:
        return None
    e = min(state.enemies, key=lambda e: (e.x - p.x) ** 2 + (e.y - p.y) ** 2)
    return e.x, e.y


def crowd_near(x: float, y: float, enemies: Sequence[tuple[float, float]], radius: float) -> int:
    r2 = radius * radius
    return sum(1 for ex, ey in enemies if (ex - x) ** 2 + (ey - y) ** 2 <= r2)


class SkilledBot(IdleBot):
    def shop(self, state: GameState) -> None:
        """Gasta las monedas: compra el ítem cuyo próximo nivel es más barato, hasta no poder.

        Ante el mismo costo, gana el que figura antes en `shop_priority`.
        """
        rank = {uid: i for i, uid in enumerate(self.params.shop_priority)}
        while True:
            cost, _, item = min(
                (next_cost(state.profile, uid), rank.get(uid, len(rank)), uid) for uid in SHOP_DEFS
            )
            if state.profile.coins < cost or not state.buy_permanent(item):
                return

    def use_skills(self, state: GameState) -> None:
        """Regla simple: con `skill_crowd` enemigos o más cerca, usa todas las que estén listas."""
        if not any(s is not None and s.ready for s in state.skills.slots):
            return
        p, prm = state.player, self.params
        near = crowd_near(p.x, p.y, [(e.x, e.y) for e in state.enemies], prm.skill_radius)
        if near >= prm.skill_crowd:
            for slot in range(len(state.skills.slots)):
                state.use_skill(slot)

    def use_consumables(self, state: GameState) -> None:
        """Con poca vida toma un tónico; si no, con multitud usa el primero que tenga."""
        inv, p, prm = state.inventory, state.player, self.params
        if p.hp < p.max_hp * prm.tonic_below and inv.count("tonic") > 0:
            inv.select("tonic")
            state.use_consumable()
            return
        near = crowd_near(p.x, p.y, [(e.x, e.y) for e in state.enemies], prm.skill_radius)
        if near < prm.skill_crowd:
            return
        # El aceite sin objetivo no se gasta: entonces prueba el siguiente.
        for kind in prm.crowd_items:
            if inv.count(kind) > 0:
                inv.select(kind)
                if state.use_consumable():
                    return

    def decide(self, state: GameState) -> Decision:
        p, prm = state.player, self.params
        threat = nearest_enemy(state)
        danger = danger_push(p.x, p.y, [(e.x, e.y) for e in state.enemies], prm.danger_radius)
        wx, wy = wall_push(p.x, p.y, state.map_w, state.map_h, prm.wall_margin)
        ox, oy = obstacle_push(p.x, p.y, state.obstacles, prm.obstacle_margin)
        wx, wy = wx + ox, wy + oy
        if danger != (0.0, 0.0):
            move = danger[0] + wx * prm.wall_weight, danger[1] + wy * prm.wall_weight
            return Decision(FLEE, move, threat=threat)
        walls = Decision(WALLS if (wx, wy) != (0.0, 0.0) else IDLE, (wx, wy), threat=threat)
        gem = nearest_visible(p.x, p.y, [(g.x, g.y) for g in state.gems], state.obstacles)
        if gem is None:
            return walls
        gx, gy = gem[0] - p.x, gem[1] - p.y
        d = math.hypot(gx, gy)
        if d < 1e-6:
            return walls
        move = gx / d + wx * prm.wall_weight, gy / d + wy * prm.wall_weight
        return Decision(GEMS, move, target=gem, threat=threat)


PROFILES: dict[str, Callable[[], Bot]] = {
    "quieto": IdleBot,
    "habil": SkilledBot,
}
