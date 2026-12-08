"""Siluetas comunes de jefe, criaturas (carta 38): gólem de huesos, naga de huesos, cieno negro.

Misma firma que game/render/art/boss_shapes.py: (r, color, traits) -> Body.
"""

import math

import pygame

from game.bosses.looks import Traits
from game.render import palette as pal
from game.render.art.boss_parts import Body, Pen, claws, eyes, horns, marks, maw, mix, skull, thick
from game.render.art.common import circle, ellipse, line, polygon, shade
from game.render.palette import Color


def bone_golem(r: float, color: Color, t: Traits) -> Body:
    """Gólem de huesos: mole encorvada de huesos atados con carne oscura, cráneos incrustados."""
    pen = Pen.new(r, t.build)
    flesh = shade(color, 0.5)
    for side in (-1, 1):  # piernas
        thick(
            pen, pal.BONE_SHADE, [(side * 0.32, 0.4), (side * 0.42, 0.72), (side * 0.36, 1.0)], 0.16
        )
    mass = [(-0.85, -0.55), (-0.35, -0.85), (0.35, -0.85), (0.85, -0.55), (0.6, 0.55), (-0.6, 0.55)]
    polygon(pen.surf, flesh, pen.ps(mass))
    for i, (x0, y0, x1, y1) in enumerate(_BONE_PILE):  # huesos atados
        thick(pen, pal.BONE if i % 2 else pal.BONE_SHADE, [(x0, y0), (x1, y1)], 0.06)
    marks(pen, 0.0, 0.0, 0.9, 0.7, t.marks)
    _golem_arms(pen, t.limbs)
    skull(pen, 0.0, -0.62, 0.26, t.eyes)
    horns(pen, 0.0, -0.66, 0.26, t.horns)
    return pen.body(-0.95)


# Huesos sueltos de la mole del gólem: (x0, y0, x1, y1) en radios.
_BONE_PILE = (
    (-0.7, -0.5, -0.2, -0.7),
    (0.2, -0.72, 0.7, -0.45),
    (-0.55, 0.42, -0.15, 0.2),
    (0.5, 0.42, 0.1, 0.25),
    (-0.75, -0.1, -0.5, 0.3),
    (0.72, -0.15, 0.5, 0.3),
)


def _golem_arms(pen: Pen, limbs: int) -> None:
    for side in (-1, 1):
        if limbs == 2 and side == 1:  # garrote: un fémur gigante
            thick(pen, pal.BONE_SHADE, [(0.75, -0.5), (1.0, -0.1), (0.95, 0.2)], 0.16)
            thick(pen, pal.BONE, [(0.95, 0.25), (1.2, -1.05)], 0.12)
            circle(pen.surf, pal.BONE, pen.p(1.2, -1.1), pen.d(0.13))
            continue
        thick(
            pen,
            pal.BONE_SHADE,
            [(side * 0.75, -0.5), (side * 1.08, -0.05), (side * 0.98, 0.45)],
            0.17,
        )
        skull(pen, side * 0.98, 0.5, 0.17, 1)  # puño: un cráneo
        if limbs == 1:
            thick(
                pen,
                pal.BONE_SHADE,
                [(side * 0.55, 0.0), (side * 0.85, 0.35), (side * 0.72, 0.7)],
                0.1,
            )
            claws(pen, side * 0.72, 0.72, side, 0.1)


def naga(r: float, color: Color, t: Traits) -> Body:
    """Naga de huesos: espinazo de serpiente enroscado, torso de costillas, cráneo de víbora."""
    pen = Pen.new(r, t.build)
    rot = shade(color, 0.7)
    for y, w, h in ((0.78, 2.05, 0.5), (0.5, 1.6, 0.44), (0.24, 1.1, 0.38)):  # anillos, de atrás
        ellipse(pen.surf, rot, pen.p(0.0, y), (pen.d(w * pen.sx), pen.d(h * pen.sy)))
        for i in range(-3, 4):  # vértebras con púas por el frente del anillo
            vx = i * w * 0.12
            vy = y + h * 0.42 * (1 - (i / 4.2) ** 2) ** 0.5
            spine = [(vx - 0.05, vy - 0.02), (vx, vy - 0.14), (vx + 0.05, vy - 0.02)]
            polygon(pen.surf, pal.BONE_SHADE, pen.ps(spine))
            circle(pen.surf, pal.BONE, pen.p(vx, vy), pen.d(0.05))
    thick(pen, pal.BONE_SHADE, [(0.95, 0.7), (1.18, 0.5), (1.25, 0.2)], 0.04)  # punta de la cola
    hood = [(0.0, -1.1), (0.5, -0.8), (0.55, -0.35), (0.2, -0.3), (-0.2, -0.3), (-0.55, -0.35)]
    hood += [(-0.5, -0.8)]
    polygon(pen.surf, color, pen.ps(hood))
    line(pen.surf, pal.BONE_SHADE, pen.p(0.0, 0.2), pen.p(0.0, -0.45), max(3, round(pen.d(0.08))))
    marks(pen, 0.0, -0.05, 0.75, 0.5, t.marks if t.marks != 1 else 0)
    if t.marks == 1:
        marks(pen, 0.0, -0.7, 0.6, 0.45, 1)  # runa en la capucha
    _naga_arms(pen, t.limbs)
    head = [(-0.22, -0.65), (0.22, -0.65), (0.16, -0.25), (0.0, -0.12), (-0.16, -0.25)]
    polygon(pen.surf, pal.BONE, pen.ps(head))
    for side in (-1, 1):  # colmillos
        polygon(
            pen.surf,
            pal.BONE,
            pen.ps([(side * 0.12, -0.25), (side * 0.06, -0.25), (side * 0.1, -0.05)]),
        )
    horns(pen, 0.0, -0.55, 0.22, t.horns)
    eyes(pen, 0.0, -0.48, 0.1, 0.055, t.eyes)
    return pen.body(-1.02)


