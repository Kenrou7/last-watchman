"""Configuración de la progresión: experiencia y mejoras al subir de nivel."""

# Experiencia
XP_BASE = 5  # XP para pasar de nivel 1 a 2
XP_EXPONENT = 1.2  # XP para pasar del nivel n al n+1 = round(XP_BASE * n ** XP_EXPONENT)

# Mejoras al subir de nivel (definiciones en game/progression/upgrade_defs.py)
UPGRADE_CHOICES = 3
