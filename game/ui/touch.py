"""Controles táctiles para jugar en el celular. Sin dibujado (ver game/render/touch.py).

El primer toque pasa al modo táctil; en la compu no cambia nada. El joystick es
flotante: donde se apoya el dedo queda la base y arrastrar marca la dirección.
"""

import math
import platform
import sys
import time
from dataclasses import dataclass

import pygame

from game.core import config
from game.i18n import t
from game.ui import ui_config

Point = tuple[float, float]


@dataclass
class Stick:
    finger: int
    base: Point
    knob: Point


class TouchControls:
    def __init__(self) -> None:
        self.active = False  # hubo al menos un toque: se muestran los controles táctiles
        self.portrait = False  # celular vertical: el juego pide girarlo
        self.stick: Stick | None = None
        self.last_touch = -math.inf  # time.monotonic() del último evento de dedo

    def touched(self, now: float | None = None) -> None:
        self.active = True
        self.last_touch = time.monotonic() if now is None else now

    def ignores_mouse(self, event: pygame.event.Event, now: float | None = None) -> bool:
        """Los clics que el navegador o SDL fabrican a partir de un toque: ya se usó el toque."""
        if getattr(event, "touch", False):
            return True
        now = time.monotonic() if now is None else now
        return self.active and now - self.last_touch < ui_config.TOUCH_MOUSE_GRACE

    def start_stick(self, finger: int, pos: Point) -> None:
        if self.stick is None:
            self.stick = Stick(finger, pos, pos)

    def move_stick(self, finger: int, pos: Point) -> None:
        """Mueve la perilla; si se aleja más que el radio, la base la sigue."""
        s = self.stick
        if s is None or s.finger != finger:
            return
        dx, dy = pos[0] - s.base[0], pos[1] - s.base[1]
        dist = math.hypot(dx, dy)
        r = ui_config.TOUCH_STICK_RADIUS
        if dist > r:
            s.base = (pos[0] - dx / dist * r, pos[1] - dy / dist * r)
        s.knob = pos

    def release(self, finger: int) -> None:
        if self.stick is not None and self.stick.finger == finger:
            self.stick = None

    def release_all(self) -> None:
        self.stick = None

    def direction(self) -> Point:
        """Dirección normalizada del joystick; (0, 0) suelto o dentro de la zona muerta."""
        s = self.stick
        if s is None:
            return (0.0, 0.0)
        dx, dy = s.knob[0] - s.base[0], s.knob[1] - s.base[1]
        dist = math.hypot(dx, dy)
        if dist < ui_config.TOUCH_STICK_DEADZONE:
            return (0.0, 0.0)
        return (dx / dist, dy / dist)


def finger_pos(event: pygame.event.Event) -> Point:
    """Los eventos de dedo vienen normalizados (0–1): a píxeles de la pantalla lógica."""
    return (event.x * config.SCREEN_WIDTH, event.y * config.SCREEN_HEIGHT)


def skill_button_centers(n: int, w: int, h: int) -> list[Point]:
    """El primero en la esquina de abajo a la derecha; los demás en arco a su alrededor."""
    m, spread = ui_config.TOUCH_SKILL_MARGIN, ui_config.TOUCH_SKILL_SPREAD
    anchor = (w - m, h - m)
    centers: list[Point] = [anchor]
    for i in range(1, n):
        angle = math.pi + (i - 1) * (math.pi / 2) / max(1, n - 2)  # izquierda → arriba
        centers.append((anchor[0] + spread * math.cos(angle), anchor[1] + spread * math.sin(angle)))
    return centers


def skill_button_at(pos: Point, n: int, w: int, h: int) -> int | None:
    r = ui_config.TOUCH_SKILL_RADIUS
    for i, (cx, cy) in enumerate(skill_button_centers(n, w, h)):
        if math.hypot(pos[0] - cx, pos[1] - cy) <= r:
            return i
    return None


def pause_button_rect(w: int) -> pygame.Rect:
    size = ui_config.TOUCH_PAUSE_SIZE
    return pygame.Rect(w - 12 - size, ui_config.TOUCH_PAUSE_TOP, size, size)


def tutorial_skip_rect(h: int) -> pygame.Rect:
    """Botón "Saltear tutorial": abajo a la izquierda, lejos de las habilidades y la pausa."""
    w, bh = ui_config.TOUCH_TUTORIAL_SKIP_SIZE
    m = ui_config.TOUCH_TUTORIAL_SKIP_MARGIN
    return pygame.Rect(m, h - m - bh, w, bh)


def hint(touch: TouchControls, key: str, **values: object) -> str:
    """Ayuda en pantalla: en modo táctil, la versión que habla de tocar y no de teclas."""
    return t(f"{key}.touch" if touch.active else key, **values)


def is_portrait() -> bool:
    """En el navegador, si la ventana es más alta que ancha. En la compu, nunca."""
    if sys.platform != "emscripten":
        return False
    window = platform.window  # pygbag le agrega al módulo el `window` del navegador
    return bool(window.innerHeight > window.innerWidth)
