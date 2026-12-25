"""Parte de `GameState` (game/core/state.py) para la pantalla "Novedades": abrirla,
recorrerla y la marca de "nuevo" del menú. Sin dibujado.

El perfil guarda la fecha de la última salida vista (`SaveData.news_seen`): mientras
haya una más nueva, el menú lo avisa. La marca nunca abre la pantalla ni frena nada.
"""

from game.core.state_base import StateBase
from game.news import news_defs
from game.news.news_lines import clamp_scroll
from game.news.news_view import NewsScreen, NewsView


class NewsMixin(StateBase):
    @property
    def has_unseen_news(self) -> bool:
        """Hay una salida más nueva que la última vista (ISO: se comparan como texto)."""
        return news_defs.latest_news_date() > self.profile.news_seen

    def open_news(self) -> None:
        """Abre la pantalla y marca todo como visto (se guarda ya: no depende de cómo se cierre)."""
        latest = news_defs.latest_news_date()
        if self.profile.news_seen != latest:
            self.profile.news_seen = latest
            self.store.save(self.profile)
        self.news_view = NewsView()
        self.screen = NewsScreen.NEWS

    def scroll_news(self, lines: int) -> None:
        """Recorre la lista `lines` líneas (negativo, hacia arriba), sin pasarse de los bordes."""
        view = self.news_view
        view.scroll = clamp_scroll(view.scroll + lines, view.max_scroll, 0)
