"""Las métricas dentro de la partida (carta 41): qué evento sale en cada momento y con qué."""

import pygame
import pytest

from game.core import config
from game.core.save import SaveData, SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.progression.shop_defs import SHOP_DEFS
from game.ui.controls import handle_event
from game.ui.menu import Screen
from game.world.game_level import GameLevel
from game.world.obstacles import ObstacleMap
from game.world.wave_defs import BOSS_EVERY

DT = 1 / 60


class Recorder:
    def __init__(self) -> None:
        self.batches: list[list[dict[str, object]]] = []

    def send(self, batch: list[dict[str, object]]) -> None:
        self.batches.append(batch)

    @property
    def events(self) -> list[dict[str, object]]:
        return [e for batch in self.batches for e in batch]

    def named(self, name: str) -> list[dict[str, object]]:
        return [e for e in self.events if e["event"] == name]

    def props(self, name: str) -> dict[str, object]:
        (event,) = self.named(name)
        props = event["properties"]
        assert isinstance(props, dict)
        return props


class Failing:
    def send(self, batch: list[dict[str, object]]) -> None:
        raise ConnectionError("sin red")


def make(sender: object, analytics: bool | None = True, **save: object) -> GameState:
    store = SaveStore(MemoryStorage())
    store.save(SaveData(analytics=analytics, **save))  # type: ignore[arg-type]
    s = GameState(seed=0, store=store, sender=sender)  # type: ignore[arg-type]
    s.set_obstacles(ObstacleMap([], s.map_w, s.map_h, 40))
    return s


def kill_one(s: GameState) -> None:
    e = s.spawn_enemy("basic")
    assert e is not None
    e.hp = 0
    s.reap_dead()


def wait_for_restart(s: GameState) -> None:
    for _ in range(int(config.RESTART_DELAY / DT) + 2):
        s.update(DT)


def die_by_contact(s: GameState) -> None:
    e = s.spawn_enemy("basic")
    assert e is not None
    e.x, e.y, e.damage = s.player.x, s.player.y, 10**6
    s.update(DT)
    assert s.screen is Screen.GAME_OVER


# --- Arranque ----------------------------------------------------------------


def test_opening_the_game_does_not_emit_run_started():
    rec = Recorder()
    make(rec)
    assert rec.events == []


def test_play_emits_run_started_with_the_shop_levels():
    rec = Recorder()
    s = make(rec, shop_levels={"damage": 2})
    s.play()
    assert rec.props("run_started") == {
        "start_level": 1,
        "shop": {"damage": 2},
        "distinct_id": "anonymous",
        "$process_person_profile": False,
    }


def test_auto_restart_after_dying_starts_a_new_tracked_run():
    rec = Recorder()
    s = make(rec)
    die_by_contact(s)
    wait_for_restart(s)  # pasa la espera: continúa solo
    assert len(rec.named("run_started")) == 1


# --- Partida -----------------------------------------------------------------


def test_completing_a_level_emits_level_reached():
    rec = Recorder()
    s = make(rec)
    s.elapsed = 75.9
    s.game_level.kills = s.game_level.quota - 1
    kill_one(s)
    s.telemetry.flush()
    props = rec.props("level_reached")
    assert props["game_level"] == 2 and props["time"] == 75 and isinstance(props["time"], int)


def test_killing_a_boss_emits_boss_result_won_with_a_stable_category():
    rec = Recorder()
    s = make(rec)
    s.game_level = GameLevel(BOSS_EVERY)
    s.start_boss_fight()
    assert s.boss is not None
    s.boss.hp = 0
    s.reap_dead()
    s.telemetry.flush()
    props = rec.props("boss_result")
    assert props["game_level"] == BOSS_EVERY and props["won"] is True
    assert props["category"] == "boss"  # BossTierDef.key, no el nombre traducido


def test_dying_by_contact_emits_run_ended_with_the_cause():
    rec = Recorder()
    s = make(rec)
    s.elapsed = 42.0
    s.run_coins = 5
    die_by_contact(s)
    props = rec.props("run_ended")
    assert props["cause"] == "contact" and props["game_level"] == 1
    assert props["time"] == 42 and props["player_level"] == 1 and props["coins"] == 5
    assert rec.named("boss_result") == []  # no era un nivel de jefe


def test_dying_on_a_boss_level_emits_boss_result_lost():
    rec = Recorder()
    s = make(rec)
    s.game_level = GameLevel(BOSS_EVERY)
    s.player.take_damage(10**6, "boss:zone")
    s.update(DT)
    props = rec.props("boss_result")
    assert props["won"] is False and props["game_level"] == BOSS_EVERY
    assert rec.props("run_ended")["cause"] == "boss:zone"


