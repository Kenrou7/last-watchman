# RPG survival game

Survivors-like en Python con Pygame, publicado en GitHub Pages con pygbag. Lo desarrolla un agente con claude-agent-kit en modo `dev`.

- Board: `RPG survival game` · https://trello.com/b/ca3F2HHW/rpg-survival-game
- Configuración del agente: `.agent/config.toml`.
- Juego publicado: cada push a `main` publica en GitHub Pages (carta 02).

@~/.claude/skills/agent-kit/rules/dev.md

---

## Particularidades de este proyecto

- **Dependencias entre cartas:** las cartas de To do tienen una línea `**Depende de:** NN, NN`. Una dependencia está cumplida si esa carta está en To test, Testing o Done.
- **Comentarios viejos:** hasta la migración al kit, el agente comentaba desde la cuenta de Dani firmando con `🤖`. Esos comentarios son del agente, no de Dani.
- **`wip/` viejo:** hay archivos de estado de cartas ya cerradas (marcados `CERRADA`) y temporales de antes de que se pudiera borrar. Si la carta de un archivo ya está en To test, Testing o Done, borralo. `wip/t.py` ya no se usa: Trello va por `agent-kit trello`.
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
