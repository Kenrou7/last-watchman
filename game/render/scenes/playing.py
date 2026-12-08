"""La partida y "Caíste": capas del mundo y del HUD, y encima el cartel activo."""

from game.render.registries import SCENE_DRAW, draw_play
from game.ui.menu import Screen

SCENE_DRAW.register(Screen.PLAYING, draw_play)
SCENE_DRAW.register(Screen.GAME_OVER, draw_play)
