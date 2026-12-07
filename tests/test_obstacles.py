"""Obstáculos: generación, colisión, navegación de enemigos y botín fuera de los muros."""

import dataclasses
import math
import random

import pytest

from game.combat.combat import update_projectiles
from game.combat.weapons import Projectile, create_weapon
from game.core.state import GameState
from game.core.validation import DefinitionError
from game.entities.enemy import Enemy
from game.entities.player import Player
from game.progression.upgrades import Modifiers
from game.world.game_level import GameLevel
from game.world.navigation import FlowField, clear_line
from game.world.obstacle_defs import LAYOUT, ObstacleLayout, ShapeDef
from game.world.obstacle_gen import _check_connected, generate
from game.world.obstacles import Obstacle, ObstacleMap
from game.world.wave_defs import BOSS_EVERY

MAP = 4000
CENTER = (MAP / 2, MAP / 2)
SEEDS = range(8)


def wall_map(*rects: tuple[float, float, float, float], size: float = 800) -> ObstacleMap:
    return ObstacleMap([Obstacle("wall", (r,)) for r in rects], size, size, 40)


# --- Generación ---------------------------------------------------------------


@pytest.mark.parametrize("seed", SEEDS)
def test_generated_map_is_connected_with_coverage_in_range(seed):
    ob = generate(MAP, MAP, CENTER, random.Random(seed))
    assert 0.12 <= ob.coverage <= 0.20
    free = set(ob.free_cells())
    assert ob.reachable_from(*ob.cell_of(*CENTER)) == free


def test_generation_is_deterministic_per_seed():
    a = generate(MAP, MAP, CENTER, random.Random(3))
    b = generate(MAP, MAP, CENTER, random.Random(3))
    c = generate(MAP, MAP, CENTER, random.Random(4))
    assert a.obstacles == b.obstacles
    assert a.obstacles != c.obstacles


@pytest.mark.parametrize("seed", SEEDS)
def test_start_area_is_clear(seed):
    ob = generate(MAP, MAP, CENTER, random.Random(seed))
    assert not ob.overlaps(*CENTER, LAYOUT.start_clear - 1)


def test_map_has_long_walls_and_several_kinds():
    ob = generate(MAP, MAP, CENTER, random.Random(0))
    kinds = {o.kind for o in ob.obstacles}
    assert {"wall", "column", "tombs"} <= kinds
    longest = max(max(o.bounds[2], o.bounds[3]) for o in ob.obstacles)
    assert longest >= 12 * LAYOUT.cell


def test_generation_stops_at_coverage_target():
    sparse = dataclasses.replace(LAYOUT, coverage=(0.02, 0.02))
    ob = generate(MAP, MAP, CENTER, random.Random(0), sparse)
    assert 0.02 <= ob.coverage < 0.05


def test_invalid_layout_fails_on_load():
    with pytest.raises(DefinitionError):
        ObstacleLayout(40, 3, (0.3, 0.1), 300, 100, LAYOUT.shapes)
    with pytest.raises(DefinitionError):
        ShapeDef(weight=1, length=(5, 2), width=(1, 1))


# --- Colisión ------------------------------------------------------------------


def test_player_stops_at_wall():
    ob = wall_map((400, 0, 40, 800))
    p = Player(300, 400, speed=300, radius=16)
    for _ in range(60):
        p.move((1, 0), 1 / 60, 800, 800)
        p.x, p.y = ob.push_out(p.x, p.y, p.radius)
    assert p.x == pytest.approx(400 - 16)


def test_moving_diagonally_into_wall_slides_along_it():
    ob = wall_map((0, 400, 800, 40))
    p = Player(200, 380, speed=300, radius=16)
    p.move((1, 1), 0.1, 800, 800)
    x, y = ob.push_out(p.x, p.y, p.radius)
    assert y == pytest.approx(400 - 16)
    assert x == pytest.approx(200 + 300 * 0.1 / math.sqrt(2))


def test_does_not_snag_on_seam_between_two_rects():
    # Dos rectángulos pegados forman una pared lisa: el cuerpo se desliza sin trabarse.
    ob = wall_map((0, 400, 400, 40), (400, 400, 400, 40))
    x, y = 380.0, 390.0
    for _ in range(30):
        x, y = ob.push_out(x + 2, y + 2, 16)
    assert y == pytest.approx(384)
    assert x == pytest.approx(440)


def test_center_inside_wall_is_pushed_out_by_nearest_face():
    ob = wall_map((400, 400, 80, 200))
    x, y = ob.push_out(410, 500, 10)
    assert (x, y) == pytest.approx((390, 500))
    assert not ob.overlaps(x, y, 10)


def test_free_spot_moves_out_of_thick_block():
    ob = wall_map((200, 200, 400, 400))
    x, y = ob.free_spot(400, 400, 7)
    assert not ob.overlaps(x, y, 7)
    assert not ob.point_blocked(x, y)


def test_free_spot_searches_further_when_push_out_lands_in_another_wall():
    # Un pasillo de 20 px entre dos muros: empujar hacia afuera no alcanza para r=15.
    ob = wall_map((0, 0, 800, 400), (0, 420, 600, 380))
    x, y = ob.free_spot(300, 390, 15)
    assert not ob.overlaps(x, y, 15)
    assert not ob.point_blocked(x, y)


def test_free_spot_fails_when_no_place_fits_the_radius():
    ob = wall_map((0, 0, 380, 800), (420, 0, 380, 800))  # solo un pasillo de 40 px
    with pytest.raises(RuntimeError):
        ob.free_spot(400, 400, 30)


def test_visible_only_returns_obstacles_in_view():
    ob = wall_map((0, 0, 40, 40), (700, 700, 40, 40))
    assert [o.bounds for o in ob.visible(0, 0, 300, 300)] == [(0, 0, 40, 40)]


