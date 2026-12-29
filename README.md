# The Last Watchman · El último sereno

[![Test & deploy](https://github.com/Kenrou7/last-watchman/actions/workflows/deploy.yml/badge.svg)](https://github.com/Kenrou7/last-watchman/actions/workflows/deploy.yml)

**Jugar:** https://last-watchman.pages.dev (Cloudflare Pages)

Survivors-like en Python con [pygame-ce](https://pyga.me/), jugable en el navegador gracias a [pygbag](https://github.com/pygame-web/pygbag). En español e inglés: los textos están en `game/i18n/` (`es.py`, `en.py`) y se validan al arrancar (si a un idioma le falta o le sobra una clave, falla).

Un sereno de época recorre una necrópolis en ruinas; la luz de su farol es lo único que lo protege de los muertos que salen de la niebla. Todo se dibuja de forma procedural (sin assets externos); la guía de estilo está en [`docs/estetica.md`](docs/estetica.md).

| Menú | Partida |
|------|---------|
| ![Menú de inicio](docs/menu.png) | ![Partida con HUD](docs/gameplay.png) |

## Progresión

Hay tres niveles distintos:

- **Nivel de juego** (arriba al centro, con su barra): qué tan adentro de la necrópolis estás. Sube al matar la cuota de enemigos del nivel: 7 kills en los niveles 1 a 10, 14 en el 11 a 20, y así (+7 cada 10 niveles). Cada nivel trae una cantidad fija de enemigos (la cuota más un margen); al completarlo mueren los que quedan, el botín vuela hacia el jugador y aparece el cartel "Nivel N" antes del siguiente. Define qué enemigos salen (arqueros desde el 3, lobos desde el 6, gólems desde el 8), cada cuánto y qué tan fuertes son (vida, daño y velocidad, con tope). Los niveles múltiplos de 10 son de jefe: no se pasan hasta matarlo.
- **Nivel de jugador** (arriba a la derecha, barra de XP): sube juntando almas y da a elegir mejoras.
- **Nivel de cada mejora**: cuántas veces se eligió.

Los valores están en `game/world/wave_defs.py`. El timer es solo una estadística.

## Habilidades

Además del disparo automático, el sereno tiene **un espacio por habilidad**, cada uno con su tecla (`Q`, `W`, `E`; `R` para una cuarta). Cada una apunta sola; el jugador decide cuándo usarla y después recarga. Los íconos van arriba a la izquierda, debajo de la vida: muestran la tecla, los segundos de recarga que faltan y el nivel de la habilidad.

- **Bobina de descarga** (8 s): rayo al enemigo más cercano que salta en cadena a hasta 4 enemigos; los daña y los aturde 1,5 s (no se mueven ni atacan).
- **Mortero de aceite** (12 s): frasco en parábola a la zona con más enemigos entre 250 y 600 px; no choca en vuelo, explota en área y deja un charco de fuego 4 s.
- **Campana del sereno** (10 s): onda alrededor del jugador que empuja a los enemigos y hace poco daño. Sirve para salir de un rodeo.

Toda partida arranca con la **bobina**. Las otras se consiguen al **vencer un jefe**: se elige 1 de 2 entre una habilidad nueva o subir de nivel una que ya se tiene.

**Niveles de habilidad:** cada 5 niveles de jugador aparece la pantalla "Subí una habilidad" y se elige cuál sube (si coincide con una mejora de nivel, van una después de la otra). Cada nivel suma daño (un % del daño base) y una mejora propia: la bobina salta a un enemigo más, el mortero gana radio de explosión y de fuego, la campana gana empuje y radio. Sin tope. Los valores están en `game/skills/skill_defs.py`; los efectos, en `game/skills/effects.py`. El jefe recibe el daño pero no se aturde ni se empuja.

Una partida guardada de antes de las habilidades, al continuar, muestra una sola pantalla de bienvenida: "El sereno recuerda sus batallas". Recibe una habilidad por jefe vencido (contados desde el punto de guardado) hasta llenar los espacios; los jefes que sobran y las subidas que le tocaban por su nivel de jugador se vuelven niveles de habilidad.

### Consumibles y cofres

Además de las habilidades, el sereno junta **consumibles**: objetos de un solo uso que se acumulan hasta un máximo y se gastan cuando hace falta. Son cuatro: **Bengala** (quema y ralentiza a los enemigos en un radio grande alrededor del jugador; el jefe recibe el daño pero no se ralentiza), **Agua bendita** (deja un charco que daña con el tiempo a los enemigos que lo pisan), **Frasco de aceite** (granada de mano: explota al instante sobre el enemigo más cercano a la vista; sin objetivo no se gasta) y **Tónico** (cura una parte de la vida; con la vida llena no se gasta). El HUD los muestra debajo de las habilidades, cada uno con su cantidad y el seleccionado resaltado. `Espacio` usa el seleccionado y `Tab` cambia al siguiente.

Se consiguen de tres formas: un **drop raro** de los enemigos comunes, uno **más común** de los élites (los que tienen afijos) y los **cofres**. Un cofre aparece cada tanto en un lugar del mapa lejos del jugador y fuera de los muros (hay un tope de cofres a la vez); una flecha en el borde de la pantalla apunta al más cercano que no se ve. Se abre al tocarlo y da consumibles, monedas o, con baja probabilidad, una habilidad (se elige desde la pausa, como la del jefe). Con el máximo de un tipo, el drop queda en el piso y no frena a los demás. El inventario es de la partida: empieza vacío cada vez.

Los máximos, los efectos, las probabilidades de drop y lo que da cada cofre son datos validados al cargar: `game/items/consumable_defs.py` y `game/items/chest_defs.py` (constantes en `game/items/items_config.py`). El bot hábil toma un tónico con poca vida y usa bengala, agua bendita o aceite cuando lo rodean muchos enemigos.

## Controles

- **Menú:** clic o flechas + Enter (Continuar, Jugar, Tienda, Novedades y los submenús **Historia ›** —prólogo y libro de guardia— y **Opciones ›** —idioma, volumen de la música, repetir tutorial, guardado y métricas—; `Esc` o Volver salen de un submenú), `T` abre la tienda y `L` cambia el idioma (se guarda; la primera vez se toma el del navegador o el del sistema).
- **Partida:** flechas para moverse; las armas disparan solas. `Q`, `W` y `E` usan las habilidades (cuando terminan de recargar). `Espacio` usa el consumible seleccionado y `Tab` cambia de consumible. `P` o `Esc` pausa (en el navegador, `Esc` además sale de pantalla completa: `P` pausa sin salir). La partida se pausa sola al salir de pantalla completa, cambiar de pestaña, hacer clic fuera del juego (o del iframe) o, en desktop, al perder el foco o minimizar la ventana; al volver sigue en pausa (`game/ui/auto_pause.py`). Desde la pausa: **Mejoras (N)**, **Tienda**, volumen y volver al menú (guardando las monedas juntadas).
- **Mejoras pendientes:** subir de nivel, vencer un jefe y la subida de habilidad no cortan la partida: quedan pendientes (el HUD muestra `+N` junto a las monedas) y se eligen desde la pausa, de a una, con clic, `1`/`2`/`3` o flechas + Enter. `Esc` vuelve a la pausa sin perder las que faltan. Se conservan al caer, al reiniciar y al guardar y continuar otro día (van en el progreso guardado).
- **Caíste:** las monedas se depositan y, después de `RESTART_DELAY` segundos (`game/core/config.py`), la partida sigue sola desde el último punto de guardado, como **Continuar**. Durante la cuenta, `Esc` va al menú, `R` o Enter sigue ya y `T` abre la tienda.
- **Tutorial:** la primera vez que pasa cada cosa (empezar, un enemigo cerca, la primera gema, subir de nivel, la primera moneda) aparece un cartel que la señala y frena la partida. Enter o Espacio siguen; los que piden algo ("Poné pausa con P o Esc") siguen solos al hacerlo. `S` saltea todo el tutorial. Lo visto se guarda en el perfil y **Repetir tutorial** de Opciones lo vuelve a mostrar desde el principio. Los pasos están en `game/tutorial/tutorial_defs.py`.
- **Guardado:** el progreso vive en el navegador (`localStorage`, clave `rpg-survival-game:save:v1`; en desktop, `save.json`), así que no pasa solo de un navegador o dominio a otro. Para llevarlo: **Menú → Opciones → Guardado → Exportar** copia un código (`LW1:...`, el guardado comprimido) y lo muestra en pantalla; si el navegador no deja copiar —dentro del iframe de itch.io, por ejemplo— abre un cuadro con el código ya seleccionado para copiarlo a mano. En el otro navegador: **Menú → Opciones → Guardado → Importar** y pegar el código (en desktop se lee del portapapeles). Importar **reemplaza** el guardado de ese navegador; un código inválido no cambia nada. Código en `game/core/save_code.py`, `game/core/clipboard.py` y `game/core/save_transfer.py`. Los guardados de la clave vieja (`survivor_save_v1`) se mueven solos a la nueva al abrir.
- **Tienda:** clic, `1`-`4` o flechas + Enter para comprar; `T` o `Esc` vuelve al menú. Abierta desde la pausa, primero deposita las monedas juntadas en la partida, lo comprado se nota ya en la partida actual y al salir se vuelve a la pausa.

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
| Build web + servidor local | `pygbag --template web/last-watchman.tmpl .` → abrir http://localhost:8000 |
| Solo build web (sin servidor) | `pygbag --template web/last-watchman.tmpl --build .` → queda en `build/web/` |
| Costo de dibujado (300 enemigos) | `python scripts/bench_render.py` (`--full` mide también la lógica) |
| Smoke test en navegador | `python scripts/web_smoke.py` (buildea, abre Chromium headless y falla si el juego no arranca; `--no-build` usa el `build/web` existente, `--screenshot x.png` guarda una captura, `--url <url>` prueba el juego ya publicado, `--iframe` lo prueba dentro de un iframe como en itch.io) |

`pygbag.ini` excluye del build web todo lo que no es del juego (`.venv`, `tests`, `scripts`, `web`, etc.).

### Plantilla web

El `index.html` sale de una plantilla propia, `web/last-watchman.tmpl` (se pasa con `--template`: CI, el smoke test y el comando `build` de `.agent/config.toml` ya lo hacen; `tests/test_web_template.py` falla si alguno deja de usarla). Es la `default.tmpl` de pygbag 0.9.3 (la versión del CDN que usamos; el primer commit de la carta 70 es la copia sin cambios) con estos cambios, marcados con `last-watchman` en comentarios:

- **Canvas en 16:9 sin deformarse:** pygbag le pone al canvas un tamaño inline que no respeta la proporción (en itch quedaba cuadrado); el CSS lo pisa con `!important` para que entre entero en la ventana o el iframe, centrado, con barras del color de fondo. Se recalcula solo al redimensionar o pasar a pantalla completa (es CSS).
- **Fondo `NIGHT`** de `game/render/palette.py` en vez de gris/celeste.
- **Cartel de carga y de "tocá para empezar"** centrado por CSS (el original lo medía antes de cambiar el texto y quedaba corrido), con los colores de la interfaz (`PANEL`, `TEXT`, borde `ACCENT`) y en el idioma del navegador (español si empieza con `es`, si no inglés). Lleva `data-state="loading"` o `"ready"`, que es lo que espera el smoke test.

Si se actualiza pygbag, hay que partir de la `default.tmpl` nueva y repetir esos cambios.

## Deploy

Cada push corre `pytest`, los chequeos de calidad (`ruff check`, `ruff format --check`, `mypy`) y el smoke test web: buildea con pygbag, abre el juego en Chromium headless y falla si aparece un `Traceback` en la terminal de pygbag, el canvas queda en 1x1 o en pantalla no se ve en 16:9 (la ventana es de 1280×800 para que un canvas estirado se note) (la captura queda como artefacto del job). Si todo pasa, cada push a cualquier rama publica ese mismo `build/web` en **Cloudflare Pages** (job `deploy-cloudflare` de `.github/workflows/deploy.yml`) y corre el smoke test contra la URL publicada: `main` va a producción (https://last-watchman.pages.dev) y las demás ramas a un preview en `https://<rama>.last-watchman.pages.dev`. Las URLs quedan en el resumen del run de Actions. Necesita los secrets `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID`. Los PRs no se publican.

El smoke test necesita internet: el `index.html` de pygbag baja su runtime de un CDN.

### itch.io

El job `deploy-itch` (mismo workflow) publica en itch.io con [butler](https://itch.io/docs/butler/) el `build/web` que ya probó `web-smoke`. Corre **solo en `main`** (en push), después de `lint`, `test` y `web-smoke`, y sube al canal `html5` con la versión `<sha corto>`. No sube el `*.tar.gz` de pygbag: en `*.itch.zone` el `index.html` usa el `.apk`.

Configuración en el repo (Settings → Secrets and variables → Actions):

- Secret `BUTLER_API_KEY`: la clave de https://itch.io/user/settings/api-keys.
- Variables `ITCH_USER` (tu usuario de itch.io) e `ITCH_GAME` (el slug del juego, el de `https://<usuario>.itch.io/<juego>`).

Si falta alguna, el job no falla: deja un warning que dice cuál y se saltea el deploy.

Ajustes de la página del juego en itch.io (se hacen una vez a mano): *Kind of project* = HTML (el canal `html5` queda como "se juega en el navegador"), *Viewport dimensions* = 1280 × 720 (el tamaño del juego), activar *Fullscreen button* y *Mobile friendly*.

Dentro de itch el juego corre en un iframe: el foco del teclado y el portapapeles se comportan distinto que en Pages. Para probarlo en local, `scripts/itch_iframe.html` imita ese embed (iframe de 960×540 con `allow="autoplay; fullscreen; clipboard-write"`):

```bash
pygbag --template web/last-watchman.tmpl --build .
python scripts/web_smoke.py --no-build --iframe --screenshot web-smoke-iframe.png
```

El script copia la página junto a `build/web/index.html`, la abre, hace clic en el centro del iframe para darle foco, juega el mismo flujo de teclas y la borra al terminar (CI lo corre después del smoke normal). A mano: copiar `scripts/itch_iframe.html` a `build/web/`, servirlo (`python -m http.server -d build/web`) y abrir `/itch_iframe.html`.

La configuración de ruff, mypy y pytest está en `pyproject.toml`.

## Métricas anónimas

El juego puede enviar datos anónimos de las partidas para saber hasta dónde llega la gente, dónde muere y dónde abandona. **Solo con permiso:** la primera vez que se abre el menú pregunta "¿Nos ayudás a mejorar el juego enviando datos anónimos de tus partidas (nivel, muertes, tiempo)? Sí / No" (con "No" elegido de entrada; Esc es no responder). Sin respuesta o con "No" no se envía nada.

Qué se mide (los eventos y sus campos están en `game/telemetry/event_defs.py`):

| Evento | Campos |
|--------|--------|
| `run_started` | nivel de juego donde empieza y niveles de la tienda permanente |
| `level_reached` | nivel de juego alcanzado y tiempo de la partida (s) |
| `boss_result` | nivel, categoría del jefe y si lo venció o murió |
| `run_ended` | causa (`contact`, `projectile`, `boss:zone`, `boss:beam`, `affix:explosive` o `abandon`), nivel de juego, tiempo, nivel del jugador y monedas juntadas |
| `shop_purchase` | mejora, su nivel nuevo y si se compró en plena partida |

Es anónimo: cada navegador genera un id aleatorio (guardado en su `localStorage`), sin datos personales, sin cookies y sin perfiles de persona. Los eventos se juntan en lotes y se mandan sin bloquear el juego; si falla el envío (o hay un bloqueador de anuncios) se descartan sin avisar y el juego sigue igual.

Solo se envía desde **producción** (`last-watchman.pages.dev`) e **itch.io** (`*.itch.zone`), nunca desde desktop, local ni previews (`game/core/hosts.py`; la misma regla apaga el modo debug). Sin clave tampoco se envía.

**Desactivar:** menú de inicio → Opciones → "Enviar datos anónimos: Sí/No" (cambia en el momento y se guarda; al poner "No" se descarta lo que estaba por enviarse). O no responder nunca / elegir "No".

**Configuración (dueño del juego):** crear un proyecto en [PostHog](https://posthog.com) y cargar su *Project API Key* (pública) como variable de repo `POSTHOG_KEY` (Settings → Secrets and variables → Actions → Variables). El CI la escribe en `game/telemetry/posthog_key.txt` (ignorado por git) antes de buildear. Un proyecto de la región EU necesita `POSTHOG_HOST = "https://eu.i.posthog.com"` en `game/telemetry/telemetry_config.py`.

Texto sugerido para la página de itch.io:

> El juego puede enviar datos anónimos y opcionales de tus partidas (nivel, muertes, tiempo) para mejorarlo. Te lo pregunta al empezar y podés cambiarlo en el menú (Opciones).
>
> *The game can send anonymous, optional data about your runs (level, deaths, time) to help improve it. It asks you on first launch and you can change it in the menu.*

## Simulación de dificultad

Un bot juega solo, sin pantalla, para medir la dificultad de forma reproducible (semillas `0..N-1` y dt fijo: misma corrida, mismo resultado):

```bash
python scripts/simulate.py --profile habil --seeds 10
python scripts/simulate.py --profile quieto --seeds 10 --max-level 6
python scripts/simulate.py --profile habil --seeds 10 --jobs 5  # en paralelo
python scripts/simulate.py --chain --seeds 10 --jobs 5          # intentos encadenados
```

- `quieto`: no se mueve. `habil`: se aleja de los enemigos cercanos y de los bordes, y junta gemas cuando no hay peligro.
- Imprime por semilla el **nivel de juego alcanzado** (y tiempo, nivel de jugador, kills y causa de muerte), el conteo de causas de muerte y si se cumplen los objetivos (el hábil vence al primer jefe en el primer intento en una fracción de las semillas; el quieto muere pronto). La partida termina al morir, al llegar a `--max-level` (por defecto, el primer jefe + 1; con `--chain`, el jefe de `chain_level` + 1) o al tope de seguridad `--minutes`.
- **Intentos encadenados** (`--chain`, solo `habil`): al morir, el bot gasta sus monedas en la tienda (el ítem de próximo nivel más barato; empata por `shop_priority`), continúa desde el punto de guardado con su progreso y reintenta. La tabla da, por semilla, en qué intento venció a cada jefe (`-` no llegó, `✗` se cortó al pasar `--max-tries`, por defecto el doble de `chain_max_tries`), el total de intentos y el nivel alcanzado; después el conteo de causas de muerte (`contact`, `charge` = embestida, `projectile`, `boss:<patrón>`, `affix:<id>`) y los objetivos: cada jefe hasta `chain_level` en `chain_max_tries` intentos o menos, y el último en `final_min_tries` o más en la mayoría de las semillas. Es medición, no ajuste: no cambia valores de balance.
- **Verlo jugar** (solo escritorio): `python scripts/simulate.py --watch [--profile habil] [--seed N]` abre la ventana y el bot juega esa semilla (por defecto 0). Teclas: `1` `2` `4` `8` velocidad (1×, 2×, 4×, 8×: más pasos de simulación por frame, el resultado no cambia), `Espacio` pausa, `N` avanza un paso en pausa, `H` muestra/oculta el panel del bot (modo, objetivo y amenaza más cercana, con marcadores en el mundo), `R` reinicia con la misma semilla, `Esc` sale. Al terminar muestra el resumen (nivel de juego y de jugador, tiempo, kills y causa de muerte) y la última mejora elegida aparece unos segundos. La misma semilla da el mismo resultado que la corrida sin pantalla.
- Los objetivos, la prioridad de mejoras del bot y sus parámetros están en `game/sim/sim_defs.py`.
- Una corrida completa del bot hábil tarda ~1 min por semilla; en `pytest` solo corre un test corto de determinismo.

## Estructura

```
main.py          punto de entrada (loop asíncrono, requerido por pygbag)
game/
  config.py      constantes y valores de balance
  state.py       lógica pura: GameState.update(dt), testeable sin pantalla
  game_level.py  nivel de juego (cuota de kills, jefes); waves.py + wave_defs.py oleadas y escalado
  menu.py        pantallas (menú, partida, game over, tienda) y menús de opciones
  controls.py    eventos de teclado/mouse → acciones según la pantalla
  render.py      dibujado: Renderer.draw(screen, state) (+ render_hud/menus/shop/skills)
  skills.py      habilidades equipadas (Q/E) y recarga; skill_defs.py datos, skill_effects.py efectos,
                 skill_reward.py recompensa al vencer un jefe
  palette.py     todos los colores (ver docs/estetica.md)
  art_*.py       dibujos procedurales; sprites.py los cachea, scene.py calcula tiles y luz
  app.py         loop principal async
  bot.py         bots para medir la dificultad (simulation.py corre partidas, sim_defs.py objetivos)
assets/          imágenes, sonidos
docs/            capturas para este README y guía de estética (fuera del build web)
tests/           pytest (SDL_VIDEODRIVER=dummy)
```
