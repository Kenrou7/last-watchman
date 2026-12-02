"""HUD y efectos de las habilidades: qué muestra cada espacio y que dibujar no rompa."""

import pygame

from game import config
from game.enemy import Enemy
from game.obstacles import empty_map
from game.render import Renderer
from game.render_skills import skill_icon_rects, slot_views, zigzag
from game.skills import SkillSlots
from game.state import GameState


def test_slot_views_show_keys_names_and_cooldown():
    slots = SkillSlots()
    slots.equip("coil", 1)
    views = slot_views(slots)
    assert [v.key for v in views] == ["Q", "E"]
    assert views[0].skill is None
    assert views[1].name == "Bobina de descarga" and views[1].charge == 1
    assert views[1].seconds == ""
    coil = slots.skill("coil")
    coil.cooldown_left = 2.4
    view = slot_views(slots)[1]
    assert view.seconds == "3" and 0 < view.charge < 1


def test_skill_icons_are_centered_at_the_bottom_without_overlap():
    w, h = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
    a, b = skill_icon_rects(w, h, 2)
    assert a.right < b.left
    assert abs((a.left + b.right) / 2 - w / 2) <= 1
    assert b.bottom < h


def test_zigzag_keeps_the_chain_endpoints():
    points = [(0, 0), (100, 0), (100, 100)]
    path = zigzag(points, 0.1)
    assert path[0] == points[0] and path[-1] == points[-1]
    assert path[2] == points[1] and len(path) == 2 * len(points) - 1


def test_render_with_skills_and_effects_does_not_crash():
    pygame.init()
    screen = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    s = GameState(seed=0)
    s.set_obstacles(empty_map(s.map_w, s.map_h))
    s.enemies.clear()
    p = s.player
    s.enemies.extend(Enemy(p.x + 300 + i * 5, p.y, 0, 10, 0, hp=10**6) for i in range(4))
    s.skills.equip("mortar", 0)
    s.skills.equip("coil", 1)
    assert s.use_skill(0) and s.use_skill(1)
    r = Renderer()
    r.draw(screen, s)  # rayo y frasco en vuelo
    for _ in range(60):
        s.update(1 / 60)
    assert s.skill_field.puddles
    r.draw(screen, s)  # charco de fuego, recarga en el HUD
    s.skills.slots[1] = None
    s.skills.equip("bell", 1)
    s.use_skill(1)
    r.draw(screen, s)  # onda
