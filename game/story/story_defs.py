"""Recompensas de historia de los jefes (datos). Canon en docs/historia.md.

Cada jefe (uno cada `wave_defs.BOSS_EVERY` niveles) deja una página del libro de
guardia; cada `lantern_every` se enciende además un gran farol; cada
`blessing_every`, una bendición del farol; y los de `heart_levels` (las dos
Divinidades) dejan una mitad del corazón de la necrópolis. El último de
`heart_levels` es el final: después la partida sigue (modo infinito) sin más
páginas, faroles ni mitades; las bendiciones siguen.

Las páginas escritas son las claves `book.page.<nivel>` de game/i18n; los jefes
sin página escrita dan `blank_page`.
"""

from dataclasses import dataclass

from game.core.validation import require, require_positive
from game.i18n import require_formats, require_keys
from game.world import wave_defs


@dataclass(frozen=True)
class StoryDef:
    lantern_every: int  # niveles de jefe que encienden un gran farol
    blessing_every: int  # niveles de jefe que dan a elegir una bendición
    heart_levels: tuple[int, ...]  # niveles que dan una mitad del corazón; el último es el final
    written_pages: tuple[int, ...]  # niveles de jefe con página escrita (`book.page.<nivel>`)
    blank_page: str  # clave del texto de una página sin escribir
    victory_time: float  # s de la animación de victoria (la niebla se abre)
    lantern_time: float  # s de la animación del gran farol

    def __post_init__(self) -> None:
        owner = "historia"
        every = wave_defs.BOSS_EVERY
        require_positive(
            owner,
            lantern_every=self.lantern_every,
            blessing_every=self.blessing_every,
            victory_time=self.victory_time,
            lantern_time=self.lantern_time,
        )
        require(
            self.victory_time >= wave_defs.LEVEL_BREAK.duration,
            owner,
            "victory_time tiene que durar al menos el corte de nivel",
        )
        require(bool(self.heart_levels), owner, "heart_levels no puede estar vacío")
        require(
            list(self.heart_levels) == sorted(set(self.heart_levels)), owner, "heart_levels: orden"
        )
        levels = (self.lantern_every, self.blessing_every, *self.heart_levels, *self.written_pages)
        require(all(n % every == 0 for n in levels), owner, f"niveles no múltiplos de {every}")
        require(
            all(0 < n <= self.final_level for n in self.written_pages),
            owner,
            "written_pages fuera de 1..final",
        )
        require_keys(owner, (self.blank_page, *(page_key(n) for n in self.written_pages)))
        require_formats("story.lantern", lit=1, total=self.lantern_count)
        require_formats("book.heart", halves=1, total=len(self.heart_levels))

    @property
    def final_level(self) -> int:
        """El jefe del final: al vencerlo vuelve el alba."""
        return self.heart_levels[-1]

    @property
    def lantern_count(self) -> int:
        """Grandes faroles de la historia (los que se encienden hasta el final)."""
        return self.final_level // self.lantern_every


def page_key(level: int) -> str:
    return f"book.page.{level}"


STORY = StoryDef(
    lantern_every=50,
    blessing_every=100,
    heart_levels=(500, 1000),
    written_pages=tuple(range(10, 101, 10)),
    blank_page="book.blank",
    victory_time=1.6,  # >= corte de nivel: la página sale con el nivel limpio
    lantern_time=2.8,
)
