"""Configuración del combate: armas, proyectiles y feedback de daño al jugador."""

# Feedback de daño al jugador (game/combat/hurt.py, game/audio/sfx.py)
HURT_RISE = 0.04  # s que tarda en entrar la viñeta roja
HURT_FADE = 0.35  # s que tarda en desvanecerse
HURT_MIN_ALPHA = 120  # opacidad máxima del golpe con la vida llena (0-255)
HURT_MAX_ALPHA = 235  # con la vida casi vacía
HURT_SOUND_VOLUME = 0.8  # relativo al volumen general del perfil
HURT_SOUND_DURATION = 0.22  # s
HURT_SOUND_PITCH = (130.0, 48.0)  # Hz al principio y al final del golpe (cae: grave)

# Armas (las definiciones están en game/combat/weapon_defs.py)
STARTING_WEAPON = "magic_bolt"
MAX_PROJECTILES = 200
MAX_ENEMY_PROJECTILES = 120  # proyectiles enemigos vivos (game/entities/enemy_attacks.py)
