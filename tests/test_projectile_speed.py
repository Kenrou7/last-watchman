"""Los proyectiles escalan con la velocidad de movimiento del jugador (#50)."""

import math

import pytest

from game.combat.weapon_defs import (
    PROJECTILE_SPEED_MARGIN,
    WEAPON_DEFS,
    WeaponDef,
    validate_speed_margin,
)
from game.combat.weapons import Projectile, create_weapon
from game.core.validation import DefinitionError
from game.entities.enemy import Enemy
from game.entities.entity_config import PLAYER_RADIUS, PLAYER_SPEED
from game.entities.player import Player
from game.progression.upgrades import EFFECTS, Modifiers

SHOP_STEP = 0.05  # una compra de "Agilidad" en la tienda


def player_with_speed_bonus(bonus: float) -> tuple[Player, Modifiers]:
    """Jugador al que se le sumó `bonus` de velocidad por el mismo camino que mejoras y tienda."""
    player, mods = Player(1000, 1000, PLAYER_SPEED, PLAYER_RADIUS), Modifiers()
    if bonus:
        EFFECTS["move_speed_mult"](player, mods, bonus)
    return player, mods


def fire(weapon_id: str, player: Player, mods: Modifiers) -> Projectile:
    target = Enemy(player.x + 100, player.y, 0, 14, 10, hp=20)
    shots = create_weapon(weapon_id).update(0.0, player, [target], mods)
    assert shots, "tenía un objetivo a tiro y no disparó"
    return shots[0]


def speed_of(p: Projectile) -> float:
    return math.hypot(p.vx, p.vy)


@pytest.mark.parametrize("weapon_id", list(WEAPON_DEFS))
def test_base_speed_is_unchanged(weapon_id: str) -> None:
    player, mods = player_with_speed_bonus(0.0)
    assert speed_of(fire(weapon_id, player, mods)) == pytest.approx(
        WEAPON_DEFS[weapon_id].projectile_speed
    )


@pytest.mark.parametrize("weapon_id", list(WEAPON_DEFS))
@pytest.mark.parametrize("purchases", [0, 1, 15, 200, 10_000])
def test_projectiles_outrun_player_by_margin(weapon_id: str, purchases: int) -> None:
    # Botas al máximo (10 x 10 %) más la tienda sin máximo.
    player, mods = player_with_speed_bonus(1.0 + purchases * SHOP_STEP)
    bullet = speed_of(fire(weapon_id, player, mods))
    assert bullet >= PROJECTILE_SPEED_MARGIN * player.speed - 1e-6
    assert bullet > player.speed


@pytest.mark.parametrize("bonus", [0.0, 0.74, 5.0])
def test_range_does_not_change_with_speed(bonus: float) -> None:
    player, mods = player_with_speed_bonus(bonus)
    p = fire("magic_bolt", player, mods)
    assert p.max_distance == WEAPON_DEFS["magic_bolt"].range
    x0 = p.x
    while p.alive:
        p.update(1 / 60)
    traveled = p.x - x0
    step = speed_of(p) / 60
    assert WEAPON_DEFS["magic_bolt"].range <= traveled < WEAPON_DEFS["magic_bolt"].range + step


def test_slow_weapon_fails_at_load() -> None:
    slow = {
        "slow": WeaponDef(
            kind="projectile",
            name="Lenta",
            damage=1,
            cooldown=1,
            projectile_speed=PLAYER_SPEED * PROJECTILE_SPEED_MARGIN - 1,
            range=100,
            projectile_radius=1,
            spread=0,
        )
    }
    with pytest.raises(DefinitionError):
        validate_speed_margin(slow)
    validate_speed_margin(WEAPON_DEFS)
