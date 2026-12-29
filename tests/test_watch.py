"""Modo visual del bot (carta 15b): la lógica pura y un frame dibujado."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pygame
import pytest
from test_bot import quiet_state

from game.entities.enemy import Enemy
from game.progression.xp import Gem
from game.sim import bot as bot_mod
from game.sim.bot import PROFILES, SkilledBot
from game.sim.sim_defs import SIM_DT, WATCH_SPEEDS
from game.sim.simulation import run_bot, sim_step
from game.sim.watch import WatchSession

MAX_LEVEL = 3
MAX_TIME = 40.0
SEED = 2


def session(profile: str = "habil", seed: int = SEED) -> WatchSession:
    return WatchSession(profile, seed, MAX_LEVEL, MAX_TIME)


def run_to_end(s: WatchSession) -> None:
    while not s.finished:
        s.frame()


def load_script() -> ModuleType:
    path = Path(__file__).resolve().parent.parent / "scripts" / "simulate.py"
    spec = importlib.util.spec_from_file_location("simulate_script", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("profile", sorted(PROFILES))
def test_watch_reaches_same_result_as_headless_run(profile: str) -> None:
    s = session(profile)
    run_to_end(s)
    assert s.result() == run_bot(PROFILES[profile](), SEED, MAX_LEVEL, MAX_TIME)


def test_speed_does_not_change_the_result() -> None:
    slow, fast = session(), session()
    fast.press("8")
    assert fast.speed == 8
    run_to_end(slow)
    run_to_end(fast)
    assert slow.result() == fast.result()


def test_frame_runs_speed_steps_and_stops_exactly_when_finished() -> None:
    s = session()
    s.press("4")
    assert s.frame() == 4
    run_to_end(s)
    assert s.frame() == 0
    assert s.result() == run_bot(SkilledBot(), SEED, MAX_LEVEL, MAX_TIME)


def test_speed_keys_set_speeds_from_data() -> None:
    s = session()
    for speed in WATCH_SPEEDS:
        s.press(str(speed))
        assert s.speed == speed


def test_pause_stops_and_n_advances_one_step() -> None:
    s = session()
    s.frame()
    s.press("space")
    assert s.paused
    before = s.state.elapsed
    assert s.frame() == 0
    assert s.state.elapsed == before
    s.press("n")
    assert s.state.elapsed == pytest.approx(before + SIM_DT)
    s.press(" ")
    assert not s.paused


def test_n_does_nothing_when_not_paused() -> None:
    s = session()
    s.press("n")
    assert s.state.elapsed == 0


def test_h_toggles_panel() -> None:
    s = session()
    assert not s.show_panel
    s.press("h")
    assert s.show_panel
    s.press("H")
    assert not s.show_panel


def test_r_restarts_with_same_seed_keeping_speed() -> None:
    s = session()
    s.press("2")
    s.frame()
    assert s.state.elapsed > 0
    s.press("r")
    assert s.state.elapsed == 0
    assert s.seed == SEED
    assert s.speed == 2
    run_to_end(s)
    assert s.result() == run_bot(SkilledBot(), SEED, MAX_LEVEL, MAX_TIME)


def test_decision_modes() -> None:
    bot = SkilledBot()
    state = quiet_state()
    p = state.player
    state.enemies.append(Enemy(p.x + 50, p.y, speed=0, radius=10, damage=0))
    d = bot.decide(state)
    assert d.mode == bot_mod.FLEE
    assert d.threat == (p.x + 50, p.y)
    assert bot.steer(state) == d.move

    state = quiet_state()
    p = state.player
    state.gems.append(Gem(p.x, p.y - 300, 1, 6))
    d = bot.decide(state)
    assert d.mode == bot_mod.GEMS
    assert d.target == (p.x, p.y - 300)
    assert d.threat is None
    assert bot.steer(state) == d.move

    state = quiet_state()
    state.player.x = 50
    d = bot.decide(state)
    assert d.mode == bot_mod.WALLS
    assert d.target is None
    assert d.move == bot.steer(state)

    assert bot.decide(quiet_state()).mode == bot_mod.IDLE


def test_idle_bot_decision_is_idle_with_threat() -> None:
    state = quiet_state()
    p = state.player
    state.enemies.append(Enemy(p.x + 20, p.y, speed=0, radius=10, damage=0))
    d = PROFILES["quieto"]().decide(state)
    assert d.mode == bot_mod.IDLE
    assert d.move == (0, 0)
    assert d.threat == (p.x + 20, p.y)


def test_sim_step_returns_chosen_upgrade_id() -> None:
    state = quiet_state()
    bot = SkilledBot()
    state.upgrades.pending = 1
    state.upgrades.next_offer()
    state.open_pending()
    offer = list(state.active_offer.offer or [])
    expected = offer[bot.pick_upgrade(offer)]
    info = sim_step(state, bot)
    assert info.picked == expected
    assert info.decision is None
    assert sim_step(state, bot).decision is not None


def test_session_remembers_last_pick_and_decision() -> None:
    s = session()
    run_to_end(s)
    assert s.decision is not None
    assert s.pick_timer >= 0


def test_parse_args_watch_and_seed() -> None:
    script = load_script()
    args = script.parse_args(["--watch", "--profile", "quieto", "--seed", "5"])
    assert args.watch
    assert args.profile == "quieto"
    assert args.seed == 5
    defaults = script.parse_args([])
    assert not defaults.watch
    assert defaults.seed == 0


def test_parse_args_rejects_negative_seed() -> None:
    with pytest.raises(SystemExit):
        load_script().parse_args(["--watch", "--seed", "-1"])


def test_watch_view_draws_a_frame_and_the_summary() -> None:
    from game.core import config  # noqa: PLC0415
    from game.render.frame import Renderer  # noqa: PLC0415
    from game.sim.watch_view import draw_watch  # noqa: PLC0415

    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        renderer = Renderer()
        s = session("habil")
        s.press("h")
        for _ in range(60):
            s.frame()
        draw_watch(screen, renderer, s)
        run_to_end(s)
        draw_watch(screen, renderer, s)
    finally:
        pygame.quit()
