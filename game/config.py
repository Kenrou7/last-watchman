"""Constantes de configuración y valores de balance del juego. Colores: game/palette.py."""

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
# Título, subtítulo y demás textos visibles: game/i18n (es.py, en.py).
# Tope de dt por frame: evita saltos enormes si el navegador pausa la pestaña.
MAX_DT = 0.1

# Mapa
MAP_WIDTH = 4000
MAP_HEIGHT = 4000

# Jugador
PLAYER_SPEED = 300.0  # px/s
PLAYER_RADIUS = 16

FONT_SIZE = 28

# Estética (colores en game/palette.py)
GROUND_TILE = 256  # px del tile de suelo pre-renderizado
GROUND_VARIANTS = 4  # tiles distintos que se alternan para que no se note la repetición
LIGHT_RADIUS = 260  # px de luz plena alrededor del farol
LIGHT_FALLOFF = 380  # px en los que la luz se apaga hasta la niebla

# Vida del jugador
PLAYER_MAX_HP = 100
PLAYER_INVULNERABILITY = 0.5  # s sin recibir daño después de un golpe

# Enemigos (tipos en game/enemy_defs.py, oleadas en game/wave_defs.py)
ENEMY_SPAWN_MARGIN = 80  # px fuera del borde de la pantalla donde aparecen
MAX_ENEMIES = 300  # el jefe no cuenta para el tope
SEPARATION_STRENGTH = 1.0  # fracción del solapamiento que se corrige por frame

# Feedback de impacto
HIT_FLASH_TIME = 0.1  # s que el enemigo parpadea al recibir daño

# Feedback de daño al jugador (game/hurt.py, game/sfx.py)
HURT_RISE = 0.04  # s que tarda en entrar la viñeta roja
HURT_FADE = 0.35  # s que tarda en desvanecerse
HURT_MIN_ALPHA = 120  # opacidad máxima del golpe con la vida llena (0-255)
HURT_MAX_ALPHA = 235  # con la vida casi vacía
HURT_VIGNETTE_INNER = 0.7  # tamaño del centro limpio, en fracción de media pantalla
HURT_SOUND_VOLUME = 0.8  # relativo al volumen general del perfil
HURT_SOUND_DURATION = 0.22  # s
HURT_SOUND_PITCH = (130.0, 48.0)  # Hz al principio y al final del golpe (cae: grave)

# Feedback de subir de nivel (game/level_fx.py, game/sfx.py, game/render_level_up.py)
LEVEL_UP_RING_TIME = 0.55  # s que tarda el anillo en abrirse y apagarse
LEVEL_UP_RING_RADIUS = (18, 96)  # px al empezar y al terminar
LEVEL_UP_RING_ALPHA = 220  # opacidad inicial del anillo (0-255)
LEVEL_UP_TEXT_TIME = 1.5  # s que dura "¡Nivel N!"
LEVEL_UP_TEXT_FADE = 0.5  # s finales en los que se desvanece
LEVEL_UP_TEXT_RISE = 28.0  # px que sube mientras dura
LEVEL_UP_TEXT_GAP = 46  # px entre el centro del jugador y la base del texto
LEVEL_UP_SOUND_GAP = 0.3  # s: otra subida antes de esto no repite el jingle
LEVEL_UP_SOUND_VOLUME = 0.5  # relativo al volumen general del perfil
LEVEL_UP_SOUND_NOTES = (523.25, 659.25, 783.99, 1046.5)  # Hz: do-mi-sol-do, ascendente
LEVEL_UP_SOUND_STEP = 0.07  # s entre una nota y la siguiente
LEVEL_UP_SOUND_TAIL = 0.35  # s que suena la última nota

# Armas (las definiciones están en game/weapon_defs.py)
STARTING_WEAPON = "magic_bolt"
MAX_PROJECTILES = 200
MAX_ENEMY_PROJECTILES = 120  # proyectiles enemigos vivos (game/enemy_attacks.py)

# Experiencia
XP_BASE = 5  # XP para pasar de nivel 1 a 2
XP_EXPONENT = 1.2  # XP para pasar del nivel n al n+1 = round(XP_BASE * n ** XP_EXPONENT)
GEM_RADIUS = 6
PICKUP_RADIUS = 110.0  # px: dentro de este radio la gema vuela hacia el jugador
GEM_ATTRACT_SPEED = 480.0  # px/s
MAX_GEMS = 150  # si hay más, se fusionan en gemas de mayor valor
GEM_BIG_EXTRA_RADIUS = 3  # px de más con que se dibujan las gemas fusionadas

# Mejoras al subir de nivel (definiciones en game/upgrade_defs.py)
UPGRADE_CHOICES = 3

UPGRADE_CARD_W = 300
UPGRADE_CARD_H = 180
UPGRADE_CARD_GAP = 40

