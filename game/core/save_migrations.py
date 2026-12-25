"""Migraciones del guardado: cada versión vieja se lleva a la siguiente al cargar.

Sumar un campo al guardado es subir `SAVE_VERSION` y agregar acá la migración
desde la anterior (CLAUDE.md: nunca cambiar el formato sin migración).
"""

import logging
from collections.abc import Callable
from typing import Any

from game.progression.progress import bosses_defeated
from game.skills.slots import recalled_skills
from game.story.chronicle import story_pages
from game.story.story_defs import STORY
from game.world.wave_defs import BOSS_EVERY

log = logging.getLogger(__name__)

SAVE_VERSION = 10


class CorruptSave(ValueError):
    """El texto guardado no es un guardado válido."""


def _migrate_v1(raw: dict[str, Any]) -> dict[str, Any]:
    """v1 → v2: suma punto de guardado y progreso, todavía vacíos."""
    return {**raw, "version": 2, "checkpoint": None, "progress": None}


def _migrate_v2(raw: dict[str, Any]) -> dict[str, Any]:
    """v2 → v3: suma el volumen de la música, con los valores por defecto."""
    return {**raw, "version": 3, "audio": None}


def _migrate_v3(raw: dict[str, Any]) -> dict[str, Any]:
    """v3 → v4: el progreso suma habilidades, con su nivel.

    Un progreso sin habilidades viene de antes de que existieran: recibe las que
    le tocan por los jefes vencidos y su nivel (game/skills/slots.py → recalled_skills)
    y queda pendiente la pantalla de bienvenida.
    """
    progress = raw.get("progress")
    if isinstance(progress, dict):
        progress = {**progress, **_skills_v4(progress, raw.get("checkpoint"))}
    return {**raw, "version": 4, "progress": progress}


def _skills_v4(progress: dict[str, Any], checkpoint: object) -> dict[str, Any]:
    """Habilidades recordadas: los jefes salen del punto de guardado, sin datos nuevos."""
    boss_level = checkpoint.get("boss_level") if isinstance(checkpoint, dict) else None
    bosses = bosses_defeated(boss_level if isinstance(boss_level, int) else 0)
    level = progress.get("player_level", 1)
    level = level if isinstance(level, int) else 1
    return {
        "skills": recalled_skills(bosses, level),
        "skill_rewards": 0,
        "skill_level_ups": 0,
        "welcome_bosses": bosses,
    }


def _migrate_v4(raw: dict[str, Any]) -> dict[str, Any]:
    """v4 → v5: suma el idioma, sin elegir (se detecta del navegador o sistema)."""
    return {**raw, "version": 5, "language": None}


def _migrate_v5(raw: dict[str, Any]) -> dict[str, Any]:
    """v5 → v6: suma si ya se vio la intro. Nadie la vio todavía: les aparece una vez."""
    return {**raw, "version": 6, "intro_seen": False}


def _migrate_v6(raw: dict[str, Any]) -> dict[str, Any]:
    """v6 → v7: suma la historia de los jefes.

    Los jefes ya vencidos dejan sus páginas en el libro y sus bendiciones por
    elegir (se ofrecen al continuar); el récord es el nivel donde se continúa.
    """
    checkpoint = raw.get("checkpoint")
    boss_level = checkpoint.get("boss_level") if isinstance(checkpoint, dict) else None
    boss_level = boss_level if isinstance(boss_level, int) and boss_level > 0 else 0
    progress = raw.get("progress")
    if isinstance(progress, dict):
        progress = {
            **progress,
            "blessings": [],
            "blessing_choices": boss_level // STORY.blessing_every,
        }
    return {
        **raw,
        "version": 7,
        "progress": progress,
        "book": story_pages(boss_level, STORY, BOSS_EVERY),
        "best_level": boss_level + 1,
        "completed": False,
    }


def _migrate_v7(raw: dict[str, Any]) -> dict[str, Any]:
    """v7 → v8: suma el tutorial, sin ver: también los jugadores de antes lo ven (o lo saltean)."""
    return {**raw, "version": 8, "tutorial": None}


def _migrate_v8(raw: dict[str, Any]) -> dict[str, Any]:
    """v8 → v9: suma el permiso de métricas anónimas, sin responder (se les pregunta una vez)."""
    return {**raw, "version": 9, "analytics": None}


def _migrate_v9(raw: dict[str, Any]) -> dict[str, Any]:
    """v9 → v10: suma la última novedad vista, sin ver ("" es más viejo que cualquier fecha).

    Los jugadores de antes nunca abrieron las novedades: el menú les avisa una vez.
    """
    return {**raw, "version": 10, "news_seen": ""}


# versión de origen → función que la lleva a la siguiente
MIGRATIONS: dict[int, Callable[[dict[str, Any]], dict[str, Any]]] = {
    1: _migrate_v1,
    2: _migrate_v2,
    3: _migrate_v3,
    4: _migrate_v4,
    5: _migrate_v5,
    6: _migrate_v6,
    7: _migrate_v7,
    8: _migrate_v8,
    9: _migrate_v9,
}


def migrate(raw: dict[str, Any]) -> dict[str, Any]:
    """Lleva un guardado de cualquier versión conocida a SAVE_VERSION."""
    while (version := raw.get("version")) != SAVE_VERSION:
        if version not in MIGRATIONS:
            raise CorruptSave(f"versión desconocida: {version!r}")
        log.info("Guardado v%s: se migra", version)
        raw = MIGRATIONS[version](raw)
    return raw
