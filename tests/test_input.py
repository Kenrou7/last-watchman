from collections import defaultdict

import pygame

from game.ui.input import direction_from_keys


def pressed(*keys):
    d = defaultdict(bool)
    for k in keys:
        d[k] = True
    return d


def test_wasd_does_not_move():
    """Las letras son habilidades (Q, W, E, R) y trucos: el movimiento es solo con flechas."""
    for k in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
        assert direction_from_keys(pressed(k)) == (0, 0)


def test_menu_navigation_uses_only_arrows():
    from game.ui.input import NEXT_KEYS, PREV_KEYS

    letters = {pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d}
    assert not letters & set(PREV_KEYS + NEXT_KEYS)


def test_arrows():
    assert direction_from_keys(pressed(pygame.K_UP)) == (0, -1)
    assert direction_from_keys(pressed(pygame.K_LEFT)) == (-1, 0)
    assert direction_from_keys(pressed(pygame.K_DOWN)) == (0, 1)
    assert direction_from_keys(pressed(pygame.K_RIGHT)) == (1, 0)


def test_diagonal_and_opposites_cancel():
    assert direction_from_keys(pressed(pygame.K_UP, pygame.K_RIGHT)) == (1, -1)
    assert direction_from_keys(pressed(pygame.K_LEFT, pygame.K_RIGHT)) == (0, 0)
    assert direction_from_keys(pressed()) == (0, 0)


def test_restart_keys():
    from game.ui.input import is_restart_key

    assert is_restart_key(pygame.K_r)
    assert is_restart_key(pygame.K_RETURN)
    assert not is_restart_key(pygame.K_SPACE)
