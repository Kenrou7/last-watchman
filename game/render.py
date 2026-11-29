"""Dibujado: lee el estado y pinta la pantalla. No modifica el estado."""

import math

import pygame

from game import config
from game.enemy import Enemy
from game.enemy_defs import ENEMY_DEFS
from game.render_shop import draw_shop
from game.state import GameState
from game.ui import upgrade_card_rects
from game.upgrade_defs import UPGRADE_DEFS


def summary_lines(state: GameState) -> list[str]:
    s = state.summary()
    minutes, seconds = divmod(int(s["time"]), 60)
    return [
        f"Tiempo sobrevivido: {minutes:02d}:{seconds:02d}",
        f"Nivel alcanzado: {s['level']}",
        f"Enemigos eliminados: {s['kills']}",
        f"Monedas ganadas: {s['coins']}  (total: {state.total_coins})",
    ]


def _on_screen(sx: float, sy: float, r: float, w: int, h: int) -> bool:
    return -r <= sx <= w + r and -r <= sy <= h + r


def _draw_bar(  # noqa: PLR0913, PLR0917 - rectángulo, proporción y colores de la barra
    screen: pygame.Surface,
    rect: pygame.Rect,
    ratio: float,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int],
) -> None:
    """Barra de progreso: fondo y relleno proporcional a `ratio` (0..1)."""
    pygame.draw.rect(screen, bg, rect)
    fill = rect.copy()
    fill.width = round(rect.width * min(1.0, ratio))
    pygame.draw.rect(screen, fg, fill)


