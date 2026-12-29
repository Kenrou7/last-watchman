"""Ventana del modo visual del bot (`scripts/simulate.py --watch`). Solo escritorio.

Abre la ventana, dibuja la partida con el `Renderer` del juego y encima el panel del
bot, el resumen final y la mejora elegida. La lógica (velocidad, pausa, reinicio) está
en game/sim/watch.py; acá solo se traducen teclas de pygame y se dibuja. No se usa en
la versión web: main.py no lo importa.
"""

import pygame

from game import i18n
from game.core import config
from game.render import palette as pal
from game.render.frame import Renderer
from game.sim.sim_defs import SIM_DT
from game.sim.watch import WatchSession

MARGIN = 12
LINE = 22
PANEL_BG: pal.ColorA = (0, 0, 0, 150)
HELP = "1/2/4/8 velocidad · espacio pausa · N un paso · H panel · R reiniciar · Esc salir"
THREAT_COLOR = (230, 70, 70)
TARGET_COLOR = (90, 220, 120)
MARKER_RADIUS = 14


def upgrade_label(uid: str) -> str:
    """Nombre de la mejora si tiene texto en i18n; si no (rellenos, recompensas), el id."""
    key = f"upgrade.{uid}.name"
    return i18n.t(key) if i18n.has_key(key) else uid


def fmt_clock(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def draw_lines(
    screen: pygame.Surface, font: pygame.font.Font, lines: list[str], topleft: tuple[int, int]
) -> None:
    """Un bloque de texto sobre un fondo translúcido."""
    surfs = [font.render(line, True, pal.TEXT) for line in lines]
    width = max(s.get_width() for s in surfs) + 2 * MARGIN
    height = LINE * len(surfs) + MARGIN
    bg = pygame.Surface((width, height), pygame.SRCALPHA)
    bg.fill(PANEL_BG)
    screen.blit(bg, topleft)
    for i, surf in enumerate(surfs):
        screen.blit(surf, (topleft[0] + MARGIN, topleft[1] + MARGIN // 2 + i * LINE))


def draw_world_markers(screen: pygame.Surface, session: WatchSession) -> None:
    """Líneas del jugador al objetivo y a la amenaza más cercana (con la cámara del estado)."""
    d = session.decision
    if d is None:
        return
    cam, p = session.state.camera, session.state.player
    origin = cam.world_to_screen(p.x, p.y)
    for point, color in ((d.target, TARGET_COLOR), (d.threat, THREAT_COLOR)):
        if point is None:
            continue
        end = cam.world_to_screen(*point)
        pygame.draw.line(screen, color, origin, end, 2)
        pygame.draw.circle(screen, color, end, MARKER_RADIUS, 2)


def panel_lines(session: WatchSession) -> list[str]:
    d = session.decision
    lines = [f"modo: {d.mode if d else '-'}"]
    lines.append(f"objetivo: {_fmt_point(d.target) if d else '-'}")
    lines.append(f"amenaza: {_fmt_point(d.threat) if d else '-'}")
    if session.last_pick:
        lines.append(f"última mejora: {upgrade_label(session.last_pick)}")
    return lines


def _fmt_point(point: tuple[float, float] | None) -> str:
    return "-" if point is None else f"({point[0]:.0f}, {point[1]:.0f})"


def summary_lines(session: WatchSession) -> list[str]:
    r = session.result()
    cause = session.state.player.last_hit or "-"
    ending = f"murió ({cause})" if r.died else "llegó al tope"
    return [
        f"Fin de la partida: {ending}",
        f"nivel de juego {r.game_level} · nivel del jugador {r.level}",
        f"tiempo {fmt_clock(r.time)} · kills {r.kills}",
        "R para volver a empezar con la misma semilla",
    ]


def draw_watch(screen: pygame.Surface, renderer: Renderer, session: WatchSession) -> None:
    """Un frame: la partida, los marcadores y los carteles del modo visual."""
    renderer.draw(screen, session.state)
    font = renderer.font
    if session.show_panel:
        draw_world_markers(screen, session)
        draw_lines(screen, font, panel_lines(session), (MARGIN, 60))
    status = f"{session.profile} · semilla {session.seed} · x{session.speed}"
    if session.paused:
        status += " · PAUSA"
    draw_lines(screen, font, [status, HELP], (MARGIN, config.SCREEN_HEIGHT - 2 * LINE - 2 * MARGIN))
    if session.last_pick and session.pick_timer > 0:
        pick = f"Mejora: {upgrade_label(session.last_pick)}"
        draw_lines(screen, font, [pick], (config.SCREEN_WIDTH // 2 - 100, MARGIN))
    if session.finished:
        lines = summary_lines(session)
        draw_lines(screen, renderer.mid_font, lines, (config.SCREEN_WIDTH // 4, 200))


def handle_events(session: WatchSession) -> bool:
    """Procesa los eventos; False si hay que cerrar la ventana."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            name = pygame.key.name(event.key)
            if name == "escape":
                return False
            session.press(name)
    return True


def run_watch(profile: str, seed: int, max_level: int, max_time: float) -> None:
    """Abre la ventana y juega al bot hasta que se cierre (Esc o la X)."""
    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        pygame.display.set_caption(f"The Last Watchman · bot {profile}")
        renderer = Renderer()
        session = WatchSession(profile, seed, max_level, max_time)
        clock = pygame.time.Clock()
        while handle_events(session):
            session.frame()
            draw_watch(screen, renderer, session)
            pygame.display.flip()
            clock.tick(round(1 / SIM_DT))  # un frame dibujado = un paso a 1x
    finally:
        pygame.quit()
