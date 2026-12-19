"""Textos de la pantalla "Guardado" (game/ui/scenes/save_code.py), por idioma.

Aparte de es.py y en.py para que cada archivo quede chico: cada uno los suma a
sus `STRINGS` y se validan con el resto. `save_code.status.*` son los avisos de
`SaveTransferView.status` (game/core/save_transfer_view.py).
"""

STRINGS_ES: dict[str, str] = {
    "menu.save_code": "Guardado",
    "save_code.title": "Guardado",
    "save_code.explain": "Sirve para pasar tu progreso a otro navegador o computadora.",
    "save_code.explain2": "Importar reemplaza el progreso de este navegador.",
    "save_code.export": "Exportar",
    "save_code.import": "Importar",
    "save_code.back": "Volver",
    "save_code.code_label": "Tu código (ya está copiado):",
    "save_code.copy_prompt": "Copiá este código y guardalo en un lugar seguro:",
    "save_code.paste_prompt": "Pegá acá tu código de guardado:",
    "save_code.status.exported": "Código copiado. En el otro navegador: Guardado, Importar.",
    "save_code.status.imported": "Guardado importado.",
    "save_code.status.invalid": "El código no es válido. No se cambió nada.",
    "save_code.status.cancelled": "No se importó nada.",
    "save_code.hint": "Esc: volver al menú",
    "save_code.hint.touch": "Tocá un botón para elegir",
}

STRINGS_EN: dict[str, str] = {
    "menu.save_code": "Save data",
    "save_code.title": "Save data",
    "save_code.explain": "Use it to move your progress to another browser or computer.",
    "save_code.explain2": "Import replaces the progress in this browser.",
    "save_code.export": "Export",
    "save_code.import": "Import",
    "save_code.back": "Back",
    "save_code.code_label": "Your code (already copied):",
    "save_code.copy_prompt": "Copy this code and keep it somewhere safe:",
    "save_code.paste_prompt": "Paste your save code here:",
    "save_code.status.exported": "Code copied. In the other browser: Save data, Import.",
    "save_code.status.imported": "Save imported.",
    "save_code.status.invalid": "That code is not valid. Nothing was changed.",
    "save_code.status.cancelled": "Nothing was imported.",
    "save_code.hint": "Esc: back to the menu",
    "save_code.hint.touch": "Tap a button to choose",
}
