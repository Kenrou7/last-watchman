"""Intentos encadenados del bot (carta 27): campaña, causas, tienda y objetivos."""

from collections import Counter
from typing import Any

import pytest

from game.core.state import GameState
from game.core.validation import DefinitionError
from game.progression.shop import level_of, next_cost
from game.progression.shop_defs import SHOP_DEFS
from game.sim.bot import IdleBot, SkilledBot
from game.sim.campaign import (
    UNKNOWN_CAUSE,
    Attempt,
    CampaignResult,
    check_chain,
    death_causes,
    next_boss_level,
    run_campaign,
)
from game.sim.report import causes_lines, chain_table
from game.sim.sim_defs import BOT, BotDef, DifficultyTargets
from game.sim.simulation import sim_step
from game.ui.menu import Screen
from game.world.wave_defs import BOSS_EVERY

TARGETS = DifficultyTargets(
    idle_max=4,
    first_boss=10,
    first_try_min=0.3,
    first_try_max=0.7,
    chain_level=30,
    chain_max_tries=3,
    final_min_tries=2,
)


def attempt(died: bool = True, cause: str | None = None) -> Attempt:
    return Attempt(1, 2, died, cause, 10.0)


def campaign(seed: int, tries: dict[int, int]) -> CampaignResult:
    return CampaignResult(seed, tries, (), None, 31)


def bot_def(shop_priority: tuple[str, ...]) -> BotDef:
    return BotDef(
        danger_radius=1,
        wall_margin=1,
        wall_weight=1,
        obstacle_margin=1,
        upgrade_priority=(),
        shop_priority=shop_priority,
    )


# --- resúmenes y objetivos ----------------------------------------------------------


def test_death_causes_counts_only_deaths_and_names_unknown() -> None:
    attempts = [
        attempt(cause="contact"),
        attempt(cause="contact"),
        attempt(cause=None),
        attempt(died=False, cause="contact"),
    ]
    assert death_causes(attempts) == Counter({"contact": 2, UNKNOWN_CAUSE: 1})


def test_next_boss_level_is_the_next_multiple() -> None:
    assert next_boss_level(1) == BOSS_EVERY
    assert next_boss_level(BOSS_EVERY) == BOSS_EVERY
    assert next_boss_level(BOSS_EVERY + 1) == 2 * BOSS_EVERY


def test_check_chain_passes_when_every_boss_falls_in_time() -> None:
    ok = [campaign(0, {10: 1, 20: 2, 30: 3}), campaign(1, {10: 3, 20: 1, 30: 2})]
    assert check_chain(ok, TARGETS) == []


def test_check_chain_reports_too_many_tries_and_missing_bosses() -> None:
    slow = campaign(0, {10: 4, 20: 1, 30: 2})
    stuck = campaign(1, {10: 1})
    fails = check_chain([slow, stuck, campaign(2, {10: 1, 20: 1, 30: 2})], TARGETS)
    assert any("semilla 0" in f and "jefe 10" in f for f in fails)
    assert any("semilla 1" in f and "jefe 20" in f for f in fails)


def test_check_chain_needs_most_seeds_to_struggle_with_the_last_boss() -> None:
    easy = [campaign(0, {10: 1, 20: 1, 30: 1}), campaign(1, {10: 1, 20: 1, 30: 2})]
    assert len(check_chain(easy, TARGETS)) == 1  # 1 de 2 no es la mayoría


def test_chain_report_marks_pending_and_stuck() -> None:
    done = CampaignResult(0, {10: 2, 20: 1}, (attempt(),) * 3, None, 21)
    stuck = CampaignResult(1, {10: 1}, (attempt(),) * 4, 20, 15)
    short = CampaignResult(2, {}, (attempt(),), 10, 3)
    rows = chain_table([done, stuck, short], max_level=31)
    assert rows[0].split()[1:4] == ["j10", "j20", "j30"]
    assert rows[1].split()[1:4] == ["2", "1", "-"]
    assert rows[2].split()[1:4] == ["1", "✗", "-"]
    assert rows[3].split()[1:4] == ["✗", "-", "-"]
    assert causes_lines(Counter({"a": 1, "b": 3}))[0].split()[0] == "b"


