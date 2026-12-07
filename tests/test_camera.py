from game.core.camera import Camera


def cam():
    return Camera(1280, 720, 4000, 4000)


def test_centers_on_target_in_middle():
    c = cam()
    c.follow(2000, 2000)
    assert c.world_to_screen(2000, 2000) == (640, 360)


def test_clamps_to_map_corners():
    c = cam()
    c.follow(0, 0)
    assert (c.x, c.y) == (0, 0)
    c.follow(4000, 4000)
    assert (c.x, c.y) == (4000 - 1280, 4000 - 720)


def test_map_smaller_than_view_is_centered():
    c = Camera(1280, 720, 640, 360)
    c.follow(100, 100)
    assert (c.x, c.y) == (-320, -180)
