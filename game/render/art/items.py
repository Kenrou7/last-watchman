"""Sprites del jugador (el sereno), sus chispas y el botín: almas y oro viejo.

Igual que art_enemies.py: cada función crea una superficie nueva, una sola vez.
"""

import pygame

from game.render import palette as pal
from game.render.art.common import canvas, circle, ellipse, line, polygon


def sereno(r: float) -> pygame.Surface:
    """El jugador: capa, abrigo, gorra con chapa y el farol encendido a un costado."""
    surf, c = canvas(r * 1.65)
    lamp = (c + 0.85 * r, c + 0.2 * r)
    for i in range(6):  # halo cálido detrás: el jugador se distingue entre 300 enemigos
        alpha, radius = 14 + 10 * i, round(r * (1.45 - 0.12 * i))
        pygame.draw.circle(surf, (*pal.LAMP_GLOW, alpha), (round(c), round(c + 0.1 * r)), radius)
    pygame.draw.circle(
        surf, (*pal.LAMP_GLOW, 110), (round(lamp[0]), round(lamp[1])), round(0.6 * r)
    )
    cape = [
        (c - 0.55 * r, c - 0.3 * r),
        (c + 0.55 * r, c - 0.3 * r),
        (c + 0.8 * r, c + 0.95 * r),
        (c - 0.8 * r, c + 0.95 * r),
    ]
    polygon(surf, pal.COAT_DARK, cape)
    ellipse(surf, pal.COAT, (c, c + 0.3 * r), (0.95 * r, 1.25 * r))
    for dy in (0.05, 0.45):  # botones
        circle(surf, pal.GOLD, (c, c + dy * r), 1, outline=False)
    circle(surf, pal.SKIN, (c, c - 0.45 * r), 0.38 * r)
    for side in (-1, 1):  # ojos
        circle(surf, pal.OUTLINE, (c + side * 0.14 * r, c - 0.42 * r), 1, outline=False)
    cap = pygame.Rect(0, 0, round(0.84 * r), round(0.36 * r))
    cap.midbottom = (round(c), round(c - 0.6 * r))
    pygame.draw.rect(surf, pal.OUTLINE, cap.inflate(4, 4))
    pygame.draw.rect(surf, pal.CAP, cap)
    line(surf, pal.CAP, (c - 0.6 * r, c - 0.6 * r), (c + 0.6 * r, c - 0.6 * r), 3)  # visera
    circle(surf, pal.GOLD, (c, c - 0.78 * r), 1, outline=False)  # chapa
    line(surf, pal.LAMP_FRAME, (c + 0.35 * r, c + 0.05 * r), (lamp[0], lamp[1] - 0.35 * r), 2)
    body = pygame.Rect(0, 0, round(0.42 * r), round(0.55 * r))
    body.center = (round(lamp[0]), round(lamp[1]))
    pygame.draw.rect(surf, pal.OUTLINE, body.inflate(4, 4), border_radius=2)
    pygame.draw.rect(surf, pal.LAMP_GLOW, body, border_radius=2)
    circle(surf, pal.LAMP_HOT, lamp, 0.12 * r, outline=False)
    return surf


def spark(radius: float) -> pygame.Surface:
    """Chispa del farol: halo naranja translúcido, llama y núcleo casi blanco."""
    surf, c = canvas(radius * 2)
    center = (round(c), round(c))
    pygame.draw.circle(surf, pal.SPARK_GLOW, center, round(radius * 1.9))
    flame = [(c, c - 1.4 * radius), (c + radius, c), (c, c + 1.4 * radius), (c - radius, c)]
    polygon(surf, pal.LAMP_GLOW, flame, outline=False)
    circle(surf, pal.SPARK_CORE, (c, c), radius * 0.6, outline=False)
    return surf


def curse_bolt(radius: float) -> pygame.Surface:
    """Proyectil enemigo: halo magenta, contorno oscuro y núcleo claro (se ve sobre todo)."""
    surf, c = canvas(radius * 2)
    pygame.draw.circle(surf, pal.CURSE_GLOW, (round(c), round(c)), round(radius * 1.9))
    circle(surf, pal.CURSE, (c, c), radius)
    circle(surf, pal.CURSE_CORE, (c, c), radius * 0.45, outline=False)
    return surf


