"""Trucos del modo debug (game/core/debug.py) aplicados sobre la partida. Sin dibujado.

Usan la lógica real del juego (cuota de kills del nivel, muerte del jefe, XP,
guardado): así lo que se prueba es lo mismo que en una partida normal.
"""

from collections.abc import Callable

from game.core import config
from game.core.debug import Cheat
from game.core.state import GameState


def apply_cheat(state: GameState, cheat: Cheat) -> None:
    _CHEATS[cheat](state)


def toggle_god(state: GameState) -> None:
    state.debug.god = not state.debug.god
    state.player.god = state.debug.invulnerable


def heal(state: GameState) -> None:
    state.player.heal(state.player.max_hp)


def kill_all(state: GameState) -> None:
    """Mata a todos los enemigos vivos (el jefe incluido): sueltan su botín normal."""
    for e in state.enemies:
        e.hp = 0
    state.reap_dead()


def next_level(state: GameState) -> None:
    """Completa el nivel actual. En un nivel de jefe, lo hace aparecer si falta y lo vence."""
    level = state.game_level
    if level.boss_level:
        boss = state.boss if state.boss is not None else state.start_boss_fight().boss
        boss.hp = 0
        state.reap_dead()
        return
    while not level.on_kill(is_boss=False):  # las kills que faltan para la cuota
        pass


def next_boss(state: GameState) -> None:
    """Avanza hasta el próximo nivel de jefe, con el jefe todavía por aparecer."""
    next_level(state)
    while not state.game_level.boss_level:
        next_level(state)


def level_up(state: GameState) -> None:
    """Da la XP que falta para el próximo nivel de jugador: abre la elección de mejora."""
    xp = state.experience
    xp.add(xp.needed - xp.xp)
    state.upgrades.next_offer()


def add_coins(state: GameState) -> None:
    """Suma al total guardado como monedas de la partida ya depositadas.

    Van a `banked_coins` y no a `run_coins`: así el HUD las muestra en el momento y
    no se vuelven a depositar al terminar la partida.
    """
    state.profile.coins += config.DEBUG_COINS
    state.banked_coins += config.DEBUG_COINS
    state.store.save(state.profile)


def cycle_speed(state: GameState) -> None:
    state.debug.cycle_speed()


_CHEATS: dict[Cheat, Callable[[GameState], None]] = {
    Cheat.GOD: toggle_god,
    Cheat.HEAL: heal,
    Cheat.KILL_ALL: kill_all,
    Cheat.NEXT_LEVEL: next_level,
    Cheat.NEXT_BOSS: next_boss,
    Cheat.LEVEL_UP: level_up,
    Cheat.COINS: add_coins,
    Cheat.SPEED: cycle_speed,
}
