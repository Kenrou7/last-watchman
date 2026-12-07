"""Capas y carteles de la partida: cada módulo registra los suyos en game/render/registries.py.

Orden de capas: suelo → obstáculos → charcos de fuego → enemigos → luz (oscurece lo
lejano) → marcador del jefe → botín, chispas, jugador, efectos de habilidades y
ataques enemigos, que van después de la luz para verse siempre (docs/estetica.md) →
viñeta de daño → HUD → avisos.
"""
