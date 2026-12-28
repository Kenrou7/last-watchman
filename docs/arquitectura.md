# Arquitectura de `game/`

Regla: **nada suelto en la raíz de `game/`, archivos chicos con una responsabilidad,
features nuevas por registro.** `tests/test_structure.py` lo verifica (límites en
`pyproject.toml`, `[tool.last-watchman.structure]`): en la raíz solo va `__init__.py`
(el punto de entrada es `main.py`, fuera del paquete) y ningún módulo pasa de 300 líneas.

## Paquetes

| Paquete | Qué va |
|---------|--------|
| `core/` | Loop (`app.py`), `GameState` (`state.py` + `state_base.py`), sistemas por frame, preferencias, configuración general, cámara, geometría de la flecha de borde (`edge_marker.py`, compartida por el jefe y los cofres), guardado (`save.py`, `storage.py`, `save_migrations.py`), código de guardado para pasar el progreso entre navegadores (`save_code.py` puro, `clipboard.py` adaptador de portapapeles/diálogo del navegador, `save_transfer.py` + `save_transfer_view.py` la parte de `GameState`), debug y registros (`registry.py`) |
| `entities/` | Jugador, enemigos (movimiento, ataques), élites, botín y recogibles, con sus `*_defs.py` |
| `combat/` | Armas y proyectiles, impactos, daño al jugador |
| `bosses/` | Definición (`boss_defs.py`, `boss_types.py`, `look_defs.py`), generación, patrones, aspecto, pelea y marcador |
| `skills/` | Habilidades activas: espacios, efectos, recompensas |
| `items/` | Consumibles y cofres: definiciones (`consumable_defs.py`, `chest_defs.py`), inventario, efectos, drops, cofres, flecha al cofre (`chest_marker.py`, puro) y su parte de la partida (`items_flow.py`) |
| `progression/` | Experiencia, mejoras, bendiciones, tienda, punto de guardado y ofertas pendientes |
| `world/` | Obstáculos, navegación, oleadas, horda, niveles de juego y corte de nivel |
| `story/` | Intro, final, recompensas de historia y libro |
| `tutorial/` | Tutorial para jugadores nuevos: pasos (`tutorial_defs.py`), qué cartel se ve (`tutorial.py`) y su parte de la partida (`tutorial_flow.py`) |
| `audio/` | Música, efectos y volumen |
| `sim/` | Bots y simulación de partidas |
| `render/` | Todo lo que dibuja; `render/art/` es el arte procedural, `render/scenes/` y `render/layers/` se registran solos |
| `ui/` | Menús, layout, teclado, mouse y táctil; `ui/menus/` y `ui/scenes/` se registran solos |
| `telemetry/` | Métricas anónimas con permiso del jugador: eventos (`event_defs.py`), cola por lotes (`telemetry.py`, pura), adaptador de PostHog (`posthog.py`), pantalla de permiso (`consent_view.py`) y su parte de la partida (`telemetry_flow.py`) |
| `news/` | Novedades para los jugadores: qué cambió en cada salida (`news.json` validado en `news_defs.py`), agrupado (`news_groups.py`), líneas para mostrar (`news_lines.py`, puro) y su parte de la partida (`news_flow.py` + `news_view.py`) |
| `i18n/` | Textos visibles por idioma |

Datos de balance: en el `*_defs.py` del dominio, validados al cargar. Constantes de
configuración: en el `*_config.py` del dominio (`core/config.py` solo lo general).

## `GameState`

`core/state.py` crea la partida y ordena cada frame. El resto son partes (mixins) en el
paquete de su dominio: `ui/screen_flow.py`, `progression/offers.py`,
`progression/run_progress.py`, `story/story_flow.py`, `world/horde_flow.py`,
`core/systems.py`, `items/items_flow.py`, `core/preferences.py`, `core/save_transfer.py`, `news/news_flow.py`, `ui/submenu_flow.py`, `tutorial/tutorial_flow.py` y `telemetry/telemetry_flow.py`. Los campos compartidos y lo que una parte usa
de otra se declaran en `core/state_base.py`.

Algo nuevo en la partida: una parte nueva en su paquete (o un método en la parte que
corresponde), no más código en `state.py`.

## Registros

Un `Registry` (`core/registry.py`) con paquete importa todos los módulos de ese paquete
la primera vez que se lee: cada módulo se registra al importarse. Para sumar algo se
agrega un archivo, sin editar uno central.

| Para sumar… | Archivo nuevo en | Se registra en |
|-------------|------------------|----------------|
| Una opción de menú (inicio, Historia, Opciones, pausa, confirmación) | `ui/menus/` | `MAIN_MENU` / `STORY_MENU` / `OPTIONS_MENU` / `PAUSE_MENU` / `CONFIRM_MENU` (`ui/menu_items.py`): texto, acción, orden, cuándo se ve y, si corresponde, la marca de "nuevo" |
| Un submenú del menú de inicio | `ui/menus/` | Un `Menu(nombre, title_key)` nuevo en `ui/menu_items.py` y, en el menú de inicio, `submenu_item(clave, orden, menú)` (`ui/submenus.py`); la pantalla (`ui/submenu_flow.py`, entrada, dibujado y "Volver") ya es la misma para todos |
| La entrada de una pantalla | `ui/scenes/` | `SCENE_INPUT` (`ui/scene_input.py`) |
| El dibujado de una pantalla | `render/scenes/` | `SCENE_DRAW` (`render/registries.py`) |
| Una capa de la partida | `render/layers/` | `PLAY_LAYERS`: `Layer(order, draw)`, de abajo hacia arriba |
| Un cartel sobre la partida | `render/layers/` | `PLAY_OVERLAYS`: `Overlay(order, active, draw)`; se dibuja el primero activo |

Una pantalla nueva puede usar su propio `Enum` como clave (no hace falta tocar `Screen`);
`tests/test_registries.py` tiene ejemplos de cada caso. La pantalla "Guardado" es el ejemplo
real: su clave es `SaveScreen` (`core/save_transfer_view.py`), su entrada está en
`ui/scenes/save_code.py`, su dibujado en `render/scenes/save_code.py` y su opción de menú en
`ui/menus/save_code.py`. La pantalla "Novedades" es otro: `NewsScreen` (`news/news_view.py`), `ui/scenes/news.py`, `render/scenes/news.py` y la opción `ui/menus/news.py`. La pantalla del permiso de métricas es otro ejemplo: `ConsentScreen` (`telemetry/consent_view.py`), `ui/scenes/consent.py`, `render/scenes/consent.py` y la opción `ui/menus/analytics.py`.

La regla de "host de producción" (Pages e itch.io) está en `core/hosts.py` y la comparten el modo debug (no existe ahí) y las métricas (solo envían ahí).

Órdenes actuales de las capas: suelo 10, obstáculos 20, charcos 30, enemigos 40, luz 50,
marcador del jefe 60, botín 70, cofres y consumibles en el piso 75, chispas 80, jugador 90, efectos de habilidades 100,
ataques enemigos 110, subir de nivel 150, viñeta de daño 200, HUD 210, íconos de habilidades 220, consumibles 225, avisos 230, flecha al cofre 235.
Carteles: Game over 0, elección de mejoras 10, pausa 20, bienvenida 30, página del libro 40.
