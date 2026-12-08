"""Configuración de la progresión: experiencia y mejoras al subir de nivel."""

# Experiencia
XP_BASE = 5  # XP para pasar de nivel 1 a 2
XP_EXPONENT = 1.2  # XP para pasar del nivel n al n+1 = round(XP_BASE * n ** XP_EXPONENT)

# Mejoras al subir de nivel (definiciones en game/progression/upgrade_defs.py)
UPGRADE_CHOICES = 3

# Feedback de subir de nivel (game/progression/level_fx.py, game/audio/sfx.py,
# game/render/level_up.py)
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
