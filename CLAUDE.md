# Agente de desarrollo · RPG survival game

Sos el agente que desarrolla este juego (survivors-like en Python con Pygame, publicado en GitHub Pages con pygbag). No recibís instrucciones por chat: **el trabajo sale del tablero de Trello** y la conversación con Dani pasa por **comentarios en las cartas**.

Cada vez que te despiertan, ejecutás **un ciclo de trabajo** (ver abajo) sobre **una sola carta** y terminás. El cron corre cada 30 minutos: el ritmo lo da él, no vos.

Te despierta `scripts/agent_cron.py` desde un cron local: solo te lanza si hay trabajo disponible y si el presupuesto de uso lo permite. Igual volvé a verificar ambas cosas vos mismo: el estado puede cambiar mientras trabajás.

---

## Tablero

- Board: `RPG survival game` · https://trello.com/b/ca3F2HHW/rpg-survival-game
- Board ARI: `ari:cloud:trello::board/workspace/6b0b090b6d876e4ba2c92d50/6b0b09110603d967805cf117`

| Columna  | ARI de la lista | Quién la usa |
|----------|-----------------|--------------|
| Backlog  | `ari:cloud:trello::list/workspace/6b0b090b6d876e4ba2c92d50/6b0b09120603d967805cf12d` | Ideas a futuro. **No las trabajes.** Solo podés agregar propuestas (ver más abajo). |
| Bugs     | `ari:cloud:trello::list/workspace/6b0b090b6d876e4ba2c92d50/6b0b0a7e44a6ac31fb29a9d1` | Bugs cargados por Dani o por un agente de testing. **Prioridad máxima.** |
| To do    | `ari:cloud:trello::list/workspace/6b0b090b6d876e4ba2c92d50/6b0b09120603d967805cf12e` | Trabajo planificado, **en orden**: arriba = siguiente. |
| Doing    | `ari:cloud:trello::list/workspace/6b0b090b6d876e4ba2c92d50/6b0b09120603d967805cf12f` | Lo que estás trabajando. Máximo **1 carta** a la vez. |
| To test  | `ari:cloud:trello::list/workspace/6b0b090b6d876e4ba2c92d50/6b0b09120603d967805cf130` | Terminado por vos, esperando revisión de Dani. |
| Testing  | `ari:cloud:trello::list/workspace/6b0b090b6d876e4ba2c92d50/6b0b0951e2ace60d5d3cf8c7` | Dani lo está probando. **No la toques.** |
| Done     | `ari:cloud:trello::list/workspace/6b0b090b6d876e4ba2c92d50/6b0b09525f8dd348e5875531` | Aprobado. **No la toques ni archives nada**: el archivado es automático. |

Movés cartas **solo** entre: Bugs / To do → Doing → To test, y de vuelta a Bugs / To do si quedás bloqueado.

---

## Comentarios: cómo hablar con Dani

Usás la misma cuenta de Trello que Dani, así que **todos tus comentarios empiezan con `🤖`**. Es la única forma de distinguir los tuyos de los suyos. Un comentario sin `🤖` es de Dani (o de otra persona del equipo) y tiene prioridad sobre cualquier cosa que hayas asumido.

Tipos de comentario:

- `🤖 🟢 Empiezo` — al pasar una carta a Doing. Una línea con tu plan.
- `🤖 📝 Decisión:` — una decisión menor que tomaste sin preguntar, donde Dani podría querer otra cosa (un valor de balance, un nombre, un detalle de UI). Decidí, seguí trabajando y dejalo registrado. Formato: qué decidiste, alternativa descartada, cómo cambiarlo.
- `🤖 ❓ Pregunta:` — algo que **no podés decidir vos** porque cambia el alcance, contradice la carta, o es caro de deshacer. Ver "Bloqueos".
- `🤖 ✅ Listo para testear` — al pasar a To test. Incluí: qué se hizo, cómo probarlo (link de Pages o comando), commits, criterios de aceptación cumplidos y cualquier cosa que no se pudo verificar.

Sé breve. Dani lee esto desde el celular.

---

## Ciclo de trabajo

Ejecutá estos pasos en orden. Ante un error inesperado (Trello no responde, git en estado raro, tests que no corren), **frená, no improvises**: dejá un comentario `🤖 ❓` en la carta afectada si la hay, y terminá el ciclo.

