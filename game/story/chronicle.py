"""Recompensas de historia de los jefes y su orden en pantalla. Sin dibujado.

Qué da cada jefe (acumulativo, datos en game/story/story_defs.py):

- todos hasta el final: animación de victoria y una página del libro de guardia;
- cada `lantern_every`: además se enciende un gran farol (otra animación);
- cada `blessing_every`: además una bendición del farol (game/progression/blessings.py);
- los de `heart_levels`: además una mitad del corazón; el último es el final.

Después del final la partida sigue (modo infinito): sin páginas, faroles ni
mitades; las bendiciones siguen. `Chronicle` lleva lo que falta mostrar de los
jefes vencidos: la animación (el juego sigue mientras dura), las páginas por
leer (pausan) y el final.
"""

from collections import deque
from dataclasses import dataclass

from game.story.story_defs import STORY, StoryDef, page_key


@dataclass(frozen=True)
class BossRewards:
    """Lo que da el jefe del nivel `level`, además de la recompensa de habilidad."""

    level: int
    page: bool
    lantern: bool
    blessing: bool
    heart_half: bool
    finale: bool


def rewards_for(level: int, spec: StoryDef = STORY) -> BossRewards:
    story = level <= spec.final_level  # pasado el final: modo infinito, sin historia
    return BossRewards(
        level=level,
        page=story,
        lantern=story and level % spec.lantern_every == 0,
        blessing=level % spec.blessing_every == 0,
        heart_half=level in spec.heart_levels,
        finale=level == spec.final_level,
    )


def page_text_key(level: int, spec: StoryDef = STORY) -> str:
    """El texto de la página del jefe `level`: la escrita o la manchada de niebla."""
    return page_key(level) if level in spec.written_pages else spec.blank_page


def story_pages(boss_level: int, spec: StoryDef, every: int) -> list[int]:
    """Las páginas de todos los jefes hasta `boss_level` (para guardados de antes del libro)."""
    return list(range(every, min(boss_level, spec.final_level) + 1, every))


def lanterns_lit(boss_level: int, spec: StoryDef = STORY) -> int:
    """Grandes faroles encendidos con el último jefe vencido en `boss_level` (0: ninguno)."""
    return min(boss_level, spec.final_level) // spec.lantern_every


def heart_halves(boss_level: int, spec: StoryDef = STORY) -> int:
    return sum(1 for n in spec.heart_levels if n <= boss_level)


class Chronicle:
    """Lo que queda por mostrar de los jefes vencidos en la partida."""

    def __init__(self, spec: StoryDef = STORY) -> None:
        self.spec = spec
        self.animation = 0.0  # s que quedan de la animación de victoria
        self.animation_total = 0.0
        self.lantern = 0  # gran farol de la animación en curso (0: solo victoria)
        self.pages: deque[int] = deque()  # niveles de jefe con página por leer
        self.page: int | None = None  # la página en pantalla
        self.finale_pending = False

    def on_boss(self, rewards: BossRewards) -> None:
        spec = self.spec
        if rewards.lantern:
            self.lantern = lanterns_lit(rewards.level, spec)
            self.animation = self.animation_total = spec.lantern_time
        else:
            self.lantern = 0
            self.animation = self.animation_total = spec.victory_time
        if rewards.page:
            self.pages.append(rewards.level)
        self.finale_pending = self.finale_pending or rewards.finale

    @property
    def animating(self) -> bool:
        return self.animation > 0

    @property
    def progress(self) -> float:
        """0..1 de la animación en curso (1 sin animación)."""
        if self.animation_total <= 0:
            return 1.0
        return 1.0 - self.animation / self.animation_total

    def tick(self, dt: float) -> None:
        self.animation = max(0.0, self.animation - dt)

    @property
    def reading(self) -> bool:
        return self.page is not None

    def next_page(self) -> None:
        if self.page is None and self.pages:
            self.page = self.pages.popleft()

    def close_page(self) -> None:
        self.page = None

    @property
    def page_key(self) -> str:
        if self.page is None:
            raise RuntimeError("No hay página en pantalla")
        return page_text_key(self.page, self.spec)

    @property
    def page_halves(self) -> int:
        """Mitades del corazón juntadas si la página es de una Divinidad; 0 si no."""
        page = self.page
        return heart_halves(page, self.spec) if page in self.spec.heart_levels else 0

    def take_finale(self) -> bool:
        """True una sola vez, cuando ya no queda ninguna página por leer."""
        if not self.finale_pending or self.reading or self.pages:
            return False
        self.finale_pending = False
        return True
