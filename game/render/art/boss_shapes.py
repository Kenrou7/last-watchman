"""Siluetas comunes de jefe, figuras humanoides (carta 38): espectro, momia, necrófago, vampiro.

Firma común: (r, color, traits) -> Body. Medidas en radios desde el centro; los
rasgos (cuernos, ojos, extremidades, marcas, proporciones) cambian por semilla.
"""

import math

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
    maw,
    mix,
    tattered,
    thick,
)
from game.render.art.common import circle, line, polygon, shade
from game.render.palette import Color


def wraith(r: float, color: Color, t: Traits) -> Body:
    """Espectro (banshee): manto rasgado que flota, cara de vacío que grita, brazos de garra."""
    pen = Pen.new(r, t.build)
    dark = shade(color, 0.5)
    aura(pen, 1.3)
    _wraith_arms(pen, dark, t.limbs)
    robe = pen.layer()
    shape = [(-0.32, -0.7), (0.32, -0.7), (0.62, -0.3), (0.9, 0.55)]
    shape += tattered(-0.9, 0.9, 0.62, 6, 0.42) + [(-0.62, -0.3)]
    polygon(robe.surf, color, robe.ps(shape))
    for dx in (-0.45, 0.0, 0.45):  # jirones
        line(robe.surf, dark, robe.p(dx * 0.5, -0.1), robe.p(dx, 0.85), 3)
    pen.blit(robe, 225)
    marks(pen, 0.0, 0.05, 0.7, 0.55, t.marks)
    hood = [(0.0, -1.08), (0.42, -0.62), (0.4, -0.25), (-0.4, -0.25), (-0.42, -0.62)]
    polygon(pen.surf, dark, pen.ps(hood))
    horns(pen, 0.0, -0.66, 0.34, t.horns)
    void = [(0.0, -0.9), (0.27, -0.6), (0.2, -0.3), (-0.2, -0.3), (-0.27, -0.6)]
    polygon(pen.surf, pal.EYE_SOCKET, pen.ps(void), outline=False)
    eyes(pen, 0.0, -0.62, 0.11, 0.07, t.eyes)
    maw(pen, 0.0, -0.42, 0.2, 0.2)
    return pen.body(-0.95)


def _wraith_arms(pen: Pen, sleeve: Color, limbs: int) -> None:
    for side in (-1, 1):
        arm = [(side * 0.5, -0.3), (side * 0.98, 0.0), (side * 0.9, 0.42)]
        thick(pen, sleeve, arm, 0.13)
        claws(pen, side * 0.9, 0.45, side, 0.12)
        if limbs == 1:  # segundo par, en alto
            high = [(side * 0.45, -0.45), (side * 0.95, -0.6), (side * 1.12, -0.98)]
            thick(pen, sleeve, high, 0.1)
            claws(pen, side * 1.12, -1.0, side, 0.1, down=False)
        elif limbs == 2:  # grilletes con cadena
            for i in range(5):
                link = pen.p(side * (0.92 + i * 0.05), 0.55 + i * 0.12)
                circle(pen.surf, pal.STONE_LIGHT, link, pen.d(0.045))
            circle(pen.surf, pal.STONE_DARK, pen.p(side * 1.15, 1.18), pen.d(0.11))


