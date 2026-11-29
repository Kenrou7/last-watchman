# RPG Survival

[![Test & deploy](https://github.com/Kenrou7/rpg-survival-game/actions/workflows/deploy.yml/badge.svg)](https://github.com/Kenrou7/rpg-survival-game/actions/workflows/deploy.yml)

**Jugar:** https://kenrou7.github.io/rpg-survival-game/

Survivors-like en Python con [pygame-ce](https://pyga.me/), jugable en el navegador gracias a [pygbag](https://pygame-web.github.io/).

## Requisitos

Python 3.11+ (probado con 3.13).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # juego + ruff y mypy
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

`pygbag.ini` excluye del build web todo lo que no es del juego (`.venv`, `tests`, `scripts`, etc.).

## Deploy

Cada push a `main` corre `pytest` y los chequeos de calidad (`ruff check`, `ruff format --check`, `mypy`) y, si pasan, buildea con pygbag y publica `build/web` en GitHub Pages (`.github/workflows/deploy.yml`). En otras ramas y PRs solo corren tests y chequeos.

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