def attack_warning(radius: float) -> pygame.Surface:
    """Aviso de disparo: anillo magenta alrededor del enemigo que va a atacar."""
    surf, c = canvas(radius * 1.5)
    pygame.draw.circle(surf, pal.CURSE_WARN, (round(c), round(c)), round(radius * 1.45), 4)
    return surf


def affix_ring(radius: float, color: tuple[int, int, int]) -> pygame.Surface:
    """Anillo de un afijo de élite: contorno oscuro y el color del afijo encima."""
    surf, c = canvas(radius + 3)
    center = (round(c), round(c))
    pygame.draw.circle(surf, (*pal.OUTLINE, 160), center, round(radius) + 1, 4)
    pygame.draw.circle(surf, (*color, 230), center, round(radius), 2)
    return surf


def soul_shard(radius: float, big: bool) -> pygame.Surface:
    """Gema de XP: fragmento de alma facetado con un resplandor tenue."""
    color, light = (pal.SOUL_BIG, pal.SOUL_BIG_LIGHT) if big else (pal.SOUL, pal.SOUL_LIGHT)
    surf, c = canvas(radius * 1.6)
    pygame.draw.circle(surf, (*color, 50), (round(c), round(c)), round(radius * 1.5))
    shard = [
        (c, c - 1.2 * radius),
        (c + 0.8 * radius, c),
        (c, c + 1.2 * radius),
        (c - 0.8 * radius, c),
    ]
    pygame.draw.polygon(surf, pal.SOUL_EDGE, [(round(x), round(y)) for x, y in shard], 0)
    inner = [(x + (c - x) * 0.25, y + (c - y) * 0.25) for x, y in shard]
    polygon(surf, color, inner, outline=False)
    facet = [inner[0], inner[3], (c, c)]
    polygon(surf, light, facet, outline=False)
    return surf


def old_coin(radius: float) -> pygame.Surface:
    """Moneda de oro viejo: canto oscuro, brillo arriba y agujero cuadrado al centro."""
    surf, c = canvas(radius + 1)
    circle(surf, pal.GOLD_DARK, (c, c), radius, outline=False)
    circle(surf, pal.GOLD, (c, c), radius - 1.5, outline=False)
    arc = pygame.Rect(0, 0, round(radius * 1.3), round(radius * 1.3))
    arc.center = (round(c), round(c))
    pygame.draw.arc(surf, pal.GOLD_LIGHT, arc, 1.9, 3.4, 2)
    hole = pygame.Rect(0, 0, max(2, round(radius * 0.55)), max(2, round(radius * 0.55)))
    hole.center = (round(c), round(c))
    pygame.draw.rect(surf, pal.GOLD_DARK, hole)
    return surf


def great_lantern(size: int, lit: bool) -> pygame.Surface:
    """Ícono de un gran farol (fila de faroles del menú y la pausa): encendido o apagado."""
    surf = pygame.Surface((size, size * 2), pygame.SRCALPHA)
    c = size / 2
    if lit:
        pygame.draw.circle(surf, (*pal.LAMP_GLOW, 70), (round(c), round(size * 0.8)), round(c))
    post = pygame.Rect(0, 0, max(2, size // 6), size)
    post.midbottom = (round(c), size * 2)
    pygame.draw.rect(surf, pal.LAMP_FRAME, post)
    body = pygame.Rect(0, 0, round(size * 0.5), round(size * 0.7))
    body.center = (round(c), round(size * 0.8))
    pygame.draw.rect(surf, pal.OUTLINE, body.inflate(4, 4), border_radius=2)
    pygame.draw.rect(surf, pal.LAMP_GLOW if lit else pal.LANTERN_UNLIT, body, border_radius=2)
    if lit:
        circle(surf, pal.LAMP_HOT, body.center, size * 0.12, outline=False)
    return surf


def level_ring(radius: float) -> pygame.Surface:
    """Anillo de subir de nivel: halo cian ancho y tenue con un filo claro encima."""
    surf, c = canvas(radius + 6)
    center = (round(c), round(c))
    pygame.draw.circle(surf, (*pal.LEVEL_UP_RING, 90), center, round(radius) + 4, 9)
    pygame.draw.circle(surf, (*pal.LEVEL_UP_TEXT, 255), center, round(radius), 3)
    return surf
