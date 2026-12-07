"""Guardado persistente entre partidas: monedas y mejoras permanentes.

`SaveStore` expone una interfaz única (`load()` / `save(data)`) sobre un
backend de texto: `localStorage` del navegador en pygbag, un archivo JSON en
desktop y uno en memoria para los tests. El JSON lleva `version`; los formatos
viejos se migran al cargar (`MIGRATIONS`).

Además del perfil (monedas y tienda) lleva, opcionales, el punto de guardado y
el progreso del jugador (game/progress.py), el volumen de la música
(game/audio_settings.py), el idioma elegido (game/i18n), si ya se vio la
intro (game/intro.py), la historia (game/chronicle.py): páginas del libro de
guardia ya leídas, récord de nivel y si el juego se completó, y lo visto del
tutorial (game/tutorial.py).

Un guardado corrupto es el único error que se tolera (CLAUDE.md): se loguea y
se arranca con uno nuevo, sin romper el juego. Si solo el punto de guardado o el
progreso están mal, se descarta esa parte y el perfil se conserva.
"""

import json
import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from game import config
from game.audio_settings import AudioSettings
from game.chronicle import story_pages
from game.i18n import LANGUAGES
from game.progress import Checkpoint, RunProgress, bosses_defeated
from game.skills import recalled_skills
from game.story_defs import STORY
from game.tutorial import TutorialProgress
from game.wave_defs import BOSS_EVERY

log = logging.getLogger(__name__)

SAVE_VERSION = 8


@dataclass
class SaveData:
    coins: int = 0
    shop_levels: dict[str, int] = field(default_factory=dict)
    checkpoint: Checkpoint | None = None  # último jefe vencido
    progress: RunProgress | None = None  # nivel, XP, mejoras y armas del jugador
    audio: AudioSettings = field(default_factory=AudioSettings)
    language: str | None = None  # None = todavía no eligió: el del navegador o sistema
    intro_seen: bool = False  # la intro se ve sola solo la primera vez
    book: tuple[int, ...] = ()  # niveles de jefe cuya página del libro ya se leyó
    best_level: int = 1  # récord: el nivel de juego más alto alcanzado
    completed: bool = False  # se vio el final (nivel 1000): vuelve el alba
    tutorial: TutorialProgress = field(default_factory=TutorialProgress)
    version: int = SAVE_VERSION

    def clear_run(self) -> None:
        """Partida nueva: borra punto de guardado y progreso; monedas y tienda quedan."""
        self.checkpoint = None
        self.progress = None


class CorruptSave(ValueError):
    """El texto guardado no es un guardado válido."""


class Storage(Protocol):
    """Backend de texto: devuelve None si todavía no hay nada guardado."""

    def read(self) -> str | None: ...

    def write(self, text: str) -> None: ...


class MemoryStorage:
    def __init__(self, text: str | None = None) -> None:
        self.text = text

    def read(self) -> str | None:
        return self.text

    def write(self, text: str) -> None:
        self.text = text


class FileStorage:
    def __init__(self, path: Path) -> None:
        self.path = path

    def read(self) -> str | None:
        return self.path.read_text(encoding="utf-8") if self.path.exists() else None

    def write(self, text: str) -> None:
        self.path.write_text(text, encoding="utf-8")


class LocalStorage:
    """`window.localStorage` del navegador (pygbag), con una sola clave."""

    def __init__(self, local_storage: Any, key: str) -> None:
        self.local_storage = local_storage
        self.key = key

    def read(self) -> str | None:
        value = self.local_storage.getItem(self.key)
        return None if value is None else str(value)

    def write(self, text: str) -> None:
        self.local_storage.setItem(self.key, text)


