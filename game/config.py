"""Constantes de configuración y valores de balance del juego."""

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "RPG Survival"
# Tope de dt por frame: evita saltos enormes si el navegador pausa la pestaña.
MAX_DT = 0.1

# Mapa
MAP_WIDTH = 4000
MAP_HEIGHT = 4000
GRID_SIZE = 64

# Jugador
PLAYER_SPEED = 300.0  # px/s
PLAYER_RADIUS = 16

# Colores
BACKGROUND_COLOR = (24, 26, 38)
OUT_OF_MAP_COLOR = (10, 10, 16)
GRID_COLOR = (38, 42, 60)
MAP_BORDER_COLOR = (120, 60, 60)
PLAYER_COLOR = (90, 200, 255)
TEXT_COLOR = (235, 235, 245)

HELLO_TEXT = "Hello survivor"
FONT_SIZE = 28