# --- Navegación -----------------------------------------------------------------


def chase_until_caught(ob: ObstacleMap, enemy: Enemy, target: tuple[float, float]) -> float:
    """Segundos que tarda en tocar el objetivo (inf si no llega en 20 s)."""
    flow = FlowField(ob)
    dt = 1 / 60
    for frame in range(20 * 60):
        flow.update(*target, dt)
        enemy.chase(*flow.waypoint(enemy.x, enemy.y, *target), dt)
        enemy.x, enemy.y = ob.push_out(enemy.x, enemy.y, enemy.radius)
        if enemy.touches(*target, 16):
            return frame * dt
    return math.inf


def test_enemy_behind_wall_goes_around_it():
    ob = wall_map((380, 120, 40, 560))  # muro vertical entre los dos
    enemy = Enemy(200, 400, speed=150, radius=14, damage=1)
    assert not clear_line(ob, enemy.x, enemy.y, 600, 400)
    assert chase_until_caught(ob, enemy, (600, 400)) < 10


def test_enemy_escapes_u_shaped_trap():
    # Con persecución en línea recta quedaría trabado dentro de la U.
    ob = wall_map((200, 200, 400, 40), (200, 200, 40, 400), (200, 560, 400, 40), size=1000)
    enemy = Enemy(400, 400, speed=150, radius=14, damage=1)
    assert chase_until_caught(ob, enemy, (800, 400)) < 15


def test_enemy_with_line_of_sight_goes_straight():
    ob = wall_map((0, 0, 40, 40))
    flow = FlowField(ob)
    flow.update(600, 400, 0.0)
    assert flow.waypoint(500, 400, 600, 400) == (600, 400)


def test_flow_field_recomputes_only_on_cell_change_and_throttled():
    flow = FlowField(wall_map())
    flow.update(100, 100, 0.0)
    flow.update(105, 105, 0.05)  # misma celda
    assert flow.recomputes == 1
    flow.update(300, 100, 0.1)  # otra celda, pero muy pronto
    assert flow.recomputes == 1
    flow.update(300, 100, 0.2)
    assert flow.recomputes == 2


# --- Integración con la partida ---------------------------------------------------


def test_projectile_dies_on_wall():
    ob = wall_map((400, 0, 40, 800))
    shot = Projectile(380, 400, 600, 0, damage=1, radius=4, max_distance=900)
    target = Enemy(500, 400, speed=0, radius=14, damage=0, hp=5)
    player = Player(300, 400, 0, 16)
    alive = update_projectiles([], player, [target], Modifiers(), [shot], 1 / 30, ob)
    assert alive == []
    assert target.hp == 5


def overlapping(ob: ObstacleMap, x: float, y: float, r: float) -> bool:
    # 1 px de tolerancia: la corrección es exacta salvo redondeo.
    return ob.overlaps(x, y, max(r - 1, 0.5))


@pytest.mark.parametrize("seed", range(3))
def test_nothing_ends_inside_a_wall_during_a_run(seed):
    s = GameState(seed=seed)
    s.player.hp = 10**9
    rng = random.Random(seed)
    move = (1.0, 0.0)
    ob = s.obstacles
    for frame in range(60 * 60):
        if frame % 30 == 0:
            move = (rng.uniform(-1, 1), rng.uniform(-1, 1))
        if s.choosing:
            s.choose(0)
        s.update(1 / 30, move)
        p = s.player
        assert not overlapping(ob, p.x, p.y, p.radius)
        for e in s.enemies:
            assert not overlapping(ob, e.x, e.y, e.radius)
        for g in [*s.gems, *s.coins]:
            assert not ob.point_blocked(g.x, g.y)
    assert s.kills > 0


def test_enemies_never_spawn_inside_walls():
    s = GameState(seed=1)
    for _ in range(300):
        e = s.spawn_enemy("tank")
        assert e is not None
        assert not s.obstacles.overlaps(e.x, e.y, e.radius)


def test_loot_dropped_inside_wall_is_moved_out():
    s = GameState(seed=0)
    s.game_level = GameLevel(BOSS_EVERY)
    rect = s.obstacles.rects[0]
    cx, cy = rect[0] + rect[2] / 2, rect[1] + rect[3] / 2
    boss = s.start_boss_fight().boss  # suelta una lluvia de gemas y monedas
    boss.x, boss.y, boss.hp = cx, cy, 0
    s._update_combat(0.0)
    assert len(s.gems) > 1
    for item in [*s.gems, *s.coins]:
        assert not s.obstacles.overlaps(item.x, item.y, item.radius)


def test_weapon_aims_at_visible_enemy_instead_of_one_behind_wall():
    ob = wall_map((400, 0, 40, 800))
    player = Player(300, 400, 0, 16)
    hidden = Enemy(480, 400, speed=0, radius=14, damage=0, hp=5)  # más cerca, detrás del muro
    visible = Enemy(300, 600, speed=0, radius=14, damage=0, hp=5)
    weapon = create_weapon("magic_bolt")
    shots = update_projectiles([weapon], player, [hidden, visible], Modifiers(), [], 0.0, ob)
    assert len(shots) == 1
    assert shots[0].vx == pytest.approx(0, abs=1e-9)
    assert shots[0].vy > 0


def test_map_with_an_enclosed_zone_fails_the_connectivity_check():
    # Un anillo de muros encierra celdas libres a las que no se llega desde afuera.
    ring = [(400, 400, 200, 40), (400, 560, 200, 40), (400, 400, 40, 200), (560, 400, 40, 200)]
    with pytest.raises(RuntimeError, match="zonas encerradas"):
        _check_connected(wall_map(*ring), (100, 100))