def mummy(r: float, color: Color, t: Traits) -> Body:
    """Momia señor: vendas viejas, tocado de faraón muerto, jirones colgando."""
    pen = Pen.new(r, t.build)
    wrap = mix(pal.BANDAGE, color, 0.2)
    lines = shade(wrap, 0.7)
    nemes = [
        (-0.3, -1.0),
        (0.3, -1.0),
        (0.62, -0.25),
        (0.42, -0.15),
        (-0.42, -0.15),
        (-0.62, -0.25),
    ]
    polygon(pen.surf, color, pen.ps(nemes))
    for i in range(1, 4):  # franjas del tocado
        y = -1.0 + i * 0.2
        line(
            pen.surf,
            pal.LICH_CROWN,
            pen.p(-0.3 - i * 0.08, y),
            pen.p(-0.35 - i * 0.08, y + 0.15),
            3,
        )
        line(
            pen.surf, pal.LICH_CROWN, pen.p(0.3 + i * 0.08, y), pen.p(0.35 + i * 0.08, y + 0.15), 3
        )
    for side in (-1, 1):  # piernas
        polygon(
            pen.surf,
            wrap,
            pen.ps(
                [(side * 0.08, 0.45), (side * 0.4, 0.45), (side * 0.36, 1.0), (side * 0.1, 1.0)]
            ),
        )
    polygon(pen.surf, wrap, pen.ps([(-0.5, -0.4), (0.5, -0.4), (0.42, 0.55), (-0.42, 0.55)]))
    for i in range(7):  # vendas en diagonal
        y = -0.32 + i * 0.19
        line(pen.surf, lines, pen.p(-0.46, y), pen.p(0.46, y - 0.12), 2)
    collar = [(-0.5, -0.4), (0.5, -0.4), (0.32, -0.18), (0.0, -0.1), (-0.32, -0.18)]
    polygon(pen.surf, shade(color, 0.8), pen.ps(collar))
    marks(pen, 0.0, 0.12, 0.7, 0.55, t.marks)
    _mummy_arms(pen, wrap, lines, t.limbs)
    circle(pen.surf, wrap, pen.p(0.0, -0.66), pen.d(0.27))
    horns(pen, 0.0, -0.72, 0.28, t.horns)
    band = [(-0.26, -0.76), (0.26, -0.76), (0.26, -0.58), (-0.26, -0.58)]
    polygon(pen.surf, pal.EYE_SOCKET, pen.ps(band), outline=False)
    eyes(pen, 0.0, -0.67, 0.11, 0.06, t.eyes)
    line(pen.surf, lines, pen.p(-0.22, -0.5), pen.p(0.22, -0.46), 2)
    return pen.body(-0.98)


def _mummy_arms(pen: Pen, wrap: Color, lines: Color, limbs: int) -> None:
    for side in (-1, 1):
        if limbs == 1:  # brazos cruzados sobre el pecho
            thick(pen, wrap, [(side * 0.5, -0.32), (side * 0.6, 0.05), (-side * 0.2, -0.12)], 0.15)
            continue
        reach = -0.15 if limbs == 0 else 0.4  # 2: brazos colgando, encorvada
        arm = [(side * 0.5, -0.32), (side * 0.92, -0.2), (side * 1.12, reach)]
        thick(pen, wrap, arm, 0.15)
        claws(pen, side * 1.12, reach, side, 0.11, down=limbs == 0)
        strip = [(side * 0.9, -0.12), (side * 0.95, 0.12), (side * 0.88, 0.3)]
        thick(pen, lines, strip, 0.04)


def ghoul(r: float, color: Color, t: Traits) -> Body:
    """Necrófago gigante: jorobado y famélico, brazos hasta el piso, fauces enormes."""
    pen = Pen.new(r, t.build)
    skin = mix(pal.UNDEAD_SKIN, color, 0.3)
    dark = shade(skin, 0.6)
    for side in (-1, 1):  # piernas flexionadas
        thick(pen, dark, [(side * 0.3, 0.4), (side * 0.6, 0.7), (side * 0.45, 1.0)], 0.13)
    arc = _steps(-0.35, math.pi + 0.35, 13)
    hump = [(math.cos(a) * 0.78, 0.15 - math.sin(a) * 0.95) for a in arc]
    polygon(pen.surf, skin, pen.ps([*hump, (-0.45, 0.55), (0.45, 0.55)]))
    for i in range(5):  # vértebras de la joroba
        a = math.pi * (0.3 + i * 0.1)
        x, y = math.cos(a) * 0.6, 0.1 - math.sin(a) * 0.82
        polygon(pen.surf, pal.BONE_SHADE, pen.ps([(x - 0.05, y), (x, y - 0.13), (x + 0.05, y)]))
    marks(pen, 0.0, 0.2, 0.8, 0.45, t.marks)
    rag = [(-0.45, 0.35), (0.45, 0.35), *tattered(-0.45, 0.45, 0.6, 3, 0.22)]
    polygon(pen.surf, shade(color, 0.7), pen.ps(rag))
    _ghoul_arms(pen, skin, t.limbs)
    head = [(-0.24, -0.5), (0.24, -0.5), (0.3, -0.2), (0.2, 0.12), (-0.2, 0.12), (-0.3, -0.2)]
    polygon(pen.surf, dark, pen.ps(head))  # cabeza baja, metida entre los hombros
    horns(pen, 0.0, -0.36, 0.24, t.horns)
    eyes(pen, 0.0, -0.32, 0.12, 0.06, t.eyes)
    maw(pen, 0.0, -0.02, 0.36, 0.3)
    return pen.body(-1.02)


