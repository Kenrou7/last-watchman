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

FONT_SIZE = 28

# Vida del jugador
PLAYER_MAX_HP = 100
PLAYER_INVULNERABILITY = 0.5  # s sin recibir daño después de un golpe

# Enemigos (tipos en game/enemy_defs.py, oleadas en game/wave_defs.py)
ENEMY_SPAWN_MARGIN = 80  # px fuera del borde de la pantalla donde aparecen
MAX_ENEMIES = 300  # el jefe no cuenta para el tope
SEPARATION_STRENGTH = 1.0  # fracción del solapamiento que se corrige por frame

# Colores (enemigos / UI)
PLAYER_HIT_COLOR = (255, 255, 255)
HP_BAR_BG = (60, 20, 25)
HP_BAR_FG = (80, 220, 110)
GAME_OVER_OVERLAY = (0, 0, 0, 170)

# Feedback de impacto
HIT_FLASH_TIME = 0.1  # s que el enemigo se ve blanco al recibir daño
ENEMY_HIT_COLOR = (255, 240, 240)

# Armas (las definiciones están en game/weapon_defs.py)
STARTING_WEAPON = "magic_bolt"
MAX_PROJECTILES = 200
PROJECTILE_COLOR = (255, 220, 90)

# Experiencia
XP_BASE = 5  # XP para pasar de nivel 1 a 2
XP_EXPONENT = 1.2  # XP para pasar del nivel n al n+1 = round(XP_BASE * n ** XP_EXPONENT)
GEM_RADIUS = 6
PICKUP_RADIUS = 110.0  # px: dentro de este radio la gema vuela hacia el jugador
GEM_ATTRACT_SPEED = 480.0  # px/s
MAX_GEMS = 150  # si hay más, se fusionan en gemas de mayor valor

GEM_COLOR = (80, 200, 255)
GEM_BIG_COLOR = (190, 110, 255)  # gemas fusionadas (valor > 1)
XP_BAR_BG = (30, 34, 60)
XP_BAR_FG = (80, 170, 255)

# Mejoras al subir de nivel (definiciones en game/upgrade_defs.py)
UPGRADE_CHOICES = 3

UPGRADE_CARD_W = 300
UPGRADE_CARD_H = 180
UPGRADE_CARD_GAP = 40
UPGRADE_CARD_BG = (40, 44, 70)
UPGRADE_CARD_SELECTED = (255, 220, 90)
UPGRADE_OVERLAY = (0, 0, 0, 150)

# Jefe
BOSS_BAR_W = 600
BOSS_BAR_H = 16
BOSS_BAR_BG = (60, 15, 20)
BOSS_BAR_FG = (220, 40, 60)

# Monedas (probabilidades por tipo en game/enemy_defs.py)
COIN_RADIUS = 7
MAX_COINS = 100  # si hay más en el piso, se fusionan como las gemas
COIN_COLOR = (255, 205, 60)

# Guardado (game/save.py)
SAVE_KEY = "survivor_save_v1"  # clave de localStorage en el navegador
SAVE_FILE = "save.json"  # archivo en desktop, relativo a donde se corre el juego

# Tienda de mejoras permanentes (definiciones en game/shop_defs.py)
SHOP_ROW_W = 640
SHOP_ROW_H = 70
SHOP_ROW_GAP = 12
SHOP_ROW_BG = (40, 44, 70)
SHOP_ROW_MAXED = (30, 60, 40)
SHOP_DIM_TEXT = (140, 140, 160)

# Menú de inicio y pausa
MENU_BUTTON_W = 320
MENU_BUTTON_H = 60
MENU_BUTTON_GAP = 18
MENU_BG = (14, 15, 24)
CONTROLS_TEXT = "WASD o flechas: moverse · las armas disparan solas · Esc o P: pausa"
