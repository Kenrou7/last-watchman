# last-watchman (The Last Watchman)

Survivors-like en Python con Pygame, publicado en Cloudflare Pages con pygbag. Lo desarrolla un agente con Kanbot en modo `train`.

- Board: `The Last Watchman` · https://trello.com/b/ca3F2HHW
- Configuración del agente: `.agent/config.toml`.
- Ramas: `main` es producción (https://last-watchman.pages.dev), `dev` es el tren, donde Dani prueba (https://dev.last-watchman.pages.dev), y `next` recibe lo nuevo mientras el tren está frenado. Cada carta va en `card/NN-slug` con PR a la rama base que indica el despachador; con el CI en verde lo mergea el agente.
- A producción sale una vez por semana (jueves) con el PR de release `dev` → `main`, que el despachador mergea con el CI en verde (`approval = "auto"`) cuando Dani movió a To deploy todas las cartas del tren. Excepciones: cartas `HOTFIX` y `kanbot release --force`, que corre solo Dani.

Las reglas del modo `train` de Kanbot te las inyecta el despachador en el system prompt.

---

## Particularidades de este proyecto

- **Dependencias entre cartas:** las cartas de To do tienen una línea `**Depende de:** NN, NN`. Una dependencia está cumplida si esa carta está en To test, Testing, To deploy o Done (su código ya está en `dev`), o en Esperando tren si tu base es `next`.
- **Comentarios viejos:** hasta la migración al kit, el agente comentaba desde la cuenta de Dani firmando con `🤖`. Esos comentarios son del agente, no de Dani.
- **Trello:** solo por `kanbot trello`. `wip/t.py` y el MCP de Trello ya no se usan: publicarían con la cuenta de Dani.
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

## Estructura del código

**Nada suelto en la raíz de `game/`, archivos chicos con una responsabilidad, features nuevas por registro.** El mapa de paquetes y cómo registrar una feature está en `docs/arquitectura.md`.

- Cada módulo va en el paquete de su dominio (`core/`, `entities/`, `combat/`, `bosses/`, `skills/`, `progression/`, `world/`, `story/`, `audio/`, `sim/`, `render/`, `ui/`). Balance en el `*_defs.py` del dominio y constantes en su `*_config.py`.
- Una opción de menú, una pantalla, una capa o un cartel nuevo es **un archivo nuevo** en `ui/menus/`, `ui/scenes/`, `render/scenes/` o `render/layers/`, no un `if` en un archivo central.
- `GameState` se arma por partes en cada dominio: no sumar lógica a `core/state.py`.
- `tests/test_structure.py` falla si aparece un `.py` en la raíz de `game/` o un módulo de más de 300 líneas (límites en `pyproject.toml`): ahí se parte por responsabilidad.