def _naga_arms(pen: Pen, limbs: int) -> None:
    pairs = (0, 1) if limbs == 2 else (0,) if limbs == 1 else ()
    for pair in pairs:
        for side in (-1, 1):
            y = -0.25 + pair * 0.3
            arm = [
                (side * 0.3, y),
                (side * 0.75, y - 0.2 + pair * 0.3),
                (side * 0.95, y - 0.55 + pair * 0.5),
            ]
            thick(pen, pal.BONE_SHADE, arm, 0.06)
            claws(pen, arm[-1][0], arm[-1][1], side, 0.08, down=pair == 1)


def ooze(r: float, color: Color, t: Traits) -> Body:
    """Cieno negro translúcido: una masa que avanza con cráneos y huesos a la vista adentro."""
    pen = Pen.new(r, t.build)
    goo = shade(color, 0.42)
    outline = _ooze_outline(t.limbs)
    for x, y, size in ((-0.45, 0.45, 0.2), (0.4, 0.55, 0.17), (0.05, 0.1, 0.24)):  # tragados
        skull(pen, x, y, size, 1, pal.BONE_SHADE)
    thick(pen, pal.BONE_SHADE, [(-0.7, 0.7), (-0.1, 0.55)], 0.05)
    thick(pen, pal.BONE_SHADE, [(0.15, 0.8), (0.75, 0.6)], 0.05)
    marks(pen, 0.0, -0.3, 0.7, 0.45, t.marks)
    body = pen.layer()
    polygon(body.surf, goo, body.ps(outline), outline=False)
    pen.blit(body, pal.GOO_ALPHA)
    shine = mix(color, pal.BONE, 0.35)
    for x, y, size in ((-0.6, 0.05, 0.05), (0.55, -0.1, 0.04), (0.25, 0.75, 0.035)):  # burbujas
        center = pen.p(x, y)
        circle(pen.surf, shine, center, pen.d(size), outline=False)
        circle(pen.surf, goo, (center[0] + 1, center[1] + 1), pen.d(size * 0.6), outline=False)
    pts = [(round(x), round(y)) for x, y in pen.ps(outline)]
    pygame.draw.polygon(pen.surf, pal.OUTLINE, pts, 2)
    horns(pen, 0.0, -0.62, 0.3, t.horns)
    eyes(pen, 0.0, -0.55, 0.16, 0.07, t.eyes)
    maw(pen, 0.0, -0.3, 0.42, 0.24)
    if t.limbs == 2:  # manos de esqueleto que salen de la masa
        for side in (-1, 1):
            thick(
                pen, pal.BONE, [(side * 0.62, -0.2), (side * 0.95, -0.6), (side * 1.0, -0.95)], 0.05
            )
            claws(pen, side * 1.0, -0.98, side, 0.09, down=False)
    return pen.body(-0.92)


def _ooze_outline(limbs: int) -> list[tuple[float, float]]:
    """Contorno de la masa: base ancha y ondulada, cima irregular y seudópodos."""
    pts = []
    for i in range(25):
        a = math.pi * i / 24  # de derecha (0) a izquierda (pi), por arriba
        wobble = 0.08 * math.sin(i * 1.9) + 0.05 * math.sin(i * 3.7)
        pts.append((1.02 * math.cos(a), 0.6 - (1.25 + wobble) * math.sin(a)))
    reach = (
        [(0.85, 0.2), (-0.85, 0.2)]
        if limbs == 0
        else [(0.9, 0.0), (0.6, -0.5), (-0.6, -0.5), (-0.9, 0.0)]
    )
    for x, y in reach:  # seudópodos que se estiran hacia afuera
        k = min(range(len(pts)), key=lambda j: (pts[j][0] - x * 0.9) ** 2 + (pts[j][1] - y) ** 2)
        pts[k] = (x * 1.3, y - 0.2)
    pts += [(-1.1, 0.75), (-0.8, 0.95), (-0.3, 0.88), (0.2, 1.0), (0.7, 0.9), (1.12, 0.72)]
    return pts


def _arc(start: float, end: float, steps: int) -> list[float]:
    return [start + (end - start) * i / (steps - 1) for i in range(steps)]
