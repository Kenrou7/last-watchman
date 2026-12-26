"""Configuración de la interfaz: menús, tienda, HUD y controles táctiles.

Medidas en px de la pantalla lógica (1280x720).
"""

# Tarjetas de elección (mejoras, jefe, bendiciones, habilidades): 3 = 1140 px en 1280
UPGRADE_CARD_W = 360
UPGRADE_CARD_H = 210
UPGRADE_CARD_GAP = 30
UPGRADE_CARD_PADDING = 16  # px libres a cada lado del texto (ancho útil: W - 2 * padding)
UPGRADE_CARD_DESC_LINES = 2  # líneas de la descripción: si un texto pide más, se acorta en i18n
UPGRADE_CARD_TOP = 16  # px del borde de arriba al "[N]"
UPGRADE_CARD_LINE_GAP = 10  # px entre el número, el título, la descripción y el nivel
UPGRADE_CARD_DESC_GAP = 4  # px entre las líneas de la descripción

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
SHOP_ROW_PADDING = 18  # px entre el borde de la fila y el texto

# Menú de inicio y pausa
MENU_BUTTON_W = 460  # entra "Continuar (nivel de juego N · jugador N)"
MENU_BUTTON_H = 52
MENU_BUTTON_GAP = 14
# El menú de inicio se apila desde abajo: arriba quedan el sereno y el título
MAIN_MENU_BUTTON_H = 30  # más bajos que los de la pausa
MAIN_MENU_BUTTON_GAP = 2
# Debajo de los botones, las dos líneas de ayuda (px entre centros); el margen de abajo
# del menú sale de acá, así sobra lugar arriba para el sereno con 7 botones.
MAIN_MENU_HINT_GAP = 32  # del último botón al centro de la primera ayuda
MAIN_MENU_HINT_LINE = 30  # entre las dos ayudas
MAIN_MENU_BOTTOM_AIR = 28  # de la última ayuda (centro) al borde de abajo
# Arriba de los botones (px hacia arriba desde el primero, a cada centro)
MAIN_MENU_COINS_GAP = 30
MAIN_MENU_SUBTITLE_GAP = 56
MAIN_MENU_TITLE_GAP = 106  # el sereno se apoya arriba del título
SUBMENU_TITLE_GAP = 56  # del primer botón al centro del título de un submenú (Historia, Opciones)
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

# Pausa automática (game/ui/auto_pause.py)
AUTO_PAUSE_ESC_GRACE = 0.5  # s tras una pausa automática en que Esc no la deshace
SHOP_BACK_BUTTON = (220, 50)  # botón "Volver" de la tienda (ancho, alto)

# Pantalla "Guardado": tres botones en fila arriba y, debajo, el código exportado
SAVE_BUTTON = (240, 52, 20)  # ancho, alto y separación
SAVE_BUTTONS_TOP = 190
SAVE_CODE_MAX_LINES = 10  # líneas del código en pantalla; el código entero ya está copiado
SAVE_CODE_WIDTH = 1000  # px de ancho útil del código

# Pantalla "Novedades": título arriba, la lista en el medio y "Volver" abajo
NEWS_LIST_W = 900  # ancho de la lista (el texto, sin la barra de la derecha)
NEWS_LIST_TOP = 120
NEWS_LINE_H = 28  # px por línea; con ellos entran NEWS_VISIBLE_LINES en la lista
NEWS_VISIBLE_LINES = 17
NEWS_BACK_BUTTON = (220, 46)  # botón "Volver" (ancho, alto)
NEWS_BACK_TOP = 606
NEWS_WHEEL_LINES = 3  # líneas por tick de la rueda del mouse
NEWS_SCROLLBAR_W = 6  # px de la barra que muestra cuánto falta recorrer

# Pantalla del permiso de métricas: la pregunta y, debajo, "Sí" y "No" en fila
CONSENT_BUTTON = (240, 64, 40)  # ancho, alto y separación
CONSENT_BUTTONS_TOP = 380
CONSENT_TEXT_WIDTH = 900  # px de ancho útil de la pregunta