class Renderer:
    def __init__(self) -> None:
        self.font = pygame.font.Font(None, config.FONT_SIZE)
        self.big_font = pygame.font.Font(None, 96)
        self.hello = self.font.render(config.HELLO_TEXT, True, config.TEXT_COLOR)
        self.game_over_title = self.big_font.render("GAME OVER", True, config.TEXT_COLOR)
        self.game_over_hint = self.font.render(
            "R o Enter para reiniciar · T para la tienda", True, config.TEXT_COLOR
        )
        self.overlay = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.overlay.fill(config.GAME_OVER_OVERLAY)
        self.choice_overlay = pygame.Surface(
            (config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA
        )
        self.choice_overlay.fill(config.UPGRADE_OVERLAY)
        self.mid_font = pygame.font.Font(None, 40)

    def draw(self, screen: pygame.Surface, state: GameState) -> None:
        cam = state.camera
        screen.fill(config.OUT_OF_MAP_COLOR)
        map_rect = pygame.Rect(-cam.x, -cam.y, state.map_w, state.map_h)
        screen.fill(config.BACKGROUND_COLOR, map_rect.clip(screen.get_rect()))
        self._draw_grid(screen, state)
        pygame.draw.rect(screen, config.MAP_BORDER_COLOR, map_rect, 3)

        self._draw_gems(screen, state)
        self._draw_coins(screen, state)
        self._draw_enemies(screen, state)
        self._draw_projectiles(screen, state)
        self._draw_player(screen, state)
        self._draw_hud(screen, state)
        if state.game_over:
            self._draw_game_over(screen, state)
        elif state.choosing:
            self._draw_upgrade_choice(screen, state)

    def _draw_upgrade_choice(self, screen: pygame.Surface, state: GameState) -> None:
        choices = state.upgrades
        offer = choices.offer
        if offer is None:
            return
        screen.blit(self.choice_overlay, (0, 0))
        w, h = screen.get_size()
        title = self.big_font.render(f"¡Nivel {state.experience.level}!", True, config.TEXT_COLOR)
        screen.blit(title, title.get_rect(center=(w // 2, h // 2 - 150)))
        hint = self.font.render(
            "Elegí una mejora: clic, 1/2/3 o flechas + Enter", True, config.TEXT_COLOR
        )
        screen.blit(hint, hint.get_rect(center=(w // 2, h // 2 - 95)))

        for i, (uid, rect) in enumerate(
            zip(offer, upgrade_card_rects(w, h, len(offer)), strict=True)
        ):
            d = UPGRADE_DEFS[uid]
            pygame.draw.rect(screen, config.UPGRADE_CARD_BG, rect, border_radius=12)
            if i == choices.selected:
                pygame.draw.rect(screen, config.UPGRADE_CARD_SELECTED, rect, 4, border_radius=12)
            lvl = choices.levels.get(uid, 0)
            lines = [
                (self.font, f"[{i + 1}]"),
                (self.mid_font, d.name),
                (self.font, d.description),
                (self.font, f"Nivel {lvl + 1} de {d.max_level}"),
            ]
            y = rect.y + 22
            for font, text in lines:
                surf = font.render(text, True, config.TEXT_COLOR)
                screen.blit(surf, surf.get_rect(midtop=(rect.centerx, y)))
                y += surf.get_height() + 14

    def _draw_enemies(self, screen: pygame.Surface, state: GameState) -> None:
        cam = state.camera
        w, h = screen.get_size()
        for e in state.enemies:
            sx, sy = e.x - cam.x, e.y - cam.y
            r = e.radius
            if _on_screen(sx, sy, r, w, h):
                color = config.ENEMY_HIT_COLOR if e.flash > 0 else ENEMY_DEFS[e.kind].color
                pygame.draw.circle(screen, color, (round(sx), round(sy)), r)

    def _draw_gems(self, screen: pygame.Surface, state: GameState) -> None:
        cam = state.camera
        w, h = screen.get_size()
        for g in state.gems:
            sx, sy = round(g.x - cam.x), round(g.y - cam.y)
            r = g.radius + (3 if g.value > 1 else 0)
            if _on_screen(sx, sy, r, w, h):
                color = config.GEM_BIG_COLOR if g.value > 1 else config.GEM_COLOR
                pygame.draw.polygon(
                    screen, color, [(sx, sy - r), (sx + r, sy), (sx, sy + r), (sx - r, sy)]
                )

    def _draw_coins(self, screen: pygame.Surface, state: GameState) -> None:
        cam = state.camera
        w, h = screen.get_size()
        for c in state.coins:
            sx, sy = round(c.x - cam.x), round(c.y - cam.y)
            r = c.radius
            if _on_screen(sx, sy, r, w, h):
                pygame.draw.circle(screen, config.COIN_COLOR, (sx, sy), r)
                pygame.draw.circle(screen, config.OUT_OF_MAP_COLOR, (sx, sy), r, 1)

    def _draw_projectiles(self, screen: pygame.Surface, state: GameState) -> None:
        cam = state.camera
        for pr in state.projectiles:
            pygame.draw.circle(
                screen,
                config.PROJECTILE_COLOR,
                (round(pr.x - cam.x), round(pr.y - cam.y)),
                pr.radius,
            )

    def _draw_player(self, screen: pygame.Surface, state: GameState) -> None:
        p = state.player
        px, py = state.camera.world_to_screen(p.x, p.y)
        # Parpadeo mientras está invulnerable
        hit = p.invulnerable_for > 0 and int(p.invulnerable_for * 20) % 2 == 0
        color = config.PLAYER_HIT_COLOR if hit else config.PLAYER_COLOR
        pygame.draw.circle(screen, color, (round(px), round(py)), p.radius)

    def _draw_hud(self, screen: pygame.Surface, state: GameState) -> None:
        # Barra de XP a lo ancho, arriba de todo
        xp = state.experience
        w = screen.get_width()
        _draw_bar(screen, pygame.Rect(0, 0, w, 8), xp.progress, config.XP_BAR_BG, config.XP_BAR_FG)
        lvl = self.font.render(f"Nivel {xp.level}", True, config.TEXT_COLOR)
        screen.blit(lvl, lvl.get_rect(topright=(w - 12, 14)))
        minutes, seconds = divmod(int(state.elapsed), 60)
        timer = self.font.render(f"{minutes:02d}:{seconds:02d}", True, config.TEXT_COLOR)
        screen.blit(timer, timer.get_rect(midtop=(w // 2, 14)))
        if state.boss is not None:
            self._draw_boss_bar(screen, state.boss)

        screen.blit(self.hello, (12, 14))
        p = state.player
        bar = pygame.Rect(12, 40, 200, 14)
        _draw_bar(screen, bar, p.hp / p.max_hp, config.HP_BAR_BG, config.HP_BAR_FG)
        hp_text = self.font.render(f"{p.hp}/{p.max_hp}", True, config.TEXT_COLOR)
        screen.blit(hp_text, (bar.right + 8, bar.y - 3))
        pygame.draw.circle(screen, config.COIN_COLOR, (19, bar.bottom + 17), 7)
        coins = self.font.render(str(state.run_coins), True, config.TEXT_COLOR)
        screen.blit(coins, (32, bar.bottom + 8))

    def _draw_boss_bar(self, screen: pygame.Surface, boss: Enemy) -> None:
        w = screen.get_width()
        bar = pygame.Rect(0, 0, config.BOSS_BAR_W, config.BOSS_BAR_H)
        bar.midtop = (w // 2, 44)
        _draw_bar(screen, bar, boss.hp / boss.max_hp, config.BOSS_BAR_BG, config.BOSS_BAR_FG)
        pygame.draw.rect(screen, config.TEXT_COLOR, bar, 1)
        name = self.font.render(ENEMY_DEFS[boss.kind].name, True, config.TEXT_COLOR)
        screen.blit(name, name.get_rect(midtop=(w // 2, bar.bottom + 4)))

    def _draw_game_over(self, screen: pygame.Surface, state: GameState) -> None:
        screen.blit(self.overlay, (0, 0))
        if state.shop.open:
            draw_shop(screen, state, self.big_font, self.font)
            return
        cx, cy = screen.get_rect().center
        screen.blit(self.game_over_title, self.game_over_title.get_rect(center=(cx, cy - 150)))
        y = cy - 80
        for line in summary_lines(state):
            surf = self.mid_font.render(line, True, config.TEXT_COLOR)
            screen.blit(surf, surf.get_rect(center=(cx, y)))
            y += 44
        screen.blit(self.game_over_hint, self.game_over_hint.get_rect(center=(cx, y + 30)))

    def _draw_grid(self, screen: pygame.Surface, state: GameState) -> None:
        # Solo las líneas visibles: costo constante sin importar el tamaño del mapa.
        cam, g = state.camera, config.GRID_SIZE
        w, h = screen.get_size()
        top = max(0, -cam.y)
        bottom = min(h, state.map_h - cam.y)
        left = max(0, -cam.x)
        right = min(w, state.map_w - cam.x)
        x = math.ceil(max(cam.x, 0) / g) * g
        while x - cam.x <= right and x <= state.map_w:
            sx = x - cam.x
            pygame.draw.line(screen, config.GRID_COLOR, (sx, top), (sx, bottom))
            x += g
        y = math.ceil(max(cam.y, 0) / g) * g
        while y - cam.y <= bottom and y <= state.map_h:
            sy = y - cam.y
            pygame.draw.line(screen, config.GRID_COLOR, (left, sy), (right, sy))
            y += g
