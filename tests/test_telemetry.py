"""Métricas anónimas (carta 41): cola, permiso, lotes, adaptador de PostHog y eventos."""

import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from game.core.validation import DefinitionError
from game.telemetry import telemetry_config
from game.telemetry.event_defs import EVENTS, EventDef
from game.telemetry.posthog import (
    PostHogSender,
    anon_id,
    create_sender,
    fetch_script,
    payload,
    read_key,
)
from game.telemetry.telemetry import Telemetry

NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
LEVEL_REACHED = {"game_level": 2, "time": 30}


class Recorder:
    def __init__(self) -> None:
        self.batches: list[list[dict[str, object]]] = []

    def send(self, batch: list[dict[str, object]]) -> None:
        self.batches.append(batch)

    @property
    def events(self) -> list[str]:
        return [str(e["event"]) for batch in self.batches for e in batch]


class Failing:
    def __init__(self) -> None:
        self.calls = 0

    def send(self, batch: list[dict[str, object]]) -> None:
        self.calls += 1
        raise ConnectionError("sin red")


def telemetry(sender: object, consent: bool | None = True) -> Telemetry:
    return Telemetry(sender, lambda: consent, "anon-1", now=lambda: NOW)  # type: ignore[arg-type]


def spam(t: Telemetry, n: int = 50) -> None:
    for _ in range(n):
        t.track("level_reached", **LEVEL_REACHED)
        t.tick(10.0)


# --- Permiso -----------------------------------------------------------------


@pytest.mark.parametrize("consent", [None, False])
def test_without_consent_nothing_is_queued_or_sent(consent):
    sender = Recorder()
    t = telemetry(sender, consent)
    spam(t)
    t.track("run_ended", cause="contact", game_level=1, time=5, player_level=1, coins=0)
    t.flush()
    assert sender.batches == [] and t.queue == []


def test_without_sender_nothing_is_queued():
    t = telemetry(None)
    spam(t)
    assert t.queue == []


def test_consent_is_read_on_every_event():
    consent: list[bool | None] = [None]
    sender = Recorder()
    t = Telemetry(sender, lambda: consent[0], "anon-1")
    t.track("level_reached", **LEVEL_REACHED)
    consent[0] = True
    t.track("level_reached", **LEVEL_REACHED)
    assert len(t.queue) == 1


def test_revoking_consent_drops_the_queue():
    sender = Recorder()
    t = telemetry(sender)
    t.track("level_reached", **LEVEL_REACHED)
    assert len(t.queue) == 1
    t.forget()
    t.tick(1000.0)
    assert t.queue == [] and sender.batches == []


# --- Lotes -------------------------------------------------------------------


def test_events_are_sent_in_batches_not_one_by_one():
    sender = Recorder()
    t = telemetry(sender)
    for _ in range(telemetry_config.BATCH_SIZE - 1):
        t.track("level_reached", **LEVEL_REACHED)
    assert sender.batches == []
    t.track("level_reached", **LEVEL_REACHED)
    assert len(sender.batches) == 1 and len(sender.batches[0]) == telemetry_config.BATCH_SIZE
    assert t.queue == []


def test_queue_is_sent_after_the_wait_with_ticks():
    sender = Recorder()
    t = telemetry(sender)
    t.track("level_reached", **LEVEL_REACHED)
    t.tick(telemetry_config.FLUSH_SECONDS - 1)
    assert sender.batches == []
    t.tick(1.0)
    assert sender.events == ["level_reached"]
    t.tick(1000.0)  # sin cola no manda nada más
    assert len(sender.batches) == 1


def test_start_and_end_of_a_run_are_sent_right_away():
    sender = Recorder()
    t = telemetry(sender)
    t.track("run_started", start_level=1, shop={"damage": 1})
    t.track("run_ended", cause="abandon", game_level=3, time=60, player_level=4, coins=7)
    assert sender.events == ["run_started", "run_ended"]


def test_event_shape_is_anonymous_and_timestamped():
    sender = Recorder()
    t = telemetry(sender)
    t.track("run_started", start_level=1, shop={})
    (event,) = sender.batches[0]
    assert event == {
        "event": "run_started",
        "properties": {
            "start_level": 1,
            "shop": {},
            "distinct_id": "anon-1",
            "$process_person_profile": False,
        },
        "timestamp": NOW.isoformat(),
    }


# --- Errores -----------------------------------------------------------------


def test_a_failing_sender_never_raises_and_the_batch_is_dropped():
    sender = Failing()
    t = telemetry(sender)
    for _ in range(telemetry_config.BATCH_SIZE):
        t.track("level_reached", **LEVEL_REACHED)  # llena el lote: el envío falla
    t.track("run_started", start_level=1, shop={})  # flush_now: falla otra vez
    t.track("level_reached", **LEVEL_REACHED)
    t.tick(1000.0)
    t.flush()
    assert sender.calls == 3 and t.queue == []  # sin reintentos ni acumulación


