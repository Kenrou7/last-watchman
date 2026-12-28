"""Cofres del mapa (datos de balance): cada cuánto aparecen, cuántos y qué dan."""

from collections.abc import Mapping
from dataclasses import dataclass

from game.core.validation import require, require_known, require_positive

# Qué puede dar un cofre; cada uno tiene su peso en `rewards`.
REWARD_CONSUMABLES = "consumables"
REWARD_COINS = "coins"
REWARD_SKILL = "skill"
REWARD_KINDS = (REWARD_CONSUMABLES, REWARD_COINS, REWARD_SKILL)


@dataclass(frozen=True)
class ChestDef:
    interval: float  # s entre un cofre nuevo y el siguiente (solo corre con lugar libre)
    max_chests: int  # tope de cofres en el mapa
    min_player_distance: float  # px: no aparecen más cerca del jugador que esto
    radius: float  # px del cofre
    rewards: Mapping[str, float]  # tipo de recompensa → peso relativo
    consumables_count: int  # consumibles que da la recompensa "consumables"
    coins: int  # monedas que da la recompensa "coins"

    def __post_init__(self) -> None:
        owner = "cofres"
        require_positive(
            owner,
            interval=self.interval,
            max_chests=self.max_chests,
            min_player_distance=self.min_player_distance,
            radius=self.radius,
            consumables_count=self.consumables_count,
            coins=self.coins,
        )
        for kind, w in self.rewards.items():
            require_known(owner, "recompensa", kind, REWARD_KINDS)
            require(w >= 0, owner, f"peso de {kind!r} debe ser >= 0 (es {w})")
        require(sum(self.rewards.values()) > 0, owner, "rewards necesita algún peso > 0")


CHESTS = ChestDef(
    interval=40.0,
    max_chests=3,
    min_player_distance=900.0,
    radius=18.0,
    rewards={REWARD_CONSUMABLES: 0.6, REWARD_COINS: 0.35, REWARD_SKILL: 0.05},
    consumables_count=2,
    coins=20,
)
