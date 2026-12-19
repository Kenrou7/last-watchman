"""Parte de `GameState` (game/core/state.py) para la pantalla "Guardado": exportar el
guardado como código e importar uno. Sin dibujado.

Importar solo se puede desde el menú de inicio (ahí vive la opción), nunca en plena partida.
"""

import logging

from game import i18n
from game.core import clipboard
from game.core.save import SaveData
from game.core.save_code import InvalidSaveCode, export_code, import_code
from game.core.save_transfer_view import SaveAction, SaveScreen, SaveStatus, SaveTransferView
from game.core.state_base import StateBase
from game.i18n import t

log = logging.getLogger(__name__)


class SaveTransferMixin(StateBase):
    def open_save_code(self) -> None:
        self.save_transfer = SaveTransferView()
        self.screen = SaveScreen.SAVE_CODE

    def activate_save_action(self, action: SaveAction) -> None:
        if action is SaveAction.EXPORT:
            self.export_save()
        elif action is SaveAction.IMPORT:
            self.import_save()
        else:
            self.show_menu()

    def export_save(self) -> None:
        """Copia el guardado como código (o lo muestra para copiarlo a mano) y lo muestra."""
        code = export_code(self.profile)
        clipboard.copy_text(code, t("save_code.copy_prompt"))
        self.save_transfer.code = code
        self.save_transfer.status = SaveStatus.EXPORTED

    def import_save(self) -> None:
        """Pide un código y, si es válido, reemplaza el guardado; si no, no toca nada."""
        view = self.save_transfer
        text = clipboard.ask_text(t("save_code.paste_prompt"))
        if text is None:
            view.status = SaveStatus.CANCELLED
            return
        try:
            data = import_code(text)
        except InvalidSaveCode as e:
            log.warning("Código de guardado inválido: %s", e)
            view.status = SaveStatus.INVALID
            return
        self._replace_profile(data)
        view.code = None  # el código mostrado era del guardado anterior
        view.status = SaveStatus.IMPORTED

    def _replace_profile(self, data: SaveData) -> None:
        self.profile = data
        self.store.save(self.profile)
        # Lo que se armó a partir del perfil viejo: tutorial e idioma. Las monedas, la
        # tienda y el volumen se leen del perfil en cada uso, y el menú se rearma al volver.
        self.tutorial.load(self.profile.tutorial)
        if self.profile.language is not None:
            i18n.set_language(self.profile.language)