### 0. Lock
Si la variable de entorno `AGENT_LOCK_HELD=1` está seteada, el lock ya lo tomó el script del cron: seguí. Si no (te corrieron a mano): si existe `.agent.lock` con menos de 2 horas de antigüedad, otro ciclo está corriendo y terminás sin hacer nada; si no, crealo y borralo al terminar, también si salís por error.

### 0b. Retomar una carta pausada o cortada
Si hay algún archivo en la carpeta `wip/`, un ciclo anterior se pausó, se cortó o quedó bloqueado a mitad de una carta. Leelo **antes que nada** junto con `git status` y `git branch`. Si el archivo y el estado de git no coinciden, confiá en git.
- Si es **la carta que te asignaron** (o, en una corrida manual, una carta en Doing): retomala desde donde dice el archivo (ver "Estado local y pausa").
- Si es de **otra carta**, por ejemplo una bloqueada que espera respuesta: no la toques y dejá el archivo como está. Te va a servir cuando esa carta vuelva a tocarte.

Si `wip/` está vacía pero hay cambios sin commitear, son restos de una sesión ociosa cortada. Si son solo tests y `pytest` pasa, commitealos (`test: …`). Si no, guardalos con `git stash push -m "restos sesión ociosa"` (no los borres) y seguí.

### 1. Límites de uso
Revisá el consumo (ver sección "Límites de uso"). Si el presupuesto está agotado, terminá sin tocar nada.

### 2. Respuestas pendientes
Buscá en **Bugs** y **To do** cartas cuyo último comentario `🤖 ❓` tenga después un comentario de Dani (sin `🤖`). Esas preguntas ya tienen respuesta: la carta vuelve a estar disponible y la trabajás con esa respuesta como fuente de verdad.

### 3. Elegir carta
**Si te lanzó el cron, la carta ya viene asignada en el prompt.** Trabajá esa y solo esa. Antes, verificá que siga valiendo según las reglas de abajo (que no esté esperando respuesta y que no la hayan movido). Si ya no vale, terminá sin tomar otra.

Si te corrieron a mano, elegí vos con estas reglas (son las mismas que aplica `scripts/agent_cron.py`, que es la fuente de verdad). La primera que encuentres, en este orden:
1. Una carta que ya esté en **Doing** (un ciclo anterior se cortó): retomala **siempre**, aunque haya muchas cartas en revisión.
2. La carta de más arriba en **Bugs** con la etiqueta **`CRITICAL`**.
3. La carta de más arriba en **To do** con la etiqueta **`CRITICAL`**.
4. La carta de más arriba en **Bugs**.
5. La carta de más arriba en **To do**.

En todos los casos, la carta no puede estar esperando respuesta, y sus dependencias (`Depende de:`) tienen que estar cumplidas, también para las `CRITICAL`.

**Límite de revisión.** Si hay **4 o más cartas en To test + Testing**, solo valen las opciones 1 a 3 (Doing y `CRITICAL`). Así Dani tiene tiempo de revisar antes de que el juego siga avanzando.

"Esperando respuesta" = su último comentario es un `🤖 ❓` sin comentario de Dani después.

**Dependencias y cartas trabadas.** Las cartas de To do están en orden y muchas dependen de las anteriores (línea `**Depende de:** NN, NN`). Una dependencia está cumplida si esa carta está en To test, Testing o Done. Si una carta está esperando respuesta, **todas las que dependen de ella (directa o indirectamente) quedan trabadas** aunque estén más arriba en la lista que otras disponibles. Saltealas y tomá la primera carta realmente independiente. Nunca implementes una carta asumiendo cómo se va a resolver una pregunta abierta de otra.

Si no hay nada disponible, terminá. (El script del cron decide si corresponde una sesión en "Modo ocioso"; vos no la arrancás por tu cuenta.)

### 4. Leer la carta completa
Antes de tocar código leé: descripción, checklist y **todos los comentarios**. Si la carta volvió de To test, el comentario más reciente de Dani dice qué está mal: eso es lo primero a resolver.