def _steps(start: float, end: float, n: int) -> list[float]:
    return [start + (end - start) * i / (n - 1) for i in range(n)]


def _ghoul_arms(pen: Pen, skin: Color, limbs: int) -> None:
    for side in (-1, 1):
        if limbs == 1 and side == 1:  # zarpazo en alto
            thick(pen, skin, [(0.6, -0.45), (1.0, -0.75), (0.9, -1.12)], 0.12)
            claws(pen, 0.9, -1.15, 1, 0.13, down=False)
            continue
        thick(pen, skin, [(side * 0.6, -0.45), (side * 1.02, 0.1), (side * 1.05, 0.85)], 0.12)
        claws(pen, side * 1.05, 0.88, side, 0.14)
        if limbs == 2:  # brazos de más, más chicos, desde las costillas
            thick(pen, skin, [(side * 0.45, 0.05), (side * 0.78, 0.3), (side * 0.7, 0.6)], 0.08)
            claws(pen, side * 0.7, 0.62, side, 0.08)


def vampire(r: float, color: Color, t: Traits) -> Body:
    """Vampiro: capa de cuello alto abierta como alas de murciélago, rostro pálido y colmillos."""
    pen = Pen.new(r, t.build)
    lining = shade(color, 0.45)
    spread = 0.75 if t.limbs == 1 else 1.12
    cape = [(-0.5, -1.0), (-0.3, -0.5), (0.3, -0.5), (0.5, -1.0), (spread, -0.35)]
    cape += tattered(-spread, spread, 0.85, 4, 0.22) + [(-spread, -0.35)]
    polygon(pen.surf, color, pen.ps(cape))
    polygon(pen.surf, lining, pen.ps([(-0.3, -0.5), (0.3, -0.5), (0.52, 0.85), (-0.52, 0.85)]))
    suit = [(-0.3, -0.45), (0.3, -0.45), (0.22, 0.95), (-0.22, 0.95)]
    polygon(pen.surf, pal.EYE_SOCKET, pen.ps(suit))
    marks(pen, 0.0, 0.05, 0.5, 0.6, t.marks)
    for side in (-1, 1):
        hand = (side * (spread - 0.05), -0.3) if t.limbs != 1 else (side * 0.55, -0.7)
        thick(pen, lining, [(side * 0.28, -0.4), hand], 0.08)
        claws(pen, hand[0], hand[1], side, 0.1, down=t.limbs != 1)
    face = [(-0.2, -0.85), (0.2, -0.85), (0.22, -0.62), (0.0, -0.4), (-0.22, -0.62)]
    for side in (-1, 1):  # orejas en punta
        polygon(
            pen.surf,
            pal.PALE_SKIN,
            pen.ps([(side * 0.18, -0.75), (side * 0.38, -0.88), (side * 0.2, -0.6)]),
        )
    polygon(pen.surf, pal.PALE_SKIN, pen.ps(face))
    hair = [(-0.22, -0.88), (0.22, -0.88), (0.2, -0.76), (0.0, -0.66), (-0.2, -0.76)]
    polygon(pen.surf, pal.EYE_SOCKET, pen.ps(hair), outline=False)
    horns(pen, 0.0, -0.78, 0.24, t.horns)
    eyes(pen, 0.0, -0.62, 0.09, 0.05, t.eyes)
    line(pen.surf, pal.GASH, pen.p(-0.09, -0.5), pen.p(0.09, -0.5), 3)
    for side in (-1, 1):  # colmillos
        polygon(
            pen.surf,
            pal.BONE,
            pen.ps([(side * 0.08, -0.5), (side * 0.03, -0.5), (side * 0.055, -0.4)]),
        )
    if t.limbs == 2:
        _bats(pen)
    return pen.body(-0.98)


def _bats(pen: Pen) -> None:
    """Murciélagos que rodean al vampiro."""
    for x, y in ((-0.95, -0.9), (0.9, -1.05), (1.1, 0.3), (-1.12, 0.15)):
        wing = [(x - 0.16, y - 0.05), (x - 0.06, y + 0.02), (x, y - 0.04), (x + 0.06, y + 0.02)]
        wing += [(x + 0.16, y - 0.05), (x + 0.04, y + 0.08), (x - 0.04, y + 0.08)]
        polygon(pen.surf, pal.BAT_WING, pen.ps(wing))
        circle(pen.surf, pal.SPECTRAL, pen.p(x, y), pen.d(0.015), outline=False)
