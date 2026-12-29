"""Lógica del modo visual del bot (`scripts/simulate.py --watch`). Sin pantalla.

Una `WatchSession` es una partida del bot que se avanza de a frames dibujados: cada
frame corre `speed` pasos de `SIM_DT` (nunca cambia el dt, así que la velocidad no
cambia el resultado). Usa `sim_step` y `run_finished` de game/sim/simulation.py, los
mismos que la simulación sin pantalla. El dibujado y las teclas de pygame están en
game/sim/watch_view.py.
"""

from game.core.state import GameState
from game.sim.bot import PROFILES, Bot, Decision
from game.sim.sim_defs import SIM_DT, WATCH_PICK_SECONDS, WATCH_SPEEDS
from game.sim.simulation import RunResult, result_of, run_finished, sim_step

SPEED_KEYS = {str(s): s for s in WATCH_SPEEDS}  # "1" → 1, "2" → 2, ...


class WatchSession:
    def __init__(self, profile: str, seed: int, max_level: int, max_time: float) -> None:
        self.profile = profile
        self.seed = seed
        self.max_level = max_level
        self.max_time = max_time
        self.speed = WATCH_SPEEDS[0]
        self.paused = False
        self.show_panel = False
        self.state: GameState
        self.bot: Bot
        self.last_pick: str | None
        self.pick_timer: float
        self.decision: Decision | None
        self.restart()

    def restart(self) -> None:
        """Vuelve a empezar con la misma semilla (velocidad, pausa y panel se mantienen)."""
        self.state = GameState(seed=self.seed)
        self.bot = PROFILES[self.profile]()
        self.last_pick = None  # id de la última mejora elegida
        self.pick_timer = 0.0  # s que le quedan a la mejora en pantalla
        self.decision = None  # lo último que decidió el bot al jugar

    @property
    def finished(self) -> bool:
        return run_finished(self.state, self.max_level, self.max_time)

    @property
    def died(self) -> bool:
        return self.state.game_over

    def result(self) -> RunResult:
        return result_of(self.state, self.seed)

    def step(self) -> None:
        """Un paso de simulación (si la partida no terminó)."""
        if self.finished:
            return
        info = sim_step(self.state, self.bot)
        if info.picked is not None:
            self.last_pick, self.pick_timer = info.picked, WATCH_PICK_SECONDS
        if info.decision is not None:
            self.decision = info.decision

    def frame(self) -> int:
        """Avanza un frame dibujado: `speed` pasos, o ninguno en pausa. Devuelve los pasos."""
        if self.paused:
            return 0
        self.pick_timer = max(0.0, self.pick_timer - SIM_DT)
        steps = 0
        while steps < self.speed and not self.finished:
            self.step()
            steps += 1
        return steps

    def press(self, key: str) -> None:
        """Teclas: 1/2/4/8 velocidad, espacio pausa, N un paso en pausa, H panel, R reinicio."""
        key = key.lower()
        if key in SPEED_KEYS:
            self.speed = SPEED_KEYS[key]
        elif key in (" ", "space"):
            self.paused = not self.paused
        elif key == "n":
            if self.paused:
                self.step()
        elif key == "h":
            self.show_panel = not self.show_panel
        elif key == "r":
            self.restart()
