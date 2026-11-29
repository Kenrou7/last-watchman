# RPG Survival

[![Test & deploy](https://github.com/Kenrou7/rpg-survival-game/actions/workflows/deploy.yml/badge.svg)](https://github.com/Kenrou7/rpg-survival-game/actions/workflows/deploy.yml)

**Jugar:** https://kenrou7.github.io/rpg-survival-game/

Survivors-like en Python con [pygame-ce](https://pyga.me/), jugable en el navegador gracias a [pygbag](https://pygame-web.github.io/).

## Requisitos

Python 3.11+ (probado con 3.13).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # juego + ruff, mypy y playwright
python -m playwright install chromium # solo para el smoke test web
```

## Comandos

| Qué | Comando |
|-----|---------|
| Jugar en desktop | `python main.py` |
| Tests (headless, sin ventana) | `pytest` |
| Lint | `ruff check .` (con `--fix` arregla lo automático) |
| Formato | `ruff format .` (en CI: `ruff format --check .`) |
| Tipos | `mypy` |
| Build web + servidor local | `pygbag .` → abrir http://localhost:8000 |
| Solo build web (sin servidor) | `pygbag --build .` → queda en `build/web/` |
| Smoke test en navegador | `python scripts/web_smoke.py` (buildea, abre Chromium headless y falla si el juego no arranca; `--no-build` usa el `build/web` existente, `--screenshot x.png` guarda una captura) |

`pygbag.ini` excluye del build web todo lo que no es del juego (`.venv`, `tests`, `scripts`, etc.).

## Deploy

Cada push corre `pytest`, los chequeos de calidad (`ruff check`, `ruff format --check`, `mypy`) y el smoke test web: buildea con pygbag, abre el juego en Chromium headless y falla si aparece un `Traceback` en la terminal de pygbag o el canvas queda en 1x1 (la captura queda como artefacto del job). En `main`, si todo pasa, se publica en GitHub Pages ese mismo `build/web` (`.github/workflows/deploy.yml`). En otras ramas y PRs no se publica.

El smoke test necesita internet: el `index.html` de pygbag baja su runtime de un CDN.

La configuración de ruff, mypy y pytest está en `pyproject.toml`.

## Estructura

```
main.py          punto de entrada (loop asíncrono, requerido por pygbag)
game/
  config.py      constantes y valores de balance
  state.py       lógica pura: GameState.update(dt), testeable sin pantalla
  render.py      dibujado: Renderer.draw(screen, state)
  app.py         loop principal async
assets/          imágenes, sonidos
tests/           pytest (SDL_VIDEODRIVER=dummy)
```
