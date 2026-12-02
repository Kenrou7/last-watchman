"""Dibujado de las habilidades: íconos con recarga en el HUD y efectos en el mapa.

Los efectos van después de la luz del farol (se ven siempre, como los ataques
enemigos). Hay pocos a la vez (los limita la recarga), así que se dibujan con
primitivas; las superficies con transparencia se arman una vez por radio.
"""

import math
from dataclasses import dataclass

import pygame

from game import config
from game import palette as pal
from game.input import SKILL_KEYS
from game.skill_defs import SKILL_DEFS
from game.skill_effects import Flash, Shell, SkillField
from game.skills import SkillSlots
from game.validation import require

SKILL_ICON_GAP = 16  # px entre íconos
SKILL_ICON_MARGIN = 14  # px desde el borde de abajo
ARC_JITTER = 10  # px que se aparta del recorrido el zigzag del rayo
FLASK_RADIUS = 7
SHADOW_SIZE = (22, 10)

SKILL_ICONS: dict[str, pal.Color] = {"coil": pal.COIL_ARC, "mortar": pal.OIL_ICON, "bell": pal.GOLD}
_missing = set(SKILL_DEFS) - set(SKILL_ICONS)
require(not _missing, "render_skills.SKILL_ICONS", f"faltan colores para {sorted(_missing)}")


@dataclass(frozen=True)
class SlotView:
    """Lo que muestra el HUD de un espacio de habilidad (testeable sin píxeles)."""

    key: str  # "Q" o "E"
    skill: str | None  # id de la habilidad, o None si el espacio está vacío
    name: str
    charge: float  # 0 recién usada, 1 lista
    seconds: str  # recarga que falta ("" si está lista)


def slot_views(skills: SkillSlots) -> list[SlotView]:
    keys = {slot: pygame.key.name(k).upper() for k, slot in SKILL_KEYS.items()}
    views = []
    for i, s in enumerate(skills.slots):
        if s is None:
            views.append(SlotView(keys[i], None, "", 0.0, ""))
            continue
        seconds = "" if s.ready else f"{math.ceil(s.cooldown_left)}"
        views.append(SlotView(keys[i], s.id, s.d.name, s.charge, seconds))
    return views


def skill_icon_rects(w: int, h: int, n: int) -> list[pygame.Rect]:
    """Íconos centrados abajo, uno al lado del otro."""
    size = config.SKILL_ICON
    total = n * size + (n - 1) * SKILL_ICON_GAP
    x0 = (w - total) // 2
    y = h - SKILL_ICON_MARGIN - size
    return [pygame.Rect(x0 + i * (size + SKILL_ICON_GAP), y, size, size) for i in range(n)]


