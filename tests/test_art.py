"""Estética (carta 16): sprites pre-renderizados, suelo y luz, sin pantalla."""

import dataclasses

import pygame
import pytest

from game import config, palette
from game.art_enemies import ENEMY_ART
from game.art_world import MARGIN, ground_tile, light_map
from game.enemy_defs import ENEMY_DEFS
from game.sprites import Sprite, SpriteBank
from game.validation import DefinitionError

PALETTE_COLORS = {v for k, v in vars(palette).items() if k.isupper()}


@pytest.fixture(scope="module")
def bank() -> SpriteBank:
    return SpriteBank()


def _all_sprites(bank: SpriteBank) -> dict[str, Sprite]:
    return {
        **{f"enemigo {k}": s for k, s in bank.enemies.items()},
        "jugador": bank.player,
        "gema": bank.gem(config.GEM_RADIUS, False),
        "gema grande": bank.gem(config.GEM_RADIUS, True),
        "moneda": bank.coin(config.COIN_RADIUS),
        "chispa": bank.projectile(5),
    }


def _opaque_colors(surf: pygame.Surface) -> set[tuple[int, int, int]]:
    w, h = surf.get_size()
    return {
        tuple(surf.get_at((x, y)))[:3]
        for x in range(w)
        for y in range(h)
        if surf.get_at((x, y)).a > 127
    }


def test_every_enemy_type_has_a_drawing_and_a_palette_color():
    for kind, d in ENEMY_DEFS.items():
        assert d.sprite in ENEMY_ART, kind
        assert d.color in PALETTE_COLORS, kind


def test_unknown_sprite_fails_when_building_the_bank():
    broken = dataclasses.replace(ENEMY_DEFS["basic"], sprite="dragon")
    with pytest.raises(DefinitionError, match="sprite desconocido: 'dragon'"):
        SpriteBank({"basic": broken})


def test_sprites_fit_their_surface(bank):
    # Borde transparente: ninguna figura queda recortada por el lienzo.
    for name, sprite in _all_sprites(bank).items():
        img = sprite.image
        w, h = img.get_size()
        border = [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)]
        border += [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)]
        assert all(img.get_at(p).a == 0 for p in border), name


def test_sprites_are_not_flat_shapes(bank):
    # Cada sprite tiene detalle (contorno, sombras, ojos…): nada de círculos de un color.
    for name, sprite in _all_sprites(bank).items():
        assert len(_opaque_colors(sprite.image)) >= 3, name


def test_hit_flash_is_the_same_silhouette_in_one_color(bank):
    for name, sprite in _all_sprites(bank).items():
        shape = pygame.mask.from_surface(sprite.image)
        flash = pygame.mask.from_surface(sprite.flash)
        assert shape.count() == flash.count() > 0, name
        assert _opaque_colors(sprite.flash) == {palette.HIT_FLASH}, name


def test_sprite_is_centered_on_the_entity(bank):
    sprite = bank.enemies["boss"]
    x, y = sprite.topleft(500.4, 300.6)
    w, h = sprite.image.get_size()
    assert (x + w // 2, y + h // 2) == (500, 301)


def test_sprites_scale_with_the_entity_and_are_cached(bank):
    sizes = {k: s.image.get_width() for k, s in bank.enemies.items()}
    assert sizes["boss"] > sizes["tank"] > sizes["basic"]
    small, big = bank.gem(config.GEM_RADIUS, False), bank.gem(config.GEM_RADIUS, True)
    assert big.image.get_width() > small.image.get_width()
    assert bank.coin(config.COIN_RADIUS) is bank.coin(config.COIN_RADIUS)


def test_ground_tiles_are_deterministic_varied_and_seamless():
    size = config.GROUND_TILE
    a, again, b = ground_tile(size, 0), ground_tile(size, 0), ground_tile(size, 1)
    assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(again, "RGB")
    assert pygame.image.tobytes(a, "RGB") != pygame.image.tobytes(b, "RGB")
    # Los detalles no tocan el borde: los tiles se alternan sin costuras.
    edge = MARGIN // 2
    for tile in (a, b):
        band = [(x, y) for x in range(size) for y in (*range(edge), *range(size - edge, size))]
        band += [(y, x) for x, y in band]
        assert {tuple(tile.get_at(p))[:3] for p in band} == {palette.GROUND}


def test_light_is_warm_at_the_lamp_and_fades_into_fog():
    w, h = 400, 300
    light = light_map((w, h), radius=40, falloff=100)
    cy = h // 2
    assert tuple(light.get_at((w // 2, cy)))[:3] == palette.LAMP_CORE
    assert tuple(light.get_at((0, 0)))[:3] == palette.FOG
    ray = [sum(tuple(light.get_at((x, cy)))[:3]) for x in range(w // 2, w)]
    assert all(a >= b for a, b in zip(ray, ray[1:], strict=False))
