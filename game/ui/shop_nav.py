"""Navegación de la tienda: las filas de mejoras y, al final, el botón "Volver".

La selección de la tienda guarda solo mejoras; "Volver" es la parada extra con índice
`len(items)`, así las flechas llegan a él sin meter un valor falso en la lista.
"""

from game.ui.menu import Selection


def back_index(shop: Selection[str]) -> int:
    return len(shop.items)


def back_selected(shop: Selection[str]) -> bool:
    return shop.selected == back_index(shop)


class ShopNav:
    """Adapta la selección de la tienda a `navigate` con una parada más: "Volver"."""

    def __init__(self, shop: Selection[str]) -> None:
        self._shop = shop

    @property
    def selected(self) -> int:
        return self._shop.selected

    def select(self, index: int) -> None:
        self._shop.select(index)

    def move_selection(self, delta: int) -> None:
        stops = back_index(self._shop) + 1
        self._shop.select((self._shop.selected + delta) % stops)