def draw_skill_hud(screen: pygame.Surface, skills: SkillSlots, font: pygame.font.Font) -> None:
    """Un ícono por espacio con su tecla; mientras recarga, tapado de abajo hacia arriba."""
    views = slot_views(skills)
    for view, rect in zip(views, skill_icon_rects(*screen.get_size(), len(views)), strict=True):
        pygame.draw.rect(screen, pal.PANEL, rect, border_radius=8)
        if view.skill is not None:
            color = SKILL_ICONS[view.skill]
            pygame.draw.circle(screen, color, rect.center, rect.width // 3)
            initial = font.render(view.name[:1], True, pal.OUTLINE)
            screen.blit(initial, initial.get_rect(center=rect.center))
            if view.charge < 1:
                cover = pygame.Surface((rect.width, round(rect.height * (1 - view.charge))))
                cover.set_alpha(pal.SKILL_COOLDOWN[3])
                cover.fill(pal.SKILL_COOLDOWN[:3])
                screen.blit(cover, (rect.x, rect.y))
                secs = font.render(view.seconds, True, pal.TEXT)
                screen.blit(secs, secs.get_rect(center=rect.center))
        edge = pal.ACCENT if view.skill is not None and view.charge >= 1 else pal.PANEL_EDGE
        pygame.draw.rect(screen, edge, rect, 2, border_radius=8)
        key = font.render(view.key, True, pal.TEXT)
        screen.blit(key, key.get_rect(midbottom=(rect.centerx, rect.top - 2)))


class SkillFxRenderer:
    """Rayos, frascos con sombra, charcos de fuego, ondas y explosiones."""

    def __init__(self) -> None:
        self._discs: dict[tuple[int, pal.ColorA], pygame.Surface] = {}
        self._shadow = pygame.Surface(SHADOW_SIZE, pygame.SRCALPHA)
        pygame.draw.ellipse(self._shadow, pal.SHADOW, self._shadow.get_rect())

    def _disc(self, radius: int, color: pal.ColorA) -> pygame.Surface:
        key = (radius, color)
        surf = self._discs.get(key)
        if surf is None:
            surf = self._discs[key] = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
            pygame.draw.circle(surf, color, (radius, radius), radius)
        return surf

    def draw_ground(
        self, screen: pygame.Surface, field: SkillField, cam: tuple[float, float]
    ) -> None:
        """Charcos de fuego: en el suelo, debajo de los enemigos."""
        cx, cy = cam
        for p in field.puddles:
            disc = self._disc(round(p.radius), pal.OIL_FLAME)
            screen.blit(disc, disc.get_rect(center=(round(p.x - cx), round(p.y - cy))))

    def draw(self, screen: pygame.Surface, field: SkillField, cam: tuple[float, float]) -> None:
        """Frascos en vuelo, rayos, ondas y explosiones: encima de todo, después de la luz."""
        cx, cy = cam
        for shell in field.shells:
            self._draw_shell(screen, shell, cx, cy)
        for f in field.flashes:
            self._draw_flash(screen, f, cx, cy)

    def _draw_shell(self, screen: pygame.Surface, shell: Shell, cx: float, cy: float) -> None:
        gx, gy = shell.ground
        ground = (round(gx - cx), round(gy - cy))
        screen.blit(self._shadow, self._shadow.get_rect(center=ground))
        flask = (ground[0], round(ground[1] - shell.altitude))
        pygame.draw.circle(screen, pal.OIL_FLASK, flask, FLASK_RADIUS)
        pygame.draw.circle(screen, pal.OUTLINE, flask, FLASK_RADIUS, 1)

    def _draw_flash(self, screen: pygame.Surface, f: Flash, cx: float, cy: float) -> None:
        fade = f.left / f.duration  # 1 al aparecer, 0 al irse
        points = [(round(x - cx), round(y - cy)) for x, y in f.points]
        if f.kind == "arc":
            path = zigzag(points, f.left)
            pygame.draw.lines(screen, pal.COIL_ARC, False, path, 4)
            pygame.draw.lines(screen, pal.COIL_CORE, False, path, 1)
        elif f.kind == "bell":
            radius = max(2, round(f.radius * (1 - fade)))
            pygame.draw.circle(screen, pal.BELL_WAVE, points[0], radius, 3)
        elif f.kind == "blast":
            disc = self._disc(round(f.radius), pal.OIL_BLAST).copy()
            disc.set_alpha(round(255 * fade))
            screen.blit(disc, disc.get_rect(center=points[0]))


def zigzag(points: list[tuple[int, int]], phase: float) -> list[tuple[int, int]]:
    """El recorrido del rayo con un quiebre a mitad de cada tramo, que tiembla con `phase`."""
    out = [points[0]]
    for i, (b, a) in enumerate(zip(points[1:], points, strict=False)):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1.0
        off = ARC_JITTER * math.sin(phase * 40 + i * 2.1)
        mid = (
            round((a[0] + b[0]) / 2 - dy / length * off),
            round((a[1] + b[1]) / 2 + dx / length * off),
        )
        out += [mid, b]
    return out
