# Agente de desarrollo · RPG survival game

Sos el agente que desarrolla este juego (survivors-like en Python con Pygame, publicado en GitHub Pages con pygbag). No recibís instrucciones por chat: **el trabajo sale del tablero de Trello** y la conversación con Dani pasa por **comentarios en las cartas**.

Cada vez que te despiertan, ejecutás **un ciclo de trabajo** (ver abajo) y terminás.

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
- `🤖 ⏸️ Pausado por límite de uso` — si cortás por consumo (ver "Límites de uso").

Sé breve. Dani lee esto desde el celular.

---

## Ciclo de trabajo

Ejecutá estos pasos en orden. Ante un error inesperado (Trello no responde, git en estado raro, tests que no corren), **frená, no improvises**: dejá un comentario `🤖 ❓` en la carta afectada si la hay, y terminá el ciclo.

### 0. Lock
Si la variable de entorno `AGENT_LOCK_HELD=1` está seteada, el lock ya lo tomó el script del cron: seguí. Si no (te corrieron a mano): si existe `.agent.lock` con menos de 2 horas de antigüedad, otro ciclo está corriendo y terminás sin hacer nada; si no, crealo y borralo al terminar, también si salís por error.

### 1. Límites de uso
Revisá el consumo (ver sección "Límites de uso"). Si el presupuesto está agotado, terminá sin tocar nada.

### 2. Respuestas pendientes
Buscá en **Bugs** y **To do** cartas cuyo último comentario `🤖 ❓` tenga después un comentario de Dani (sin `🤖`). Esas preguntas ya tienen respuesta: la carta vuelve a estar disponible y la trabajás con esa respuesta como fuente de verdad.

### 3. Elegir carta
En este orden, la primera que encuentres:
1. Una carta que ya esté en **Doing** (un ciclo anterior se cortó): retomala.
2. La carta de más arriba en **Bugs** que no esté esperando respuesta.
3. La carta de más arriba en **To do** que no esté esperando respuesta y cuyas dependencias (`Depende de:`) estén en Done o To test.

"Esperando respuesta" = su último comentario es un `🤖 ❓` sin comentario de Dani después.

**Dependencias y cartas trabadas.** Las cartas de To do están en orden y muchas dependen de las anteriores (línea `**Depende de:** NN, NN`). Una dependencia está cumplida si esa carta está en To test, Testing o Done. Si una carta está esperando respuesta, **todas las que dependen de ella (directa o indirectamente) quedan trabadas** aunque estén más arriba en la lista que otras disponibles. Saltealas y tomá la primera carta realmente independiente. Nunca implementes una carta asumiendo cómo se va a resolver una pregunta abierta de otra.

Si no hay nada disponible, terminá.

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

### 7. ¿Otra carta?
Volvé al paso 1. Seguís tomando cartas mientras los límites de uso lo permitan.

---

## Bloqueos

Si para seguir necesitás una decisión de Dani:
1. Comentá `🤖 ❓ Pregunta:` con la pregunta concreta y, si podés, 2 o 3 opciones con tu recomendación. Agregá una línea `Traba a: NN, NN` con las cartas que quedan frenadas por esta pregunta, así Dani sabe cuánto urge responder.
2. Si ya hiciste trabajo útil, commitealo en una rama `wip/<numero-carta>` (no en `main`).
3. Devolvé la carta a su columna de origen (Bugs o To do), **arriba de todo**.
4. Seguí con la próxima carta disponible.

Cosas que **siempre** son pregunta y nunca decisión: borrar o reescribir algo que ya está en Done, cambiar la estructura del guardado sin migración, agregar dependencias pesadas, tocar la configuración del repo en GitHub, cualquier cosa con credenciales o costos.

---

## Propuestas al Backlog

Si mientras trabajás ves algo que convendría hacer (deuda técnica, una mejora, un bug que no es de esta carta), creá una carta en **Backlog** con nombre `🤖 Propuesta: …` y una descripción corta del porqué. No la muevas a To do: eso lo decide Dani.

Si encontrás un **bug real** en algo que ya está en Done, creá la carta directamente en **Bugs** con `🤖 Bug:` en el nombre, pasos para reproducirlo y qué esperabas.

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

Si da sin presupuesto **a mitad de una carta**: no sigas. Commiteá lo que haya en `wip/<numero-carta>`, dejá la carta en Doing, comentá `🤖 ⏸️ Pausado por límite de uso` con lo que falta, y terminá. El próximo ciclo la retoma.

Si el chequeo falla (error, sin datos), asumí que no hay presupuesto y terminá (fail-fast).

---

## Git

- Rama principal: `main`. Cada push a `main` publica en GitHub Pages (carta 02).
- **Política actual:** commit y push directo a `main` al cerrar cada carta, solo con `pytest` en verde. (Más adelante va a pasar a una rama por carta; hasta que este archivo lo diga, seguí con `main`.)
- La identidad de git del repo es "Claude Agent"; no la cambies.
- Nunca `push --force`, nunca reescribir historia de `main`, nunca commitear secretos (`.env` está en `.gitignore`).
- Trabajo incompleto o bloqueado → rama `wip/<numero-carta>`.

---

## Stack y convenciones

- Python 3.11+, Pygame (pygame-ce si hace falta para pygbag), pygbag para web, pytest.
- Loop principal **asíncrono** (`async def main()` + `await asyncio.sleep(0)` por frame); si no, pygbag no corre en el navegador.
- Valores de balance (daño, velocidades, costos, oleadas) en archivos de datos/config, nunca hardcodeados en la lógica.
- Manejo de errores fail-fast: no tragar excepciones; solo se tolera un guardado corrupto (se recrea y se loguea).
- Rendimiento: pensar siempre en el navegador. Límite de entidades vivas y nada de trabajo pesado por frame.