def _non_negative_int(value: object, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise CorruptSave(f"{name} debe ser un entero >= 0 (es {value!r})")
    return value


def _migrate_v1(raw: dict[str, Any]) -> dict[str, Any]:
    """v1 → v2: suma punto de guardado y progreso, todavía vacíos."""
    return {**raw, "version": 2, "checkpoint": None, "progress": None}


def _migrate_v2(raw: dict[str, Any]) -> dict[str, Any]:
    """v2 → v3: suma el volumen de la música, con los valores por defecto."""
    return {**raw, "version": 3, "audio": None}


def _migrate_v3(raw: dict[str, Any]) -> dict[str, Any]:
    """v3 → v4: el progreso suma habilidades, con su nivel.

    Un progreso sin habilidades viene de antes de que existieran: recibe las que
    le tocan por los jefes vencidos y su nivel (game/skills.py → recalled_skills)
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


# versión de origen → función que la lleva a la siguiente
MIGRATIONS: dict[int, Callable[[dict[str, Any]], dict[str, Any]]] = {
    1: _migrate_v1,
    2: _migrate_v2,
    3: _migrate_v3,
    4: _migrate_v4,
    5: _migrate_v5,
    6: _migrate_v6,
    7: _migrate_v7,
}


def migrate(raw: dict[str, Any]) -> dict[str, Any]:
    """Lleva un guardado de cualquier versión conocida a SAVE_VERSION."""
    while (version := raw.get("version")) != SAVE_VERSION:
        if version not in MIGRATIONS:
            raise CorruptSave(f"versión desconocida: {version!r}")
        log.info("Guardado v%s: se migra", version)
        raw = MIGRATIONS[version](raw)
    return raw


def _optional(raw: object, build: Callable[[dict[str, Any]], Any], name: str) -> Any:
    """Arma una parte opcional; si está corrupta se descarta (None) y se loguea."""
    if raw is None:
        return None
    try:
        if not isinstance(raw, dict):
            raise TypeError(f"no es un objeto: {raw!r}")
        return build(raw)
    except (TypeError, ValueError) as e:  # clave de más o de menos, tipo o rango inválido
        log.warning("%s corrupto (%s): se descarta, el perfil se conserva", name, e)
        return None


def _progress(raw: dict[str, Any]) -> RunProgress:
    upgrades, weapons = raw.get("upgrades", {}), raw.get("weapons")
    if not isinstance(upgrades, dict) or not isinstance(weapons, list):
        raise TypeError("upgrades tiene que ser un objeto y weapons una lista")
    skills = raw.get("skills")
    if not isinstance(skills, dict):
        raise TypeError("skills tiene que ser un objeto")
    blessings = raw.get("blessings", [])
    if not isinstance(blessings, list):
        raise TypeError("blessings tiene que ser una lista")
    return RunProgress(
        **{
            **raw,
            "upgrades": dict(upgrades),
            "weapons": tuple(weapons),
            "skills": dict(skills),
            "blessings": tuple(blessings),
        }
    )


def _language(raw: object) -> str | None:
    """Un idioma que ya no existe (o corrupto) se descarta: se vuelve a detectar."""
    if raw is None or (isinstance(raw, str) and raw in LANGUAGES):
        return raw
    log.warning("Idioma guardado desconocido (%r): se descarta", raw)
    return None


def _tutorial(raw: dict[str, Any]) -> TutorialProgress:
    seen = raw.get("seen")
    if not isinstance(seen, list):
        raise TypeError("seen tiene que ser una lista")
    return TutorialProgress(**{**raw, "seen": tuple(seen)})


def _flag(raw: object, name: str) -> bool:
    """Un booleano opcional; si está corrupto vale False (y se loguea)."""
    if isinstance(raw, bool):
        return raw
    log.warning("%s corrupto (%r): se toma como False", name, raw)
    return False


def _book(raw: object) -> tuple[int, ...]:
    """Páginas leídas: niveles de jefe. Si está corrupto se descarta (y se loguea)."""
    ok = isinstance(raw, list) and all(
        isinstance(n, int) and not isinstance(n, bool) and n > 0 and n % BOSS_EVERY == 0
        for n in raw
    )
    if ok and isinstance(raw, list):
        return tuple(sorted(set(raw)))
    log.warning("Libro de guardia corrupto (%r): se descarta", raw)
    return ()


def _best_level(raw: object) -> int:
    if isinstance(raw, int) and not isinstance(raw, bool) and raw >= 1:
        return raw
    log.warning("Récord corrupto (%r): se toma 1", raw)
    return 1


def parse(text: str) -> SaveData:
    """Texto JSON → SaveData. Falla con CorruptSave si el perfil no cierra."""
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as e:
        raise CorruptSave(f"JSON inválido: {e}") from e
    if not isinstance(raw, dict):
        raise CorruptSave("el guardado no es un objeto JSON")
    raw = migrate(raw)
    levels = raw.get("shop_levels", {})
    if not isinstance(levels, dict):
        raise CorruptSave("shop_levels no es un objeto")
    return SaveData(
        coins=_non_negative_int(raw.get("coins", 0), "coins"),
        shop_levels={str(k): _non_negative_int(v, f"shop_levels.{k}") for k, v in levels.items()},
        checkpoint=_optional(raw.get("checkpoint"), lambda d: Checkpoint(**d), "Punto de guardado"),
        progress=_optional(raw.get("progress"), _progress, "Progreso del jugador"),
        audio=_optional(raw.get("audio"), lambda d: AudioSettings(**d), "Volumen")
        or AudioSettings(),
        language=_language(raw.get("language")),
        intro_seen=_flag(raw.get("intro_seen"), "intro_seen"),
        book=_book(raw.get("book")),
        best_level=_best_level(raw.get("best_level")),
        completed=_flag(raw.get("completed"), "completed"),
        tutorial=_optional(raw.get("tutorial"), _tutorial, "Tutorial") or TutorialProgress(),
    )


def dump(data: SaveData) -> str:
    cp, pr, audio, tut = data.checkpoint, data.progress, data.audio, data.tutorial
    return json.dumps(
        {
            "version": data.version,
            "coins": data.coins,
            "shop_levels": data.shop_levels,
            "checkpoint": None if cp is None else {"boss_level": cp.boss_level},
            "audio": {"volume": audio.volume, "muted": audio.muted},
            "language": data.language,
            "intro_seen": data.intro_seen,
            "book": list(data.book),
            "best_level": data.best_level,
            "completed": data.completed,
            "tutorial": {"seen": list(tut.seen), "skipped": tut.skipped},
            "progress": None
            if pr is None
            else {
                "player_level": pr.player_level,
                "xp": pr.xp,
                "upgrades": dict(pr.upgrades),
                "weapons": list(pr.weapons),
                "pending_choices": pr.pending_choices,
                "skills": dict(pr.skills),
                "skill_rewards": pr.skill_rewards,
                "skill_level_ups": pr.skill_level_ups,
                "welcome_bosses": pr.welcome_bosses,
                "blessings": list(pr.blessings),
                "blessing_choices": pr.blessing_choices,
            },
        },
        sort_keys=True,
    )


class SaveStore:
    def __init__(self, storage: Storage) -> None:
        self.storage = storage

    def load(self) -> SaveData:
        """El guardado actual; uno nuevo si no existe o está corrupto."""
        text = self.storage.read()
        if text is None:
            log.info("No hay guardado: se crea uno nuevo")
            return SaveData()
        try:
            return parse(text)
        except CorruptSave as e:
            log.warning("Guardado corrupto (%s): se crea uno nuevo", e)
            return SaveData()

    def save(self, data: SaveData) -> None:
        self.storage.write(dump(data))


def default_store() -> SaveStore:
    """localStorage en el navegador; archivo JSON local en desktop."""
    if sys.platform == "emscripten":
        import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

        window = platform.window  # type: ignore[attr-defined]  # lo agrega pygbag
        return SaveStore(LocalStorage(window.localStorage, config.SAVE_KEY))
    return SaveStore(FileStorage(Path(config.SAVE_FILE)))