# Jefe
BOSS_BAR_W = 600
BOSS_BAR_H = 16
# Indicador de dónde está el jefe (game/boss_marker.py, game/render_boss.py)
BOSS_MARKER_MARGIN = 28  # px del borde de la pantalla donde se pega la flecha
BOSS_MARKER_TOP = 120  # px desde arriba: la flecha no se mete debajo del HUD
BOSS_MARKER_SIZE = 13  # px de largo (desde el centro) de la flecha
BOSS_MARKER_ANGLES = 32  # rotaciones pre-renderizadas de la flecha
BOSS_MARKER_FADE = 1500  # px fuera de la pantalla en los que la flecha llega a su mínimo
BOSS_MARKER_ALPHA_MIN = 70  # opacidad de la flecha con el jefe lejos
BOSS_MARKER_ALPHA_MAX = 210  # opacidad con el jefe a punto de entrar en la pantalla
BOSS_GLOW_ALPHA = 170  # opacidad del aura con el jefe en plena niebla

# Nivel de juego (barra arriba al centro del HUD)
LEVEL_BAR_W = 180
LEVEL_BAR_H = 6

# Monedas (probabilidades por tipo en game/enemy_defs.py)
COIN_RADIUS = 7
MAX_COINS = 100  # si hay más en el piso, se fusionan como las gemas

# Guardado (game/save.py)
SAVE_KEY = "survivor_save_v1"  # clave de localStorage en el navegador
SAVE_FILE = "save.json"  # archivo en desktop, relativo a donde se corre el juego
CHECKPOINT_NOTICE_TIME = 2.5  # s que se ve "Punto de guardado" al vencer un jefe
RESTART_DELAY = 3.0  # s del aviso "Caíste" antes de reiniciar solo desde el punto de guardado

# Tienda de mejoras permanentes (definiciones en game/shop_defs.py)
SHOP_ROW_W = 640
SHOP_ROW_H = 70
SHOP_ROW_GAP = 12

# Menú de inicio y pausa
MENU_BUTTON_W = 460  # entra "Continuar (nivel de juego N · jugador N)"
MENU_BUTTON_H = 52
MENU_BUTTON_GAP = 14
# El menú de inicio se apila desde abajo: arriba quedan el sereno y el título
MAIN_MENU_BUTTON_H = 38  # más bajos que los de la pausa: entran 7 (con libro y tutorial)
MAIN_MENU_BUTTON_GAP = 6
MAIN_MENU_BOTTOM_MARGIN = 135  # px del último botón al borde (entran las ayudas)

# Modo debug (game/debug.py): F1 lo prende fuera de producción
DEBUG_PRODUCTION_HOSTS = ("last-watchman.pages.dev",)
DEBUG_COINS = 500  # monedas que suma el truco G
DEBUG_TIME_SCALES = (1.0, 2.0, 4.0)  # velocidades que recorre el truco T
DEBUG_MAX_START_LEVEL = 100  # nivel de juego de inicio elegible en el menú
DEBUG_START_LEVEL_BIG_STEP = 10  # salto con Shift + flechas

# Habilidades activas (definiciones y balance en game/skill_defs.py)
SKILL_REWARD_CHOICES = 2  # opciones al vencer un jefe: habilidad nueva o mejora de una
SKILL_FLASH_TIME = 0.3  # s que se ven el rayo, la onda de la campana y la explosión
SKILL_ICON = 44  # px del ícono de cada habilidad en el HUD

# Celular: controles táctiles (game/touch.py). Medidas en px de la pantalla lógica (1280x720).
TOUCH_STICK_RADIUS = 90  # cuánto se aleja la perilla de la base; más lejos, la base la sigue
TOUCH_STICK_DEADZONE = 14  # px de arrastre que no mueven: el dedo apoyado no camina solo
TOUCH_KNOB_RADIUS = 36
TOUCH_SKILL_RADIUS = 54  # botones de habilidad, abajo a la derecha
TOUCH_SKILL_MARGIN = 100  # del borde al centro del botón principal
TOUCH_SKILL_SPREAD = 150  # del botón principal a los demás, en arco
TOUCH_PAUSE_SIZE = 64
TOUCH_PAUSE_TOP = 70  # debajo del nivel de jugador y el reloj
TOUCH_TUTORIAL_SKIP_SIZE = (220, 56)  # botón "Saltear tutorial", abajo a la izquierda
TOUCH_TUTORIAL_SKIP_MARGIN = 24
TOUCH_MOUSE_GRACE = 0.8  # s después de un toque en que se ignoran los clics del navegador
GAME_OVER_TAP_GRACE = 1.0  # s de "Caíste" antes de que tocar siga la partida
STARTUP_INPUT_GRACE = 0.6  # s al abrir en que se ignoran toques y clics (el de pygbag)
PORTRAIT_CHECK_EVERY = 0.5  # s entre consultas de la orientación del celular
SHOP_BACK_BUTTON = (220, 50)  # botón "Volver" de la tienda (ancho, alto)