def test_bot_def_validates_shop_priority() -> None:
    assert set(BOT.shop_priority) <= set(SHOP_DEFS)
    for bad in (("nope",), ("max_hp", "max_hp")):
        with pytest.raises(DefinitionError):
            bot_def(bad)


def test_targets_validation() -> None:
    kwargs: dict[str, Any] = {
        "idle_max": 4,
        "first_boss": 10,
        "first_try_min": 0.3,
        "first_try_max": 0.7,
        "chain_level": 50,
        "chain_max_tries": 5,
        "final_min_tries": 2,
    }
    for change in ({"first_try_max": 1.5}, {"chain_level": 5}, {"final_min_tries": 9}):
        with pytest.raises(DefinitionError):
            DifficultyTargets(**{**kwargs, **change})


# --- tienda del bot -------------------------------------------------------------------


def test_skilled_bot_buys_the_cheapest_item_and_stops_without_coins() -> None:
    state = GameState(seed=0)
    cheapest = min(SHOP_DEFS, key=lambda i: next_cost(state.profile, i))
    state.profile.coins = next_cost(state.profile, cheapest)
    SkilledBot().shop(state)
    assert level_of(state.profile, cheapest) >= 1
    assert state.profile.coins < min(next_cost(state.profile, i) for i in SHOP_DEFS)


def test_skilled_bot_without_coins_buys_nothing_and_idle_never_buys() -> None:
    state = GameState(seed=0)
    SkilledBot().shop(state)
    assert not state.profile.shop_levels
    state.profile.coins = 10**9
    IdleBot().shop(state)
    assert not state.profile.shop_levels


def test_skilled_bot_tie_breaks_by_shop_priority(monkeypatch: pytest.MonkeyPatch) -> None:
    state = GameState(seed=0)
    monkeypatch.setattr("game.sim.bot.next_cost", lambda _data, _uid: 5)  # todo empata
    state.profile.coins = 5
    bought: list[str] = []

    def fake_buy(item_id: str) -> bool:
        bought.append(item_id)
        state.profile.coins = 0
        return True

    monkeypatch.setattr(state, "buy_permanent", fake_buy)
    SkilledBot(bot_def(("move_speed", "max_hp"))).shop(state)
    assert bought == ["move_speed"]


# --- sim_step tras vencer a un jefe -------------------------------------------------------


def test_sim_step_closes_the_page_the_finale_and_the_welcome() -> None:
    state = GameState(seed=0)
    state.chronicle.page = BOSS_EVERY
    assert state.reading
    sim_step(state, IdleBot())
    assert not state.reading

    state.welcome_bosses = 1
    sim_step(state, IdleBot())
    assert not state.welcoming

    state.chronicle.finale_pending = True
    state._next_finale()
    assert state.screen is Screen.FINALE
    sim_step(state, IdleBot())
    assert state.screen is Screen.PLAYING


# --- campaña --------------------------------------------------------------------------------


def test_campaign_chains_attempts_after_dying_and_is_deterministic() -> None:
    a = run_campaign(IdleBot(), seed=1, max_level=BOSS_EVERY + 1, max_tries=3)
    b = run_campaign(IdleBot(), seed=1, max_level=BOSS_EVERY + 1, max_tries=3)
    assert a == b
    assert len(a.attempts) == 3  # el bot quieto no pasa del primer jefe: agota los intentos
    assert all(t.died and t.cause for t in a.attempts)
    assert a.stuck_at == BOSS_EVERY
    assert a.boss_tries == {}
    assert a.reached == max(t.reached_level for t in a.attempts)


def test_campaign_continues_from_the_saved_game_not_a_new_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[int] = []
    original = GameState.continue_run

    def spy(self: GameState) -> None:
        original(self)
        calls.append(self.continue_level)

    monkeypatch.setattr(GameState, "continue_run", spy)
    result = run_campaign(IdleBot(), seed=2, max_level=BOSS_EVERY + 1, max_tries=2)
    assert len(calls) == 1  # 2 intentos = 1 continuación
    assert result.attempts[1].start_level == calls[0]
