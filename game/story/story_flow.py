"""Historia en `GameState`: páginas del libro, faroles, libro de guardia y final.

Las recompensas salen de game/story/chronicle.py. Sin dibujado.
"""

from game.core.state_base import StateBase
from game.story.chronicle import lanterns_lit, rewards_for
from game.story.intro import FINALE, Intro
from game.ui.menu import Screen, Selection


class StoryMixin(StateBase):
    def _next_story(self) -> None:
        """Después de la animación de victoria: las páginas del libro y, al final, el final.

        A diferencia de las recompensas (pendientes en la pausa), la historia se muestra sola.
        """
        if self.chronicle.animating or not self.in_play:
            return
        self.chronicle.next_page()
        self._next_finale()

    def _grant_story(self, boss_level: int) -> None:
        """Página (queda en el libro aunque no se llegue a leer), bendición y final."""
        rewards = rewards_for(boss_level)
        self.chronicle.on_boss(rewards)
        if rewards.page and boss_level not in self.profile.book:
            self.profile.book = tuple(sorted((*self.profile.book, boss_level)))
        if rewards.blessing:
            self.blessings.queue()
        if rewards.finale:
            self.profile.completed = True

    @property
    def lanterns(self) -> int:
        """Grandes faroles encendidos en la partida (por el último jefe vencido)."""
        cp = self.profile.checkpoint
        return 0 if cp is None else lanterns_lit(cp.boss_level)

    @property
    def reading(self) -> bool:
        """Una página del libro en pantalla: el juego espera."""
        return self.chronicle.reading

    def close_page(self) -> None:
        self.chronicle.close_page()

    def _next_finale(self) -> None:
        if self.chronicle.take_finale():
            self.screen = Screen.FINALE
            self.finale = Intro(FINALE)

    def skip_finale(self) -> None:
        self.finale.skip()
        self._update_finale(0.0)

    def advance_finale(self) -> None:
        self.finale.advance()
        self._update_finale(0.0)

    def _update_finale(self, dt: float) -> None:
        """Al terminar el final, la partida sigue: modo infinito."""
        self.finale.tick(dt)
        if self.finale.finished:
            self.screen = Screen.PLAYING

    def open_book(self) -> None:
        if self.profile.book:
            self.screen = Screen.BOOK
            self.book = Selection(list(self.profile.book))