def test_unknown_event_is_a_programming_error():
    with pytest.raises(ValueError, match="desconocido"):
        telemetry(Recorder()).track("nope")


@pytest.mark.parametrize("props", [{}, {"game_level": 1}, {"game_level": 1, "time": 2, "extra": 3}])
def test_wrong_fields_are_a_programming_error(props):
    with pytest.raises(ValueError, match="level_reached"):
        telemetry(Recorder()).track("level_reached", **props)


def test_invalid_events_fail_even_without_consent():
    with pytest.raises(ValueError):
        telemetry(None, None).track("level_reached", game_level=1)


# --- Definiciones ------------------------------------------------------------


def test_the_five_events_of_the_card_are_defined():
    assert set(EVENTS) == {
        "run_started",
        "level_reached",
        "boss_result",
        "run_ended",
        "shop_purchase",
    }
    assert all(name == d.name for name, d in EVENTS.items())


@pytest.mark.parametrize(
    "args",
    [
        ("RunStarted", ("a",)),
        ("run-started", ("a",)),
        ("ok", ()),
        ("ok", ("a", "a")),
        ("ok", ("Bad",)),
    ],
)
def test_invalid_event_definitions_fail_on_load(args):
    with pytest.raises(DefinitionError):
        EventDef(*args)


# --- Adaptador de PostHog ----------------------------------------------------


def test_payload_is_the_posthog_batch_body():
    batch: list[dict[str, object]] = [{"event": "x", "properties": {"a": 1}}]
    assert json.loads(payload("phc_key", batch)) == {"api_key": "phc_key", "batch": batch}


def test_read_key(tmp_path: Path):
    path = tmp_path / "key.txt"
    assert read_key(path) is None  # no existe
    path.write_text("  \n", encoding="utf-8")
    assert read_key(path) is None  # en blanco
    path.write_text(" phc_abc\n", encoding="utf-8")
    assert read_key(path) == "phc_abc"


class FakeLocalStorage:
    def __init__(self) -> None:
        self.items: dict[str, str] = {}

    def getItem(self, key: str) -> str | None:
        return self.items.get(key)

    def setItem(self, key: str, value: str) -> None:
        self.items[key] = value


def test_anon_id_is_random_created_once_and_reused():
    ls = FakeLocalStorage()
    first = anon_id(ls)
    assert first and ls.items == {telemetry_config.ANON_ID_KEY: first}
    assert anon_id(ls) == first
    assert anon_id(FakeLocalStorage()) != first


def test_fetch_script_escapes_the_body_as_a_js_literal():
    body = payload("k", [{"event": 'a"b\n</script>'}])
    script = fetch_script("https://x.example/batch/", body)
    assert json.dumps(body) in script and "keepalive: true" in script
    assert ".catch(" in script  # sin red o con adblock no explota


@pytest.fixture
def browser(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    window = SimpleNamespace(evaluated=[])
    window.eval = window.evaluated.append
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setattr(platform, "window", window, raising=False)
    return window


def test_sender_posts_the_batch_through_fetch(browser: SimpleNamespace):
    PostHogSender("phc_key", "https://eu.i.posthog.com/").send([{"event": "x"}])
    (script,) = browser.evaluated
    assert "https://eu.i.posthog.com/batch/" in script and "phc_key" in script


def key_file(tmp_path: Path, text: str = "phc_abc") -> Path:
    path = tmp_path / "key.txt"
    path.write_text(text, encoding="utf-8")
    return path


def test_no_sender_on_desktop_even_in_a_production_host(tmp_path: Path):
    assert create_sender("last-watchman.pages.dev", key_file(tmp_path)) is None


@pytest.mark.parametrize("host", ["last-watchman.pages.dev", "html-classic.itch.zone"])
def test_sender_in_production_and_itch(browser: SimpleNamespace, tmp_path: Path, host: str):
    assert isinstance(create_sender(host, key_file(tmp_path)), PostHogSender)


@pytest.mark.parametrize(
    "host", [None, "localhost", "dev.last-watchman.pages.dev", "card-41.last-watchman.pages.dev"]
)
def test_no_sender_outside_production(browser: SimpleNamespace, tmp_path: Path, host):
    assert create_sender(host, key_file(tmp_path)) is None


def test_no_sender_without_a_key(browser: SimpleNamespace, tmp_path: Path):
    assert create_sender("last-watchman.pages.dev", tmp_path / "missing.txt") is None
    assert create_sender("last-watchman.pages.dev", key_file(tmp_path, "\n")) is None