def test_abandoning_the_run_emits_run_ended_with_cause_abandon():
    rec = Recorder()
    s = make(rec)
    s.abandon_run()
    assert rec.props("run_ended")["cause"] == "abandon"


def test_shop_purchase_emits_item_and_new_level():
    rec = Recorder()
    s = make(rec, coins=1000)
    assert s.buy_permanent("damage")
    assert s.buy_permanent("damage")
    s.telemetry.flush()
    levels = [e["properties"]["level"] for e in rec.named("shop_purchase")]  # type: ignore[index]
    assert levels == [1, 2]
    assert rec.named("shop_purchase")[0]["properties"]["item"] == "damage"  # type: ignore[index]
    assert rec.named("shop_purchase")[0]["properties"]["in_run"] is False  # type: ignore[index]


def test_a_failed_purchase_emits_nothing():
    rec = Recorder()
    s = make(rec, coins=0)
    assert not s.buy_permanent(next(iter(SHOP_DEFS)))
    s.telemetry.flush()
    assert rec.events == []


# --- Permiso y errores -------------------------------------------------------


@pytest.mark.parametrize("analytics", [None, False])
def test_a_whole_run_without_consent_sends_nothing(analytics):
    rec = Recorder()
    s = make(rec, analytics=analytics, coins=100)
    s.play()
    s.game_level.kills = s.game_level.quota - 1
    kill_one(s)
    s.buy_permanent("damage")
    die_by_contact(s)
    wait_for_restart(s)
    s.abandon_run()
    s.telemetry.tick(1000.0)
    assert rec.batches == []


def test_a_failing_sender_does_not_interrupt_the_game():
    s = make(Failing(), coins=100)
    s.play()
    for _ in range(30):  # más que un lote: también falla el envío por tamaño
        s.game_level.kills = s.game_level.quota - 1
        kill_one(s)
        s.update(DT)
    s.buy_permanent("damage")
    die_by_contact(s)
    wait_for_restart(s)
    s.telemetry.tick(1000.0)
    assert s.screen is Screen.PLAYING and s.running


def test_revoking_consent_in_the_menu_drops_the_pending_events():
    rec = Recorder()
    s = make(rec)
    s.telemetry.track("level_reached", game_level=2, time=3)
    assert s.telemetry.queue
    s.toggle_analytics()
    assert s.profile.analytics is False and s.telemetry.queue == []
    s.telemetry.tick(1000.0)
    assert rec.batches == []


# --- Pantalla de permiso -----------------------------------------------------


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


@pytest.fixture
def asking(ask_consent: None) -> GameState:
    return make(None, analytics=None)


def test_first_menu_asks_for_consent_with_no_preselected(asking: GameState):
    from game.telemetry.consent_view import ConsentOption, ConsentScreen

    asking.show_menu()
    assert asking.screen is ConsentScreen.ASK
    assert asking.consent_menu.current is ConsentOption.NO


def test_enter_without_reading_does_not_opt_in(asking: GameState):
    asking.show_menu()
    handle_event(asking, key(pygame.K_RETURN))
    assert asking.profile.analytics is False and asking.screen is Screen.MENU
    assert asking.store.load().analytics is False


def test_choosing_yes_is_saved_and_goes_to_the_menu(asking: GameState):
    asking.show_menu()
    handle_event(asking, key(pygame.K_UP))  # de "No" a "Sí"
    handle_event(asking, key(pygame.K_RETURN))
    assert asking.profile.analytics is True and asking.screen is Screen.MENU
    assert asking.store.load().analytics is True


def test_escape_leaves_it_unanswered_and_does_not_ask_again_this_session(asking: GameState):
    asking.show_menu()
    handle_event(asking, key(pygame.K_ESCAPE))
    assert asking.profile.analytics is None and asking.screen is Screen.MENU
    asking.show_menu()
    assert asking.screen is Screen.MENU
    assert make(None, analytics=None).store.load().analytics is None


def test_an_existing_answer_goes_straight_to_the_menu(ask_consent: None):
    for answer in (True, False):
        s = make(None, analytics=answer)
        s.show_menu()
        assert s.screen is Screen.MENU


def test_menu_option_toggles_and_saves(asking: GameState):
    asking.dismiss_consent()
    from game.ui.menu_items import OPTIONS_MENU

    option = next(o for o in OPTIONS_MENU.options(asking) if o.name == "TOGGLE")
    assert OPTIONS_MENU.labels(asking)[option] == "Enviar datos anónimos: No"
    OPTIONS_MENU.activate(asking, option)
    assert asking.profile.analytics is True and asking.store.load().analytics is True
    assert OPTIONS_MENU.labels(asking)[option] == "Enviar datos anónimos: Sí"
    OPTIONS_MENU.activate(asking, option)
    assert asking.profile.analytics is False
