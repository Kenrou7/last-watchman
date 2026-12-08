"""Piezas de los jefes (carta 38): lápiz con proporciones, ojos, cuernos, marcas y fauces.

Las siluetas (game/render/art/boss_shapes.py y vecinos) arman el cuerpo con estas
piezas y los rasgos de su `Traits`. Todo se dibuja una vez por jefe.
Estilo: no-muertos de cripta. Ojos sin pupila que brillan, fauces con dientes
en punta; nada de ojos saltones ni bocas que sonrían.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import pygame

from game.render import palette as pal
from game.render.art.common import Point, canvas, circle, line, polygon
from game.render.palette import Color

HALF = 1.4  # medio lado del lienzo del cuerpo, en radios
BUILDS = ((1.0, 1.0), (1.12, 0.92), (0.9, 1.08))  # (ancho, alto) por variante de `build`


@dataclass(frozen=True)
class Body:
    surface: pygame.Surface
    crown_y: float  # base de la corona, en radios desde el centro (< 0 = arriba)


@dataclass(frozen=True)
class Pen:
    """Coordenadas en radios desde el centro del lienzo, con las proporciones del jefe."""

    surf: pygame.Surface
    c: float
    r: float
    sx: float = 1.0
    sy: float = 1.0

    @classmethod
    def new(cls, r: float, build: int) -> "Pen":
        surf, c = canvas(r * HALF)
        sx, sy = BUILDS[build]
        return cls(surf, c, r, sx, sy)

    def p(self, x: float, y: float) -> Point:
        return (self.c + x * self.sx * self.r, self.c + y * self.sy * self.r)

    def ps(self, points: Sequence[tuple[float, float]]) -> list[Point]:
        return [self.p(x, y) for x, y in points]

    def d(self, v: float) -> float:
        """Largo en radios -> píxeles (para tamaños, sin proporciones)."""
        return v * self.r

    def body(self, crown_y: float) -> Body:
        return Body(self.surf, crown_y * self.sy)

    def layer(self) -> "Pen":
        """Lienzo vacío del mismo tamaño, para partes translúcidas."""
        return Pen(
            pygame.Surface(self.surf.get_size(), pygame.SRCALPHA), self.c, self.r, self.sx, self.sy
        )

    def blit(self, layer: "Pen", alpha: int) -> None:
        layer.surf.set_alpha(alpha)
        self.surf.blit(layer.surf, (0, 0))


def mix(a: Color, b: Color, t: float) -> Color:
    """Mezcla de dos colores: t = 0 es `a`, t = 1 es `b`."""
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


def thick(pen: Pen, color: Color, points: Sequence[tuple[float, float]], width: float) -> None:
    """Trazo grueso con contorno (huesos, brazos, cadenas)."""
    pts = pen.ps(points)
    w = max(2, round(pen.d(width)))
    for col, wid in ((pal.OUTLINE, w + 4), (color, w)):
        for a, b in zip(pts, pts[1:], strict=False):
            line(pen.surf, col, a, b, wid)
        for pt in pts:
            pygame.draw.circle(pen.surf, col, (round(pt[0]), round(pt[1])), wid // 2)


def claws(pen: Pen, x: float, y: float, side: int, size: float, down: bool = True) -> None:
    """Tres garras de hueso que salen de una mano en (x, y)."""
    for i in (-1, 0, 1):
        tip = (x + side * (0.06 + i * 0.07) * size * 5, y + (0.18 if down else -0.18) * size * 5)
        base = [(x + (i * 0.05 - 0.025) * size * 5, y), (x + (i * 0.05 + 0.025) * size * 5, y)]
        polygon(pen.surf, pal.BONE, pen.ps([base[0], base[1], tip]))


def eyes(pen: Pen, x: float, y: float, gap: float, size: float, variant: int) -> None:
    """Ojos: 0 = rendijas inclinadas, 1 = cuencas hondas con un punto, 2 = tres rendijas."""
    glow = pen.layer()
    for side in (-1, 1):
        circle(glow.surf, pal.EYE_GLOW, glow.p(x + side * gap, y), pen.d(size * 1.8), outline=False)
    pen.blit(glow, 255)
    if variant == 1:  # cuencas hondas y oscuras, con un punto de luz al fondo
        for side in (-1, 1):
            _slit(pen, x + side * gap, y, size * 1.35, side, pal.EYE_SOCKET)
            dot = pen.p(x + side * gap * 0.9, y + size * 0.15)
            circle(pen.surf, pal.SPECTRAL, dot, max(1.5, pen.d(size * 0.32)), outline=False)
        return
    for side in (-1, 1):
        _slit(pen, x + side * gap, y, size, side)
    if variant == 2:
        third = [(x, y - size * 2.6), (x + size * 0.35, y - size * 1.7), (x, y - size * 1.0)]
        third.append((x - size * 0.35, y - size * 1.7))
        polygon(pen.surf, pal.SPECTRAL, pen.ps(third), outline=False)


def _slit(
    pen: Pen, x: float, y: float, size: float, side: int, color: Color = pal.SPECTRAL
) -> None:
    """Rendija con el lado de adentro más bajo: mirada torva."""
    inner, outer = x - side * size, x + side * size
    pts = [
        (inner, y + size * 0.15),
        (outer, y - size * 0.55),
        (outer, y - size * 0.05),
        (inner, y + size * 0.6),
    ]
    polygon(pen.surf, color, pen.ps(pts), outline=False)


def horns(pen: Pen, x: float, y: float, size: float, variant: int) -> None:
    """Sobre una cabeza en (x, y) de radio `size`: 0 = cuernos curvos hacia atrás,
    1 = astas rectas hacia arriba, 2 = corona de púas óseas."""
    if variant == 0:
        curl = ((0.55, -0.6), (0.95, -0.95), (1.35, -0.85), (1.5, -0.45), (1.3, -0.1), (1.05, -0.2))
        for side in (-1, 1):
            thick(
                pen,
                pal.BONE_SHADE,
                [(x + side * u * size, y + v * size) for u, v in curl],
                size * 0.2,
            )
    elif variant == 1:
        for side in (-1, 1):
            base = x + side * size * 0.55
            pts = [(base - size * 0.18, y - size * 0.6), (base + side * size * 0.5, y - size * 2.0)]
            pts.append((base + size * 0.18, y - size * 0.55))
            polygon(pen.surf, pal.BONE, pen.ps(pts))
    else:
        for i in range(-2, 3):
            a = math.radians(-90 + i * 28)
            bx, by = x + math.cos(a) * size * 0.85, y + math.sin(a) * size * 0.85
            tip = (
                x + math.cos(a) * size * (1.55 - 0.12 * abs(i)),
                y + math.sin(a) * size * (1.55 - 0.12 * abs(i)),
            )
            nx, ny = -math.sin(a) * size * 0.14, math.cos(a) * size * 0.14
            polygon(pen.surf, pal.BONE, pen.ps([(bx - nx, by - ny), tip, (bx + nx, by + ny)]))


def marks(pen: Pen, x: float, y: float, w: float, h: float, variant: int) -> None:
    """Marcas del torso: 0 = costillas a la vista, 1 = runa espectral, 2 = tajos cosidos."""
    if variant == 0:
        line(
            pen.surf,
            pal.BONE_SHADE,
            pen.p(x, y - h * 0.45),
            pen.p(x, y + h * 0.4),
            max(2, round(pen.d(w * 0.08))),
        )
        for i in range(4):
            yy = y - h * 0.35 + i * h * 0.22
            for side in (-1, 1):
                rib = [
                    (x, yy),
                    (x + side * w * 0.3, yy - h * 0.05),
                    (x + side * w * (0.45 - i * 0.04), yy + h * 0.12),
                ]
                thick(pen, pal.BONE, rib, w * 0.05)
    elif variant == 1:
        center, rad = pen.p(x, y), pen.d(min(w, h) * 0.3)
        pygame.draw.circle(
            pen.surf, pal.SPECTRAL, (round(center[0]), round(center[1])), round(rad), 2
        )
        tri = [
            (x + math.cos(a) * min(w, h) * 0.3, y + math.sin(a) * min(w, h) * 0.3)
            for a in (-1.57, 0.52, 2.62)
        ]
        pygame.draw.polygon(
            pen.surf, pal.SPECTRAL, [(round(px), round(py)) for px, py in pen.ps(tri)], 2
        )
        circle(pen.surf, pal.SPECTRAL, center, rad * 0.2, outline=False)
    else:
        for i, (dx, dy) in enumerate(((-0.25, -0.2), (0.15, 0.1))):
            a, b = (
                (x + dx * w - w * 0.2, y + dy * h - h * 0.18),
                (x + dx * w + w * 0.2, y + dy * h + h * 0.18),
            )
            line(pen.surf, pal.OUTLINE, pen.p(*a), pen.p(*b), max(3, round(pen.d(w * 0.09))))
            line(pen.surf, pal.GASH, pen.p(*a), pen.p(*b), max(2, round(pen.d(w * 0.05))))
            for t in (0.25, 0.5, 0.75):  # puntadas
                mx, my = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                line(
                    pen.surf,
                    pal.BONE_SHADE,
                    pen.p(mx - w * 0.05, my + h * 0.05),
                    pen.p(mx + w * 0.05, my - h * 0.05),
                    2,
                )
            del i


def maw(pen: Pen, x: float, y: float, w: float, h: float) -> None:
    """Fauces abiertas hacia abajo (como un grito), con colmillos arriba y abajo."""
    pts = [
        (x - w / 2, y - h * 0.3),
        (x, y - h * 0.5),
        (x + w / 2, y - h * 0.3),
        (x + w * 0.3, y + h * 0.5),
    ]
    pts += [(x - w * 0.3, y + h * 0.5)]
    polygon(pen.surf, pal.EYE_SOCKET, pen.ps(pts))
    n = 4
    for i in range(n):
        tx = x - w * 0.38 + (i + 0.5) * w * 0.76 / n
        top = [(tx - w * 0.08, y - h * 0.38), (tx + w * 0.08, y - h * 0.38), (tx, y + h * 0.05)]
        polygon(pen.surf, pal.BONE, pen.ps(top), outline=False)
    for i in range(n - 1):
        tx = x - w * 0.25 + (i + 0.5) * w * 0.5 / (n - 1)
        low = [(tx - w * 0.07, y + h * 0.45), (tx + w * 0.07, y + h * 0.45), (tx, y + h * 0.05)]
        polygon(pen.surf, pal.BONE, pen.ps(low), outline=False)


def skull(
    pen: Pen, x: float, y: float, size: float, eye_variant: int, color: Color = pal.BONE
) -> None:
    """Cráneo de frente: bóveda, pómulos, cuencas y mandíbula con dientes."""
    jaw = [
        (x - size * 0.55, y + size * 0.3),
        (x + size * 0.55, y + size * 0.3),
        (x + size * 0.35, y + size * 0.95),
    ]
    jaw.append((x - size * 0.35, y + size * 0.95))
    polygon(pen.surf, color, pen.ps(jaw))
    circle(pen.surf, color, pen.p(x, y), pen.d(size * 0.8))
    eyes(pen, x, y + size * 0.05, size * 0.36, size * 0.24, eye_variant)
    nose = [
        (x, y + size * 0.3),
        (x - size * 0.1, y + size * 0.48),
        (x + size * 0.1, y + size * 0.48),
    ]
    polygon(pen.surf, pal.EYE_SOCKET, pen.ps(nose), outline=False)
    for i in range(5):
        tx = x - size * 0.32 + i * size * 0.16
        line(pen.surf, pal.OUTLINE, pen.p(tx, y + size * 0.62), pen.p(tx, y + size * 0.88), 2)
    line(
        pen.surf,
        pal.OUTLINE,
        pen.p(x - size * 0.4, y + size * 0.62),
        pen.p(x + size * 0.4, y + size * 0.62),
        2,
    )


def aura(pen: Pen, radius: float, y: float = 0.0) -> None:
    circle(pen.surf, pal.SPECTRAL_AURA, pen.p(0, y), pen.d(radius), outline=False)


def tattered(x0: float, x1: float, y: float, teeth: int, depth: float) -> list[tuple[float, float]]:
    """Borde rasgado de una túnica o capa, de derecha a izquierda (para cerrar polígonos)."""
    pts = []
    for i in range(teeth * 2 + 1):
        t = i / (teeth * 2)
        jag = depth * (1.0 if i % 2 == 0 else 0.0) * (0.6 + 0.4 * math.sin(i * 2.3) ** 2)
        pts.append((x1 + (x0 - x1) * t, y + jag))
    return pts
