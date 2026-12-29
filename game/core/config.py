"""Configuración general: pantalla, mapa, guardado y modo debug.

Lo de cada dominio va en su paquete (`*_config.py`: entities, combat, progression,
skills, bosses, render, ui) y el balance en los `*_defs.py`. Colores: game/render/palette.py.
"""

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
# Título, subtítulo y demás textos visibles: game/i18n (es.py, en.py).
# Tope de dt por frame: evita saltos enormes si el navegador pausa la pestaña.
MAX_DT = 0.1

# Mapa
MAP_WIDTH = 4000
MAP_HEIGHT = 4000

FONT_SIZE = 28
MID_FONT_SIZE = 40  # títulos de tarjetas, botones de menú y carteles chicos
BIG_FONT_SIZE = 96  # títulos de pantalla

# Guardado (game/core/save.py)
# Clave de localStorage en el navegador. En itch.io el juego comparte origen con otros
# juegos, así que la clave lleva el nombre del juego (la vieja era genérica).
SAVE_KEY = "rpg-survival-game:save:v1"
LEGACY_SAVE_KEYS = ("survivor_save_v1",)  # se mueven a SAVE_KEY al abrir (core/storage.py)
SAVE_FILE = "save.json"  # archivo en desktop, relativo a donde se corre el juego
CHECKPOINT_NOTICE_TIME = 2.5  # s que se ve "Punto de guardado" al vencer un jefe
RESTART_DELAY = 3.0  # s del aviso "Caíste" antes de reiniciar solo desde el punto de guardado

# Dónde se considera "producción" (game/core/hosts.py): ahí no hay modo debug y sí métricas
PRODUCTION_HOSTS = ("last-watchman.pages.dev",)
# itch.io sirve los juegos HTML5 desde subdominios de itch.zone (p. ej. html-classic.itch.zone)
PRODUCTION_HOST_SUFFIXES = (".itch.zone",)

# Modo debug (game/core/debug.py): F1 lo prende fuera de producción
DEBUG_COINS = 500  # monedas que suma el truco G
DEBUG_TIME_SCALES = (1.0, 2.0, 4.0)  # velocidades que recorre el truco T
DEBUG_MAX_START_LEVEL = 100  # nivel de juego de inicio elegible en el menú
DEBUG_START_LEVEL_BIG_STEP = 10  # salto con Shift + flechas
DEBUG_NEAREST_ENEMIES = 5  # enemigos que lista el panel de enemigos cercanos (tecla C)
STARTUP_INPUT_GRACE = 0.6  # s al abrir en que se ignoran toques y clics (el de pygbag)
PORTRAIT_CHECK_EVERY = 0.5  # s entre consultas de la orientación del celular
