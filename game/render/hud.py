"""Dibujado del HUD de la partida: vida, XP con nivel de jugador, nivel de juego, timer,
monedas, mejoras pendientes y jefe."""

import pygame

from game.bosses.fight import BossFight
from game.bosses.gen import tier_for_level
from game.core.state import GameState
from game.i18n import t
from game.render import palette as pal
from game.render.outline import OutlinedTextCache
from game.ui import ui_config
from game.ui.numbers import compact
from game.world.game_level import GameLevel


def format_time(seconds: float) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes:02d}:{secs:02d}"


def game_level_text(level: GameLevel) -> str:
    text = t("hud.game_level", level=level.level)
    return f"{text} · {tier_for_level(level.level).name}" if level.boss_level else text


def hud_texts(state: GameState) -> dict[str, str]:
    """Los textos del HUD, para testear que reflejan el estado sin mirar píxeles."""
    p = state.player
    return {
        "hp": f"{p.hp}/{p.max_hp}",
        "level": t("hud.player_level", level=state.experience.level),
        "game_level": game_level_text(state.game_level),
        "time": format_time(state.elapsed),
        "coins": t(
            "hud.coins", total=compact(state.coins_with_run), run=compact(state.coins_this_run)
        ),
        "pending": t("hud.pending", count=state.pending_count) if state.pending_count else "",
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


def draw_hud(
    screen: pygame.Surface,
    state: GameState,
    texts_cache: OutlinedTextCache,
    coin_icon: pygame.Surface,
) -> None:
    """Todos los textos van con contorno y del caché: se dibujan sobre el mundo."""
    texts = hud_texts(state)
    w = screen.get_width()
    # Barra de XP a lo ancho, arriba de todo
    xp = state.experience
    draw_bar(screen, pygame.Rect(0, 0, w, 8), xp.progress, pal.XP_BAR_BG, pal.XP_BAR_FG)
    lvl = texts_cache.get("level", texts["level"], pal.TEXT)
    screen.blit(lvl, texts_cache.rect(lvl, topright=(w - 12, 14)))
    timer = texts_cache.get("time", texts["time"], pal.TEXT_DIM)  # solo estadística
    glyph_h = lvl.get_height() - 2 * texts_cache.width
    screen.blit(timer, texts_cache.rect(timer, topright=(w - 12, glyph_h + 18)))
    _draw_game_level(screen, state.game_level, texts["game_level"], texts_cache)
    if state.boss_fight is not None:
        _draw_boss_bar(screen, state.boss_fight, texts_cache)

    p = state.player
    bar = pygame.Rect(12, 18, 200, 14)
    draw_bar(screen, bar, p.hp / p.max_hp, pal.HP_BAR_BG, pal.HP_BAR_FG)
    hp_text = texts_cache.get("hp", texts["hp"], pal.TEXT)
    screen.blit(hp_text, texts_cache.rect(hp_text, topleft=(bar.right + 8, bar.y - 3)))
    screen.blit(coin_icon, coin_icon.get_rect(center=(19, bar.bottom + 17)))
    coins = texts_cache.get("coins", texts["coins"], pal.TEXT)
    coins_rect = screen.blit(coins, texts_cache.rect(coins, topleft=(32, bar.bottom + 8)))
    if texts["pending"]:  # a la derecha de las monedas: debajo están las habilidades
        _draw_pending(
            screen,
            texts["pending"],
            texts_cache,
            (coins_rect.right - texts_cache.width + 22, coins_rect.centery),
        )


def _draw_pending(
    screen: pygame.Surface, text: str, texts_cache: OutlinedTextCache, center: tuple[int, int]
) -> None:
    """Mejoras sin elegir: una flecha hacia arriba y "+3", chico, junto a las monedas."""
    x, y = center
    pygame.draw.polygon(screen, pal.ACCENT, [(x, y - 7), (x + 7, y + 1), (x - 7, y + 1)])
    pygame.draw.rect(screen, pal.ACCENT, pygame.Rect(x - 3, y + 1, 6, 6))
    label = texts_cache.get("pending", text, pal.ACCENT)
    screen.blit(label, texts_cache.rect(label, midleft=(x + 13, y)))


def _draw_game_level(
    screen: pygame.Surface, level: GameLevel, text: str, texts_cache: OutlinedTextCache
) -> None:
    cx = screen.get_width() // 2
    label = texts_cache.get("game_level", text, pal.TEXT)
    rect = texts_cache.rect(label, midtop=(cx, 14))
    screen.blit(label, rect)
    bar = pygame.Rect(0, 0, ui_config.LEVEL_BAR_W, ui_config.LEVEL_BAR_H)
    bar.midtop = (cx, rect.bottom + 2 - 2 * texts_cache.width)  # debajo de las letras
    draw_bar(screen, bar, level.progress, pal.LEVEL_BAR_BG, pal.LEVEL_BAR_FG)


def _draw_boss_bar(
    screen: pygame.Surface, fight: BossFight, texts_cache: OutlinedTextCache
) -> None:
    boss = fight.boss
    w = screen.get_width()
    bar = pygame.Rect(0, 0, ui_config.BOSS_BAR_W, ui_config.BOSS_BAR_H)
    bar.midtop = (w // 2, 56)  # debajo del nivel de juego
    draw_bar(screen, bar, boss.hp / boss.max_hp, pal.BOSS_BAR_BG, pal.BOSS_BAR_FG)
    pygame.draw.rect(screen, pal.TEXT, bar, 1)
    name = texts_cache.get("boss", fight.spec.label, pal.TEXT)
    screen.blit(name, texts_cache.rect(name, midtop=(w // 2, bar.bottom + 4)))


def draw_checkpoint_notice(screen: pygame.Surface, font: pygame.font.Font) -> None:
    """Aviso breve al vencer un jefe, debajo de la barra de nivel."""
    label = font.render(t("hud.checkpoint"), True, pal.ACCENT)
    screen.blit(label, label.get_rect(midtop=(screen.get_width() // 2, 96)))
