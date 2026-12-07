# last-watchman (The Last Watchman)

Survivors-like en Python con Pygame, publicado en Cloudflare Pages con pygbag. Lo desarrolla un agente con Kanbot en modo `prod`.

- Board: `The Last Watchman` · https://trello.com/b/ca3F2HHW
- Configuración del agente: `.agent/config.toml`.
- Ramas: `main` es producción (https://last-watchman.pages.dev) y `dev` es integración (https://dev.last-watchman.pages.dev). Cada carta va en `card/NN-slug` con PR a `dev` y su preview en Cloudflare (`kanbot preview`).
- A producción sale solo con el PR de release `dev` → `main`, que el despachador mergea con el CI en verde (`approval = "auto"`). Dani aprueba cada carta al moverla a To deploy.

Las reglas del modo `prod` de Kanbot te las inyecta el despachador en el system prompt.

---

## Particularidades de este proyecto

- **Dependencias entre cartas:** las cartas de To do tienen una línea `**Depende de:** NN, NN`. Una dependencia está cumplida si esa carta está en To test, Testing o Done.
- **Comentarios viejos:** hasta la migración al kit, el agente comentaba desde la cuenta de Dani firmando con `🤖`. Esos comentarios son del agente, no de Dani.
- **Trello:** solo por `kanbot trello`. `wip/t.py` y el MCP de Trello ya no se usan: publicarían con la cuenta de Dani.
- **Modo ocioso con refactors:** en este proyecto, el modo ocioso **alterna** entre tests (como dicen las reglas del kit) y refactors que dejen el código mejor organizado o más rápido. Mirá la última carta `Tests:` o `Refactor:` del board y hacé la otra. Para los refactors, esto reemplaza el "no cambies código del proyecto" de las reglas del kit:
  - Solo después de que la carta 65 (modularización) esté en Done. Antes, hacé tests.
  - Elegí **un** tema de valor: un módulo que pasa el límite de líneas, código repetido, un archivo central que convendría reemplazar por un registro, o trabajo por frame que se puede precalcular (medilo antes y después).
  - **No toques archivos que cambian los PR abiertos de cartas** (`gh pr list --base dev`, y mirá sus archivos): el objetivo es no generar conflictos.
  - Sin cambios de comportamiento: los tests existentes pasan sin cambiar lo que verifican.
  - Rama `refactor/AAAAMMDD` desde `origin/dev`, PR contra `dev` y **una** carta `Refactor: <tema>` en `to_test` con la etiqueta `TEST`, con qué cambió, por qué y cómo comprobar que el juego sigue igual. Es el mismo circuito que las cartas `Tests:`.
- **Cobertura (modo ocioso):** `pytest --cov=game --cov-report=term-missing`. `test_update_with_max_enemies_is_fast` es sensible a la carga de la máquina y a `--cov`: deseleccionalo localmente; CI lo corre.
- **Navegador:** `python scripts/web_smoke.py` es el smoke test con Playwright.
- **Lint y tipos:** `python -m ruff check .` y `python -m mypy` (sin argumentos: usa la config de `pyproject.toml`, incluye tests/).

## Stack y convenciones

- Python 3.11+, pygame-ce, pygbag para web, pytest.
- Loop principal **asíncrono** (`async def main()` + `await asyncio.sleep(0)` por frame); si no, pygbag no corre en el navegador.
- Valores de balance (daño, velocidades, costos, oleadas) en archivos de datos/config, nunca hardcodeados en la lógica.
- Fail-fast: no tragar excepciones; solo se tolera un guardado corrupto (se recrea y se loguea).
- Rendimiento: pensar siempre en el navegador. Límite de entidades vivas y nada de trabajo pesado por frame.
- Definiciones de enemigos, armas, mejoras, oleadas y guardado con `dataclass`, validadas al cargar.
