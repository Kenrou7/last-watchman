"""Estética (carta 16): sprites pre-renderizados, suelo y luz, sin pantalla."""

import dataclasses

import pygame
import pytest

from game.bosses.gen import generate_boss
from game.bosses.look_defs import BOSS_SHAPES, SPECIAL_SHAPES, TRAIT_NAMES, TRAIT_VARIANTS
from game.bosses.looks import BossLook, Traits
from game.core.validation import DefinitionError
from game.entities import entity_config
from game.entities.enemy_defs import ENEMY_DEFS
from game.render import palette, render_config
from game.render.art.bosses import boss_art
from game.render.art.enemies import ENEMY_ART
from game.render.art.world import MARGIN, ground_tile, light_map
from game.render.sprites import Sprite, SpriteBank

BOSS_LEVELS = (10, 50, 100, 500)  # uno por categoría
PALETTE_COLORS = {v for k, v in vars(palette).items() if k.isupper()}


@pytest.fixture(scope="module")
def bank() -> SpriteBank:
    return SpriteBank()


def _all_sprites(bank: SpriteBank) -> dict[str, Sprite]:
    return {
        **{f"enemigo {k}": s for k, s in bank.enemies.items()},
        "jugador": bank.player,
        "gema": bank.gem(entity_config.GEM_RADIUS, False),
        "gema grande": bank.gem(entity_config.GEM_RADIUS, True),
        "moneda": bank.coin(entity_config.COIN_RADIUS),
        "chispa": bank.projectile(5),
        **{f"jefe {lvl}": bank.boss(generate_boss(lvl)) for lvl in BOSS_LEVELS},
    }


def _opaque_colors(surf: pygame.Surface) -> set[tuple[int, int, int]]:
    w, h = surf.get_size()
    pixels = (surf.get_at((x, y)) for x in range(w) for y in range(h))
    return {(c.r, c.g, c.b) for c in pixels if c.a > 127}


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
    sprite = bank.boss(generate_boss(10))
    x, y = sprite.topleft(500.4, 300.6)
    w, h = sprite.image.get_size()
    assert (x + w // 2, y + h // 2) == (500, 301)


def test_sprites_scale_with_the_entity_and_are_cached(bank):
    sizes = {k: s.image.get_width() for k, s in bank.enemies.items()}
    assert bank.boss(generate_boss(10)).image.get_width() > sizes["tank"] > sizes["basic"]
    small, big = bank.gem(entity_config.GEM_RADIUS, False), bank.gem(entity_config.GEM_RADIUS, True)
    assert big.image.get_width() > small.image.get_width()
    assert bank.coin(entity_config.COIN_RADIUS) is bank.coin(entity_config.COIN_RADIUS)


def test_boss_sprite_is_cached_per_level_and_grows_with_its_tier(bank):
    assert bank.boss(generate_boss(30)) is bank.boss(generate_boss(30))
    widths = [bank.boss(generate_boss(lvl)).image.get_width() for lvl in BOSS_LEVELS]
    assert widths == sorted(widths)


def test_boss_robes_come_from_the_palette():
    robes = {
        *palette.BOSS_ROBES,
        *palette.BOSS_ROBES_SUPER,
        *palette.BOSS_ROBES_MEGA,
        *palette.BOSS_ROBES_DIVINE,
    }
    assert {generate_boss(lvl).color for lvl in range(10, 1001, 10)} <= robes


ALL_SHAPES = (*BOSS_SHAPES, *SPECIAL_SHAPES)


def test_every_silhouette_draws_with_every_tier_accessory():
    # Corona, alas y halo caben en el lienzo sobre cualquier forma, y cada forma es otra.
    masks = {}
    for lvl in BOSS_LEVELS:
        for shape in ALL_SHAPES:
            look = BossLook(shape, Traits(2, 2, 2, 2, 1))  # la variante más ancha
            img = boss_art(dataclasses.replace(generate_boss(lvl), look=look))
            w, h = img.get_size()
            border = [(x, y) for x in range(w) for y in (0, h - 1)]
            border += [(x, y) for y in range(h) for x in (0, w - 1)]
            assert all(img.get_at(p).a == 0 for p in border), (lvl, shape)
            assert len(_opaque_colors(img)) >= 3, (lvl, shape)
            masks[shape] = pygame.mask.from_surface(img).count()
    assert len(set(masks.values())) == len(ALL_SHAPES)


@pytest.mark.parametrize("shape", ALL_SHAPES)
def test_each_trait_changes_the_drawing(shape):
    spec = generate_boss(10)
    base = Traits()
    plain = _boss_bytes(spec, BossLook(shape, base))
    for name in TRAIT_NAMES:
        for variant in range(1, TRAIT_VARIANTS):
            look = BossLook(shape, dataclasses.replace(base, **{name: variant}))
            assert _boss_bytes(spec, look) != plain, (shape, name, variant)


def test_a_later_round_of_specials_tints_the_boss():
    spec = generate_boss(50)
    again = BossLook(spec.look.shape, spec.look.traits, tone=1)
    assert _boss_bytes(spec, again) != _boss_bytes(spec, spec.look)


def _boss_bytes(spec, look) -> bytes:
    return pygame.image.tobytes(boss_art(dataclasses.replace(spec, look=look)), "RGBA")


def test_boss_art_is_the_same_for_the_same_level():
    for lvl in (10, 30, 60):
        a, b = boss_art(generate_boss(lvl)), boss_art(generate_boss(lvl))
        assert pygame.image.tobytes(a, "RGBA") == pygame.image.tobytes(b, "RGBA")


def test_ground_tiles_are_deterministic_varied_and_seamless():
    size = render_config.GROUND_TILE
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