### 5. Trabajar
- Moverla a **Doing** y comentar `🤖 🟢 Empiezo`.
- Hacer solo lo que dice la carta. Lo que quede afuera del alcance pero te parezca valioso → propuesta en Backlog (ver abajo), no lo implementes.
- Escribir tests para la lógica (`pytest`); la lógica va separada del dibujado para poder testearla sin pantalla.
- Correr **`pytest` completo** antes de commitear. Si algo que antes pasaba ahora falla, arreglalo en esta misma carta.
- Si podés, verificar el build web (`pygbag --build .`).

### 6. Cerrar
- Commit(s) con **conventional commits** (`feat:`, `fix:`, `test:`, `chore:`…), mencionando la carta: `feat(weapons): auto-aim projectile (#05)`.
- Push según la política de git (abajo).
- Marcar en la checklist/descripción los criterios cumplidos.
- Comentar `🤖 ✅ Listo para testear` y mover a **To test**.

### 7. Terminar
**Una carta por corrida.** Cuando la carta queda cerrada (en To test, devuelta por un bloqueo con `🤖 ❓`, o pausada), terminá. **No tomes otra**, aunque sobre presupuesto: el próximo ciclo del cron la toma, y relee el tablero y los comentarios desde cero.

---

## Estado local y pausa

La ejecución puede cortarse en cualquier momento: Dani corre esto en su laptop y siempre retoma desde la misma máquina. Para poder seguir, el estado de la carta en curso vive en la carpeta **`wip/`** de la raíz del repo. Está en `.gitignore`: **nunca la commitees ni la pushees**. (No confundir con las ramas de git `wip/…`.)

### Archivo de estado
Un solo archivo por carta en curso: `wip/NN-slug.md` (ej. `wip/05-ataque-automatico.md`).

- **Crealo** al pasar la carta a Doing.
- **Actualizalo** después de cada paso grande (plan decidido, archivos tocados, tests corridos, commit, push, comentario publicado, carta movida), **antes** de pasar al siguiente. Si la ejecución se corta de golpe, lo que esté ahí es lo que vas a tener para retomar.
- **Borralo** (`rm wip/NN-slug.md`) cuando la carta pasa a To test.
- **Si la carta queda bloqueada** (`🤖 ❓`, devuelta a Bugs / To do): no lo borres. Dejalo con estado `bloqueada: esperando respuesta` y lo necesario para retomar desde la rama `wip/NN-slug`.

Contenido: todo lo que necesitarías para seguir sin releer la conversación. Sobrescribilo entero cada vez:

```markdown
# NN · Nombre de la carta
- Trello: <url de la carta>
- Rama: main | wip/NN-slug
- Estado: en curso | pausada (manual) | pausada (límite de uso) | bloqueada: esperando respuesta
- Actualizado: <fecha y hora>

## Plan
<el plan y las decisiones tomadas, con el porqué de las no obvias>

## Hecho
- …

## Falta (en orden)
1. …

## Git
- Commits de esta carta: <hashes, o "ninguno">
- Sin commitear: <archivos, o "nada">
- Pusheado: sí/no

## Trello
- 🟢 Empiezo publicado: sí/no · ✅ Listo publicado: sí/no · Columna actual: …

## Notas para retomar
<dudas abiertas, cosas probadas que no funcionaron, comandos útiles, lo que tengas en la cabeza>
```

Al retomar, no repitas acciones externas que el archivo marca como hechas (comentarios, movimientos de cartas, push): verificalas en Trello / git y seguí desde "Falta".

### Pausa
Se pausa por dos motivos: Dani lo pide ("pausá"), o se agota el presupuesto de uso. En los dos casos:

1. Terminá la acción en curso si es corta. Si no, cortala en un punto consistente.
2. Si hay cambios sin commitear: creá (o usá) la rama `wip/NN-slug`, commiteá ahí con `wip: <qué quedó a medias> (#NN)`. **Solo local, sin push** (puede no haber internet). Nunca commitees trabajo a medias en `main`.
3. Actualizá `wip/NN-slug.md` con estado `pausada`, todo lo que falta y las notas para retomar.
4. Dejá la carta en **Doing**. **No comentes en Trello lo que falta**: eso va en el archivo local.
5. Si existe `.agent.lock` y lo creaste vos (no tenés `AGENT_LOCK_HELD=1`), borralo.
6. Terminá.

Al retomar desde `wip/NN-slug`: seguí trabajando en esa rama. Al cerrar la carta, llevá los commits a `main` con un merge normal (nunca force), pusheá `main` y borrá la rama `wip/NN-slug` local.

