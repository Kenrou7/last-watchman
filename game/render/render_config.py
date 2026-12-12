"""Configuración del dibujado: escenario y luz del farol. Colores: game/render/palette.py."""

# Estética (colores en game/render/palette.py)
GROUND_TILE = 256  # px del tile de suelo pre-renderizado
GROUND_VARIANTS = 4  # tiles distintos que se alternan para que no se note la repetición
LIGHT_RADIUS = 260  # px de luz plena alrededor del farol
LIGHT_FALLOFF = 380  # px en los que la luz se apaga hasta la niebla
HURT_VIGNETTE_INNER = 0.7  # tamaño del centro limpio, en fracción de media pantalla
GEM_BIG_EXTRA_RADIUS = 3  # px de más con que se dibujan las gemas fusionadas
TEXT_OUTLINE_W = 2  # px de contorno oscuro de los textos que van sobre el mundo o el fondo
