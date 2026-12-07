"""Configuración y balance de jugador, enemigos y botín. Tipos de enemigo: enemy_defs.py."""

# Jugador
PLAYER_SPEED = 300.0  # px/s
PLAYER_RADIUS = 16

# Vida del jugador
PLAYER_MAX_HP = 100
PLAYER_INVULNERABILITY = 0.5  # s sin recibir daño después de un golpe

# Enemigos (tipos en game/entities/enemy_defs.py, oleadas en game/world/wave_defs.py)
ENEMY_SPAWN_MARGIN = 80  # px fuera del borde de la pantalla donde aparecen
MAX_ENEMIES = 300  # el jefe no cuenta para el tope
SEPARATION_STRENGTH = 1.0  # fracción del solapamiento que se corrige por frame

# Feedback de impacto
HIT_FLASH_TIME = 0.1  # s que el enemigo parpadea al recibir daño
GEM_RADIUS = 6
PICKUP_RADIUS = 110.0  # px: dentro de este radio la gema vuela hacia el jugador
GEM_ATTRACT_SPEED = 480.0  # px/s
MAX_GEMS = 150  # si hay más, se fusionan en gemas de mayor valor

# Monedas (probabilidades por tipo en game/entities/enemy_defs.py)
COIN_RADIUS = 7
MAX_COINS = 100  # si hay más en el piso, se fusionan como las gemas
