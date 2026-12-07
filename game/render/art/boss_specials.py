"""Siluetas de jefes especiales (carta 38): dracolich, caballero de la muerte y archilich.

Solo las usan super jefes, mega jefes y divinidades (game/bosses/looks.py): ningún
jefe común se les parece. Misma firma que game/render/art/boss_shapes.py.
"""

from game.bosses.looks import Traits
from game.render import palette as pal
from game.render.art.boss_parts import (
    Body,
    Pen,
    aura,
    claws,
    eyes,
    horns,
    marks,
    mix,
    skull,
    tattered,
    thick,
)
from game.render.art.common import circle, line, polygon, shade
from game.render.palette import Color


def dracolich(r: float, color: Color, t: Traits) -> Body:
    """Dracolich: esqueleto de dragón con alas de membrana rota, cuello de vértebras y cola."""
    pen = Pen.new(r, t.build)
    rise = -0.25 if t.limbs == 1 else 0.0
    for side in (-1, 1):
        _bone_wing(pen, color, side, rise)
    tail = [(0.2, 0.6), (0.7, 0.85), (1.05, 0.7), (1.2, 0.95)]
    thick(pen, pal.BONE_SHADE, tail, 0.07)
    for side in (-1, 1):  # patas
        thick(
            pen,
            pal.BONE_SHADE,
            [(side * 0.3, 0.35), (side * 0.55, 0.65), (side * 0.48, 0.95)],
            0.09,
        )
        claws(pen, side * 0.48, 0.97, side, 0.1)
    polygon(
        pen.surf, shade(color, 0.4), pen.ps([(-0.4, -0.3), (0.4, -0.3), (0.3, 0.5), (-0.3, 0.5)])
    )
    marks(pen, 0.0, 0.1, 0.75, 0.75, 0)  # siempre a la vista las costillas
    if t.marks != 0:
        marks(pen, 0.0, 0.1, 0.5, 0.5, t.marks)
    heads = (-0.32, 0.32) if t.limbs == 2 else (0.0,)
    for hx in heads:
        neck = [(hx * 0.3, -0.25), (hx * 0.8, -0.5), (hx, -0.72)]
        thick(pen, pal.BONE_SHADE, neck, 0.07)
        _dragon_skull(pen, hx, -0.82, 0.26 if len(heads) == 2 else 0.32, t)
    return pen.body(-1.08)


def _bone_wing(pen: Pen, color: Color, side: int, rise: float) -> None:
    shoulder = (side * 0.35, -0.3)
    tips = [(side * 1.3, -1.0 + rise), (side * 1.38, -0.35 + rise), (side * 1.2, 0.35 + rise)]
    membrane = pen.layer()
    pts = [
        shoulder,
        tips[0],
        (side * 1.1, -0.55 + rise),
        tips[1],
        (side * 1.0, 0.05 + rise),
        tips[2],
    ]
    pts += [(side * 0.45, 0.25)]
    polygon(membrane.surf, shade(color, 0.8), membrane.ps(pts), outline=False)
    pen.blit(membrane, pal.MEMBRANE_ALPHA)
    for tip in tips:  # dedos del ala
        thick(pen, pal.BONE, [shoulder, (side * 0.85, -0.65 + rise), tip], 0.045)


def _dragon_skull(pen: Pen, x: float, y: float, size: float, t: Traits) -> None:
    horns(pen, x, y - size * 0.1, size * 0.9, t.horns)
    cranium = [(x - size * 0.75, y - size * 0.5), (x + size * 0.75, y - size * 0.5)]
    cranium += [(x + size * 0.45, y + size * 0.55), (x + size * 0.3, y + size * 1.3)]
    cranium += [(x - size * 0.3, y + size * 1.3), (x - size * 0.45, y + size * 0.55)]
    polygon(pen.surf, pal.BONE, pen.ps(cranium))
    for side in (-1, 1):  # colmillos a los costados del hocico
        for i in range(3):
            ty = y + size * (0.6 + i * 0.22)
            fang = [(x + side * size * 0.38, ty), (x + side * size * 0.38, ty + size * 0.14)]
            fang.append((x + side * size * 0.55, ty + size * 0.12))
            polygon(pen.surf, pal.BONE, pen.ps(fang), outline=False)
    line(pen.surf, pal.OUTLINE, pen.p(x, y + size * 0.6), pen.p(x, y + size * 1.25), 2)
    eyes(pen, x, y - size * 0.05, size * 0.38, size * 0.22, t.eyes)


