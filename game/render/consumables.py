"""Dibujado de los consumibles: fila del HUD, flecha al cofre más cercano.

El HUD va debajo de los íconos de habilidades. Qué muestra se decide en `consumable_views`
(puro, testeable sin píxeles). Los íconos salen del `SpriteBank` (armados una vez) y los
textos del caché del HUD (solo se vuelven a armar al cambiar).
"""

from dataclasses import dataclass

import pygame

from game.core.edge_marker import EdgeMarker
from game.i18n import t
from game.items import items_config
from game.items.inventory import Inventory
from game.render import palette as pal
from game.render.art.bosses import boss_arrow
from game.render.edge_arrow import RotatedArrow
from game.render.outline import OutlinedTextCache
from game.render.skills import SKILL_ICON_GAP, SKILL_ICON_LEFT, SKILL_ICON_TOP
from game.render.sprites import SpriteBank
from game.ui import ui_config

ITEM_SLOT = 38  # px de cada casillero
ITEM_ICON_RADIUS = 10  # radio del ícono dibujado dentro del casillero
ITEM_TOP = SKILL_ICON_TOP + ui_config.SKILL_ICON + 30  # debajo del nivel de cada habilidad


@dataclass(frozen=True)
class ConsumableView:
    """Lo que muestra el HUD de un consumible (testeable sin píxeles)."""

    kind: str
    name: str
    count: int
    selected: bool

    @property
    def empty(self) -> bool:
        return self.count == 0

    @property
    def text(self) -> str:
        return f"x{self.count}"


def consumable_views(inventory: Inventory) -> list[ConsumableView]:
    return [
        ConsumableView(kind, t(f"item.{kind}.name"), inventory.count(kind), i == inventory.selected)
        for i, kind in enumerate(inventory.kinds)
    ]


def slot_rects(n: int) -> list[pygame.Rect]:
    """Casilleros en fila, debajo de los íconos de habilidades."""
    return [
        pygame.Rect(
            SKILL_ICON_LEFT + i * (ITEM_SLOT + SKILL_ICON_GAP), ITEM_TOP, ITEM_SLOT, ITEM_SLOT
        )
        for i in range(n)
    ]


def draw_consumable_hud(
    screen: pygame.Surface,
    inventory: Inventory,
    bank: SpriteBank,
    texts: OutlinedTextCache,
    show_hint: bool,
) -> None:
    """Un casillero por consumible con su cantidad; el seleccionado resaltado y con su nombre.

    Los que están en 0 quedan apagados. La pista de teclas se omite en el celular.
    """
    views = consumable_views(inventory)
    selected_name = ""
    for view, rect in zip(views, slot_rects(len(views)), strict=True):
        pygame.draw.rect(screen, pal.PANEL, rect, border_radius=8)
        icon = bank.consumable(view.kind, ITEM_ICON_RADIUS).image
        if view.empty:
            icon = icon.copy()
            icon.set_alpha(70)
        screen.blit(icon, icon.get_rect(center=rect.center))
        edge = pal.ACCENT if view.selected else pal.PANEL_EDGE
        pygame.draw.rect(screen, edge, rect, 3 if view.selected else 2, border_radius=8)
        color = pal.TEXT_DIM if view.empty else pal.TEXT
        count = texts.get(f"item:{view.kind}", view.text, color)
        screen.blit(count, texts.rect(count, bottomright=(rect.right - 2, rect.bottom - 1)))
        if view.selected:
            selected_name = view.name
    y = ITEM_TOP + ITEM_SLOT + 4
    name = texts.get("item:selected", selected_name, pal.ACCENT)
    screen.blit(name, texts.rect(name, topleft=(SKILL_ICON_LEFT, y)))
    if show_hint:
        hint = texts.get("item:hint", t("items.hint"), pal.TEXT_DIM)
        screen.blit(hint, texts.rect(hint, topleft=(SKILL_ICON_LEFT, y + name.get_height())))


class ChestMarkerRenderer:
    """Dibuja la flecha al cofre más cercano: imagen rotada ya armada, solo cambia la opacidad."""

    def __init__(self) -> None:
        self._arrow = RotatedArrow(items_config.CHEST_MARKER.angles)
        self._arrow.set(boss_arrow(items_config.CHEST_ARROW_SIZE, pal.CHEST_ARROW))

    def draw(self, screen: pygame.Surface, marker: EdgeMarker | None) -> None:
        if marker is not None:
            self._arrow.draw(screen, marker)
