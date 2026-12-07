"""HUD y efectos de las habilidades: qué muestra cada espacio y que dibujar no rompa."""

import itertools

import pygame

from game.core import config
from game.core.state import GameState
from game.entities import entity_config
from game.entities.enemy import Enemy
from game.render.frame import Renderer
from game.render.skills import skill_icon_rects, slot_views, welcome_view, zigzag
from game.skills.skill_defs import SKILL_DEFS
from game.skills.slots import SkillSlots
from game.ui import ui_config
from game.world.obstacles import empty_map


def test_slot_views_show_keys_names_levels_and_cooldown():
    slots = SkillSlots()
    slots.learn("coil", level=3)
    views = slot_views(slots)
    assert [v.key for v in views] == ["Q", "W", "E"]
    assert views[1].skill is None and views[1].level == ""
    assert views[0].name == "Bobina de descarga" and views[0].charge == 1
    assert views[0].seconds == "" and views[0].level == "Nv 3"
    slots.skill("coil").cooldown_left = 2.4
    view = slot_views(slots)[0]
    assert view.seconds == "3" and 0 < view.charge < 1


def test_skill_icons_sit_top_left_below_hp_and_coins_without_overlap():
    rects = skill_icon_rects(len(SKILL_DEFS))
    for a, b in itertools.pairwise(rects):
        assert a.right < b.left and a.top == b.top
    hud_bottom = 18 + 14 + 8 + 20  # barra de vida + fila de monedas (game/render/hud.py)
    assert rects[0].top - config.FONT_SIZE >= hud_bottom - 4  # la tecla entra arriba
    # Lejos del centro, donde está el jugador, y de la barra del jefe
    assert rects[-1].right < (config.SCREEN_WIDTH - ui_config.BOSS_BAR_W) // 2
    assert rects[-1].bottom < config.SCREEN_HEIGHT // 2 - 2 * entity_config.PLAYER_RADIUS


def test_welcome_view_lists_recovered_skills_with_keys():
    slots = SkillSlots()
    slots.reset({"coil": 2, "bell": 1})
    view = welcome_view(3, slots)
    assert "3 jefes" in view.bosses
    assert [(v.key, v.level) for v in view.skills] == [("Q", "Nv 2"), ("E", "Nv 1")]
    assert "Q y E" in view.keys
    assert "1 jefe:" in welcome_view(1, slots).bosses
    assert "Todavía no" in welcome_view(0, slots).bosses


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
    s.skills.reset({"coil": 1, "mortar": 1})
    assert s.use_skill(0) and s.use_skill(1)
    r = Renderer()
    r.draw(screen, s)  # rayo y frasco en vuelo
    for _ in range(60):
        s.update(1 / 60)
    assert s.skill_field.puddles
    r.draw(screen, s)  # charco de fuego, recarga en el HUD
    s.skills.learn("bell")
    s.use_skill(2)
    r.draw(screen, s)  # onda
    s.welcome_bosses = 2
    r.draw(screen, s)  # bienvenida
    s.welcome_bosses = None
    s.skill_reward.level_ups = 1
    s.toggle_pause()
    s.open_pending()
    assert s.skill_reward.choosing
    r.draw(screen, s)  # "Subí una habilidad"
