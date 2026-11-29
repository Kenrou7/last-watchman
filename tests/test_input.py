from collections import defaultdict

import pygame

from game.input import direction_from_keys


def pressed(*keys):
    d = defaultdict(bool)
    for k in keys:
        d[k] = True
    return d


def test_wasd():
    assert direction_from_keys(pressed(pygame.K_w)) == (0, -1)
    assert direction_from_keys(pressed(pygame.K_a)) == (-1, 0)
    assert direction_from_keys(pressed(pygame.K_s)) == (0, 1)
    assert direction_from_keys(pressed(pygame.K_d)) == (1, 0)


def test_arrows():
    assert direction_from_keys(pressed(pygame.K_UP)) == (0, -1)
    assert direction_from_keys(pressed(pygame.K_LEFT)) == (-1, 0)
    assert direction_from_keys(pressed(pygame.K_DOWN)) == (0, 1)
    assert direction_from_keys(pressed(pygame.K_RIGHT)) == (1, 0)


def test_diagonal_and_opposites_cancel():
    assert direction_from_keys(pressed(pygame.K_w, pygame.K_RIGHT)) == (1, -1)
    assert direction_from_keys(pressed(pygame.K_a, pygame.K_d)) == (0, 0)
    assert direction_from_keys(pressed()) == (0, 0)


def test_restart_keys():
    from game.input import is_restart_key

    assert is_restart_key(pygame.K_r)
    assert is_restart_key(pygame.K_RETURN)
    assert not is_restart_key(pygame.K_SPACE)