def death_knight(r: float, color: Color, t: Traits) -> Body:
    """Caballero de la muerte: armadura negra con púas, yelmo cornudo, capa rota y mandoble."""
    pen = Pen.new(r, t.build)
    plate, edge = shade(color, 0.55), mix(color, pal.STONE_LIGHT, 0.4)
    cape = [(-0.55, -0.45), (0.55, -0.45), (0.95, 0.5), *tattered(-0.95, 0.95, 0.85, 5, 0.25)]
    polygon(pen.surf, shade(color, 0.35), pen.ps(cape))
    if t.limbs != 0:
        _greatsword(pen, 0.82, -1.2, 0.35)
    for side in (-1, 1):  # piernas con grebas
        polygon(
            pen.surf,
            plate,
            pen.ps(
                [(side * 0.08, 0.45), (side * 0.38, 0.45), (side * 0.34, 1.0), (side * 0.1, 1.0)]
            ),
        )
    torso = [(-0.55, -0.45), (0.55, -0.45), (0.42, 0.5), (0.0, 0.62), (-0.42, 0.5)]
    polygon(pen.surf, plate, pen.ps(torso))
    line(pen.surf, edge, pen.p(0.0, -0.4), pen.p(0.0, 0.55), 2)
    marks(pen, 0.0, 0.0, 0.7, 0.6, t.marks)
    for side in (-1, 1):  # hombreras con púas
        circle(pen.surf, edge, pen.p(side * 0.58, -0.42), pen.d(0.24))
        for k in range(3):
            base = (side * (0.5 + k * 0.1), -0.58 + k * 0.05)
            spike = [
                base,
                (side * (0.62 + k * 0.16), -0.9 + k * 0.12),
                (base[0] + side * 0.1, base[1] + 0.06),
            ]
            polygon(pen.surf, pal.BONE_SHADE, pen.ps(spike))
    if t.limbs == 0:  # mandoble con la punta al piso, las dos manos en la empuñadura
        _greatsword(pen, 0.0, -0.1, 1.0)
    else:
        thick(pen, plate, [(0.55, -0.3), (0.85, -0.05), (0.82, 0.3)], 0.1)
        if t.limbs == 2:  # segunda espada
            _greatsword(pen, -0.82, -1.2, 0.35)
    helm = [(-0.27, -1.0), (0.27, -1.0), (0.32, -0.5), (0.0, -0.38), (-0.32, -0.5)]
    polygon(pen.surf, plate, pen.ps(helm))
    horns(pen, 0.0, -0.78, 0.3, t.horns)
    polygon(
        pen.surf,
        pal.EYE_SOCKET,
        pen.ps([(-0.22, -0.8), (0.22, -0.8), (0.22, -0.68), (-0.22, -0.68)]),
    )
    polygon(
        pen.surf,
        pal.EYE_SOCKET,
        pen.ps([(-0.05, -0.7), (0.05, -0.7), (0.05, -0.45), (-0.05, -0.45)]),
    )
    eyes(pen, 0.0, -0.74, 0.12, 0.05, t.eyes)
    return pen.body(-1.02)


