"""Dibujado del HUD de la partida: vida, XP con nivel, timer, monedas y jefe."""

import pygame

from game import config
from game.enemy import Enemy
from game.enemy_defs import ENEMY_DEFS
from game.state import GameState


def format_time(seconds: float) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes:02d}:{secs:02d}"


def hud_texts(state: GameState) -> dict[str, str]:
    """Los textos del HUD, para testear que reflejan el estado sin mirar píxeles."""
    p = state.player
    return {
        "hp": f"{p.hp}/{p.max_hp}",
        "level": f"Nivel {state.experience.level}",
        "time": format_time(state.elapsed),
        "coins": str(state.run_coins),
    }


def draw_bar(  # noqa: PLR0913, PLR0917 - rectángulo, proporción y colores de la barra
    screen: pygame.Surface,
    rect: pygame.Rect,
    ratio: float,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int],
) -> None:
    """Barra de progreso: fondo y relleno proporcional a `ratio` (0..1)."""
    pygame.draw.rect(screen, bg, rect)
    fill = rect.copy()
    fill.width = round(rect.width * max(0.0, min(1.0, ratio)))
    pygame.draw.rect(screen, fg, fill)


def draw_hud(screen: pygame.Surface, state: GameState, font: pygame.font.Font) -> None:
    texts = hud_texts(state)
    w = screen.get_width()
    # Barra de XP a lo ancho, arriba de todo
    xp = state.experience
    draw_bar(screen, pygame.Rect(0, 0, w, 8), xp.progress, config.XP_BAR_BG, config.XP_BAR_FG)
    lvl = font.render(texts["level"], True, config.TEXT_COLOR)
    screen.blit(lvl, lvl.get_rect(topright=(w - 12, 14)))
    timer = font.render(texts["time"], True, config.TEXT_COLOR)
    screen.blit(timer, timer.get_rect(midtop=(w // 2, 14)))
    if state.boss is not None:
        _draw_boss_bar(screen, state.boss, font)

    p = state.player
    bar = pygame.Rect(12, 18, 200, 14)
    draw_bar(screen, bar, p.hp / p.max_hp, config.HP_BAR_BG, config.HP_BAR_FG)
    hp_text = font.render(texts["hp"], True, config.TEXT_COLOR)
    screen.blit(hp_text, (bar.right + 8, bar.y - 3))
    pygame.draw.circle(screen, config.COIN_COLOR, (19, bar.bottom + 17), 7)
    coins = font.render(texts["coins"], True, config.TEXT_COLOR)
    screen.blit(coins, (32, bar.bottom + 8))


def _draw_boss_bar(screen: pygame.Surface, boss: Enemy, font: pygame.font.Font) -> None:
    w = screen.get_width()
    bar = pygame.Rect(0, 0, config.BOSS_BAR_W, config.BOSS_BAR_H)
    bar.midtop = (w // 2, 44)
    draw_bar(screen, bar, boss.hp / boss.max_hp, config.BOSS_BAR_BG, config.BOSS_BAR_FG)
    pygame.draw.rect(screen, config.TEXT_COLOR, bar, 1)
    name = font.render(ENEMY_DEFS[boss.kind].name, True, config.TEXT_COLOR)
    screen.blit(name, name.get_rect(midtop=(w // 2, bar.bottom + 4)))
