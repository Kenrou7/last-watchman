"""Causas de daño al jugador: de dónde vino el golpe que lo dejó como está.

Son ids estables (no textos): los usan las métricas (game/telemetry/) para saber
cómo mueren los jugadores, así que no se renombran sin tocar los datos ya enviados.
"""

CONTACT = "contact"  # un enemigo lo tocó
CHARGE = "charge"  # un enemigo o jefe lo embistió
PROJECTILE = "projectile"  # proyectil enemigo (incluye las ráfagas de los jefes)
BOSS_PREFIX = "boss:"  # + nombre del patrón del jefe ("zone", "beam")
AFFIX_PREFIX = "affix:"  # + id del afijo del élite ("explosive")


def boss_pattern(name: str) -> str:
    return BOSS_PREFIX + name


def affix(name: str) -> str:
    return AFFIX_PREFIX + name
