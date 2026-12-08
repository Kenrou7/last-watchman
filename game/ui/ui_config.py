"""Configuración de la interfaz: menús, tienda, HUD y controles táctiles.

Medidas en px de la pantalla lógica (1280x720).
"""

UPGRADE_CARD_W = 300
UPGRADE_CARD_H = 180
UPGRADE_CARD_GAP = 40

# Jefe
BOSS_BAR_W = 600
BOSS_BAR_H = 16

# Nivel de juego (barra arriba al centro del HUD)
LEVEL_BAR_W = 180
LEVEL_BAR_H = 6

# Tienda de mejoras permanentes (definiciones en game/progression/shop_defs.py)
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
SKILL_ICON = 44  # px del ícono de cada habilidad en el HUD

# Celular: controles táctiles (game/ui/touch.py). Medidas en px de la pantalla lógica (1280x720).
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
SHOP_BACK_BUTTON = (220, 50)  # botón "Volver" de la tienda (ancho, alto)
