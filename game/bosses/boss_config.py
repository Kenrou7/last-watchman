"""Configuración del indicador de dónde está el jefe (marker.py, game/render/boss.py)."""

# Indicador de dónde está el jefe (game/bosses/marker.py, game/render/boss.py)
BOSS_MARKER_MARGIN = 28  # px del borde de la pantalla donde se pega la flecha
BOSS_MARKER_TOP = 120  # px desde arriba: la flecha no se mete debajo del HUD
BOSS_MARKER_SIZE = 13  # px de largo (desde el centro) de la flecha
BOSS_MARKER_ANGLES = 32  # rotaciones pre-renderizadas de la flecha
BOSS_MARKER_FADE = 1500  # px fuera de la pantalla en los que la flecha llega a su mínimo
BOSS_MARKER_ALPHA_MIN = 70  # opacidad de la flecha con el jefe lejos
BOSS_MARKER_ALPHA_MAX = 210  # opacidad con el jefe a punto de entrar en la pantalla
BOSS_GLOW_ALPHA = 170  # opacidad del aura con el jefe en plena niebla