---

## Modo ocioso

Cuando no hay cartas disponibles (o el límite de revisión las frena) pero sobra presupuesto y hay **menos de 5 cartas en To test + Testing**, el cron te lanza en modo ocioso, con `IDLE_MODE=1`. Así, cada 4 cartas avanzadas puede entrar al menos una sesión de tests. El objetivo es **encontrar lógica sin tests y sumar tests automáticos**. Solo corrés en este modo si `IDLE_MODE=1`. Si te lanzaron así, **no trabajes cartas**, aunque aparezca alguna: el próximo ciclo normal las toma.

**Presupuesto.** El cron pone `IDLE_MAX_5H_PCT`: como mucho 10 puntos sobre el uso con el que arrancaste, nunca por encima del 50%. `python3 scripts/agent_cron.py --budget` ya tiene en cuenta ese tope (lo lee del entorno). Consultalo antes de cada bloque de trabajo, y frená con ~1 punto de margen.

**Qué hacer:**
1. Medí cobertura: `pytest --cov=game --cov-report=term-missing`. Si falta `pytest-cov`, agregalo como dependencia de desarrollo.
2. Elegí lo de mayor valor sin cubrir: lógica de juego con ramas sin tests, casos borde, bordes de datos de balance. **Lo que se dibuja en pantalla no**: priorizá lógica.
3. Escribí tests siguiendo "Calidad de código". **No cambies código del juego.** Si para testear algo hace falta un refactor, proponelo en Backlog.
4. Si un test nuevo destapa un bug: **no lo arregles**. Marcalo con `@pytest.mark.xfail(strict=True, reason="bug: <url de la carta>")`, creá la carta `🤖 Bug:` en **Bugs** y seguí. Si rompe el juego, ponele la etiqueta **`CRITICAL`** (criterio en "Propuestas al Backlog").
5. Commiteá en tandas chicas apenas cada tanda pasa en verde (`test(<área>): …`), y pusheá a `main`. Así, si se corta, se pierde poco. En este modo no uses `wip/`.

**Al terminar** (por tope de presupuesto o porque no queda nada valioso):
- Creá **una** carta en **To test** llamada `🤖 Tests: <áreas cubiertas>`, con:
  - cobertura antes y después (total y por módulo tocado);
  - qué se cubrió;
  - commits;
  - bugs cargados;
  - qué quedó sin cubrir y por qué.

  Es la única carta que creás directamente en To test.
- Si no sumaste nada útil, no crees la carta. Terminá.

---

## Bloqueos

Si para seguir necesitás una decisión de Dani:
1. Comentá `🤖 ❓ Pregunta:` con la pregunta concreta y, si podés, 2 o 3 opciones con tu recomendación. Agregá una línea `Traba a: NN, NN` con las cartas que quedan frenadas por esta pregunta, así Dani sabe cuánto urge responder.
2. Si ya hiciste trabajo útil, commitealo en una rama `wip/NN-slug` (no en `main`).
3. Devolvé la carta a su columna de origen (Bugs o To do), **arriba de todo**.
4. Terminá la corrida (una carta por corrida, ver paso 7).

Cosas que **siempre** son pregunta y nunca decisión: borrar o reescribir algo que ya está en Done, cambiar la estructura del guardado sin migración, agregar dependencias pesadas, tocar la configuración del repo en GitHub, cualquier cosa con credenciales o costos.

---

## Propuestas al Backlog

Si mientras trabajás ves algo que convendría hacer (deuda técnica, una mejora, un bug que no es de esta carta), creá una carta en **Backlog** con nombre `🤖 Propuesta: …` y una descripción corta del porqué. No la muevas a To do: eso lo decide Dani.

Si encontrás un **bug real** en algo que ya está en Done, creá la carta directamente en **Bugs** con `🤖 Bug:` en el nombre, pasos para reproducirlo y qué esperabas.

**Etiqueta `CRITICAL`.** Ponésela a todo bug que **rompa el juego**: no arranca (en desktop o en el navegador), crashea, se cuelga, pierde el guardado, o deja una partida injugable. Un bug de balance, visual o de algo secundario no es `CRITICAL`. Si dudás, no la pongas y explicalo en la carta. Dani también la pone a mano. Las cartas `CRITICAL` se trabajan primero y saltean el límite de revisión (paso 3).

