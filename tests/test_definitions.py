"""Las definiciones de balance inválidas fallan al cargar, con un mensaje claro."""

import dataclasses

import pytest

from game.combat.weapon_defs import WEAPON_DEFS, WeaponDef
from game.combat.weapons import validate_kinds
from game.core.validation import DefinitionError
from game.entities.enemy_defs import ENEMY_DEFS, EnemyDef
from game.progression.upgrade_defs import UPGRADE_DEFS, UpgradeDef
from game.progression.upgrades import validate_effects
from game.world.wave_defs import WAVES, LevelBreakDef, QuotaDef, ScalingDef, WaveDef, validate_table

BASIC = ENEMY_DEFS["basic"]
BOLT = WEAPON_DEFS["magic_bolt"]
POWER = UPGRADE_DEFS["damage"]
FIRST_WAVE = WAVES[0]


@pytest.mark.parametrize(
    ("base", "changes", "message"),
    [
        (BASIC, {"hp": 0}, "hp debe ser > 0"),
        (BASIC, {"radius": -1}, "radius debe ser > 0"),
        (BASIC, {"speed": -5}, "speed debe ser >= 0"),
        (BASIC, {"coin_chance": 1.5}, "coin_chance debe estar entre 0 y 1"),
        (BASIC, {"coin_chance": -0.1}, "coin_chance debe estar entre 0 y 1"),
        (BASIC, {"coins": 0}, "coin_chance > 0 sin coins"),
        (BASIC, {"death_gems": 3}, "death_gems > 0 sin death_gem_value"),
        (BASIC, {"color": (300, 0, 0)}, "color inválido"),
        (BOLT, {"cooldown": 0}, "cooldown debe ser > 0"),
        (BOLT, {"range": -1}, "range debe ser > 0"),
        (BOLT, {"spread": -0.1}, "spread debe ser >= 0"),
        (POWER, {"max_level": 0}, "max_level debe ser >= 1"),
        (POWER, {"value": 0}, "value debe ser > 0"),
        (FIRST_WAVE, {"spawn_interval": 0}, "spawn_interval debe ser > 0"),
        (FIRST_WAVE, {"level": 0}, "level debe ser >= 1"),
        (FIRST_WAVE, {"weights": {}}, "weights vacío"),
        (FIRST_WAVE, {"weights": {"dragon": 1}}, "tipo de enemigo desconocido: 'dragon'"),
        (FIRST_WAVE, {"weights": {"basic": 0}}, r"weights\[basic\] debe ser > 0"),
    ],
)
def test_out_of_range_value_fails_with_clear_message(base, changes, message):
    with pytest.raises(DefinitionError, match=message):
        dataclasses.replace(base, **changes)


def test_message_names_the_definition():
    with pytest.raises(DefinitionError, match=f"enemigo {BASIC.name!r}"):
        dataclasses.replace(BASIC, hp=0)


@pytest.mark.parametrize("cls", [EnemyDef, WeaponDef, UpgradeDef, WaveDef])
def test_missing_key_fails(cls):
    first = dataclasses.fields(cls)[0].name
    with pytest.raises(TypeError, match="missing"):
        cls(**{first: 0})


def test_typo_in_key_fails():
    fields = {f.name: getattr(BASIC, f.name) for f in dataclasses.fields(BASIC)}
    fields["coin_chanse"] = fields.pop("coin_chance")
    with pytest.raises(TypeError, match="coin_chanse"):
        EnemyDef(**fields)


def test_definitions_are_immutable():
    with pytest.raises(dataclasses.FrozenInstanceError):
        BASIC.hp = 1  # type: ignore[misc]  # justamente lo que se prueba
    with pytest.raises(TypeError):
        FIRST_WAVE.weights["basic"] = 99  # type: ignore[index]  # idem


def test_wave_table_must_start_at_level_one_and_be_sorted():
    validate_table(WAVES)
    with pytest.raises(DefinitionError, match="debe ser el nivel 1"):
        validate_table(WAVES[1:])
    with pytest.raises(DefinitionError, match="no crecientes"):
        validate_table([WAVES[0], WAVES[2], WAVES[1]])
    with pytest.raises(DefinitionError, match="vacía"):
        validate_table([])


def test_unknown_upgrade_effect_fails():
    validate_effects(UPGRADE_DEFS)
    bad = {"x": dataclasses.replace(POWER, effect="fly")}
    with pytest.raises(DefinitionError, match="effect desconocido: 'fly'"):
        validate_effects(bad)


def test_unknown_weapon_kind_fails():
    validate_kinds(WEAPON_DEFS)
    bad = {"x": dataclasses.replace(BOLT, kind="laser")}
    with pytest.raises(DefinitionError, match="kind desconocido: 'laser'"):
        validate_kinds(bad)


@pytest.mark.parametrize(
    ("factory", "message"),
    [
        (lambda: QuotaDef(0, 10, 1.4), "per_tier debe ser >= 1"),
        (lambda: QuotaDef(7, 0, 1.4), "tier_size debe ser >= 1"),
        (lambda: QuotaDef(7, 10, 0.9), "enemy_margin debe ser >= 1"),
        (lambda: LevelBreakDef(0, 1400), "duration debe ser > 0"),
        (lambda: LevelBreakDef(1.5, 0), "magnet_speed debe ser > 0"),
        (lambda: ScalingDef(-0.1, 0, 0, 290), "hp_per_level debe ser >= 0"),
        (lambda: ScalingDef(0, 0, 0, 0), "speed_cap debe ser > 0"),
    ],
)
def test_level_balance_is_validated(factory, message):
    with pytest.raises(DefinitionError, match=message):
        factory()