def _greatsword(pen: Pen, x: float, top: float, hilt: float) -> None:
    """Hoja espectral de `top` (punta) a `hilt` (guarda), en la columna x."""
    tip_up = top < hilt
    blade = [
        (x - 0.07, hilt),
        (x + 0.07, hilt),
        (x + 0.07, top + 0.12),
        (x, top),
        (x - 0.07, top + 0.12),
    ]
    if not tip_up:
        blade = [
            (x - 0.07, top),
            (x + 0.07, top),
            (x + 0.07, hilt - 0.12),
            (x, hilt),
            (x - 0.07, hilt - 0.12),
        ]
    polygon(pen.surf, mix(pal.STONE_LIGHT, pal.SPECTRAL, 0.3), pen.ps(blade))
    line(pen.surf, pal.SPECTRAL, pen.p(x, top + 0.1), pen.p(x, hilt - 0.05), 2)
    guard_y = hilt if tip_up else top
    polygon(
        pen.surf,
        pal.LICH_CROWN,
        pen.ps(
            [
                (x - 0.22, guard_y - 0.04),
                (x + 0.22, guard_y - 0.04),
                (x + 0.22, guard_y + 0.04),
                (x - 0.22, guard_y + 0.04),
            ]
        ),
    )


def archlich(r: float, color: Color, t: Traits) -> Body:
    """Archilich: hechicero esquelético que flota, túnica con ribetes de oro, llamas espectrales."""
    pen = Pen.new(r, t.build)
    dark = shade(color, 0.6)
    aura(pen, 1.38)
    if t.limbs != 1:  # báculo con cráneo
        line(pen.surf, pal.OUTLINE, pen.p(-0.85, -0.9), pen.p(-0.85, 1.05), 7)
        line(pen.surf, pal.BONE_SHADE, pen.p(-0.85, -0.9), pen.p(-0.85, 1.05), 3)
        skull(pen, -0.85, -1.02, 0.15, 1)
    robe = [(-0.36, -0.4), (0.36, -0.4), (0.82, 0.7), *tattered(-0.82, 0.82, 0.78, 6, 0.3)]
    polygon(pen.surf, color, pen.ps(robe))
    trim = [(-0.08, -0.35), (0.08, -0.35), (0.14, 0.95), (-0.14, 0.95)]
    polygon(pen.surf, pal.LICH_CROWN, pen.ps(trim))
    marks(pen, 0.0, 0.15, 0.7, 0.55, t.marks)
    for side in (-1, 1):
        hands = [(-0.05, -0.85)] if t.limbs == 1 else [(0.15, -0.95)] if side == 1 else []
        if t.limbs == 2:
            hands = [(0.05, -0.95), (0.25, -0.2)]
        for hx, hy in hands:
            hand = (side * (0.8 + hx), hy)
            thick(pen, dark, [(side * 0.32, -0.3), (side * 0.65, hy * 0.5), hand], 0.09)
            _flame(pen, hand[0], hand[1] - 0.12)
    hood = [(0.0, -1.12), (0.4, -0.7), (0.38, -0.3), (-0.38, -0.3), (-0.4, -0.7)]
    polygon(pen.surf, dark, pen.ps(hood))
    skull(pen, 0.0, -0.66, 0.24, t.eyes)
    horns(pen, 0.0, -0.72, 0.26, t.horns)
    for x, y in ((0.95, 0.45), (-0.6, 0.55)):  # filacterias que flotan
        polygon(
            pen.surf,
            pal.SPECTRAL,
            pen.ps([(x, y - 0.12), (x + 0.07, y), (x, y + 0.12), (x - 0.07, y)]),
        )
    return pen.body(-1.02)


def _flame(pen: Pen, x: float, y: float) -> None:
    """Llama espectral en la mano del archilich."""
    glow = pen.layer()
    circle(glow.surf, pal.EYE_GLOW, glow.p(x, y), pen.d(0.2), outline=False)
    pen.blit(glow, 255)
    flame = [
        (x, y - 0.25),
        (x + 0.1, y - 0.02),
        (x + 0.05, y + 0.1),
        (x - 0.05, y + 0.1),
        (x - 0.1, y - 0.02),
    ]
    polygon(pen.surf, pal.SPECTRAL, pen.ps(flame))
    circle(pen.surf, pal.SPECTRAL_CORE, pen.p(x, y + 0.02), pen.d(0.04), outline=False)