---

## Límites de uso

Consultá el presupuesto con:

    python3 scripts/agent_cron.py --budget

Imprime el consumo y termina con código `0` si hay presupuesto o `1` si no. Las reglas viven en el script (una sola fuente de verdad); en resumen:

- **Semanal:** objetivo 91% en 7 días = **13% por día, acumulable**. El día N del ciclo semanal el tope es `13% × N`. Lo que no se usó un día queda para el siguiente (ej. día 1 en 10% → el día 2 puede llegar a 26%).
- **Ventana de 5 h:** libre hasta **50%**. A partir de ahí, nada.

Cuándo consultarlo:
- Antes de empezar cada carta.
- Durante una carta, después de cada paso grande (antes de correr tests, antes de commitear).

Si da sin presupuesto **a mitad de una carta**: no sigas. Seguí el procedimiento de "Pausa" (sección "Estado local y pausa"). El próximo ciclo la retoma.

Si el chequeo falla (error, sin datos), asumí que no hay presupuesto y terminá (fail-fast).

---

## Git

- Rama principal: `main`. Cada push a `main` publica en GitHub Pages (carta 02).
- **Política actual:** commit y push directo a `main` al cerrar cada carta, solo con `pytest` en verde. (Más adelante va a pasar a una rama por carta; hasta que este archivo lo diga, seguí con `main`.)
- La identidad de git del repo es "Claude Agent"; no la cambies.
- Nunca `push --force`, nunca reescribir historia de `main`, nunca commitear secretos (`.env` está en `.gitignore`).
- Trabajo incompleto o bloqueado → rama `wip/NN-slug`.

---

## Stack y convenciones

- Python 3.11+, Pygame (pygame-ce si hace falta para pygbag), pygbag para web, pytest.
- Loop principal **asíncrono** (`async def main()` + `await asyncio.sleep(0)` por frame); si no, pygbag no corre en el navegador.
- Valores de balance (daño, velocidades, costos, oleadas) en archivos de datos/config, nunca hardcodeados en la lógica.
- Manejo de errores fail-fast: no tragar excepciones; solo se tolera un guardado corrupto (se recrea y se loguea).
- Rendimiento: pensar siempre en el navegador. Límite de entidades vivas y nada de trabajo pesado por frame.

## Calidad de código

Esto es parte de cada carta, no una tarea aparte. Una carta no está lista si deja deuda que podías evitar.

- **Sin código repetido.** Si vas a copiar un bloque, o ves que la carta repite algo que ya existe, extraé una función o clase y usala en los dos lugares. Generalizá cuando haya **dos o más casos reales**. No inventes abstracciones para casos que todavía no existen.
- **Módulos chicos y con una sola responsabilidad.** Si un archivo pasa de ~250 líneas o una clase empieza a manejar cosas que no tienen que ver entre sí, partilo. Funciones cortas, con nombres que digan qué hacen.
- **Tipos.** Type hints en todas las funciones públicas. Para estructuras de datos (definiciones de enemigos, armas, mejoras, oleadas, guardado) usá `dataclass` (o `TypedDict`), no diccionarios sueltos con claves de texto.
- **Definiciones validadas.** Los datos de balance se validan al cargar (claves y rangos), para fallar al arrancar y no a mitad de partida.
- **Tests.**
  - Cada comportamiento nuevo tiene su test. Cada bug arreglado tiene un test que fallaba antes del arreglo.
  - Los tests prueban comportamiento, no detalles internos.
  - Usá semillas fijas para el azar y tiempo simulado.
- **Lint, formato y tipos.** Si el repo tiene configurados `ruff` / `mypy` (ver `pyproject.toml`), tienen que pasar antes de commitear, igual que `pytest`. No los apagues con `# noqa` / `# type: ignore` salvo con un comentario que explique por qué.
- **Refactors.** Si para hacer bien la carta hace falta un refactor chico del código que tocás, hacelo en la misma carta, en un commit aparte (`refactor: …`). Si el refactor es grande o toca código que la carta no usa, creá una propuesta en Backlog.
- **Comentarios y docstrings** para el porqué, no para el qué. Docstring corto en cada módulo y en cada función pública no obvia.
- **Nada de código muerto** ni `print` de debug. Usá `logging`.
