# Ideas de funcionalidades basadas en el RAG

Propuestas para revisar más adelante. Ninguna está implementada ni planificada: son ideas que reutilizan lo que ya existe.

## Punto de partida

Ya hay implementado:

- Índice de proyectos, tareas (con detalles de bug y su resolución), comentarios, historial y documentos (`rag.chunks` + `rag.chunk_embeddings`).
- Búsqueda híbrida (vector + texto completo, con coincidencia exacta de códigos como `ATH-12`).
- Asistente conversacional con contexto recuperado.
- Sugerencia de estimación, propuestas de resolución de bugs y borrador de planificación de proyectos.

Casi todo es «dado un texto, traer casos parecidos de la organización y razonar sobre ellos». Las ideas siguientes reutilizan ese patrón.

## Resumen y prioridad sugerida

| # | Idea | LLM | Esfuerzo | Valor |
|---|---|---|---|---|
| 1.1 | Detector de duplicados al crear tarea o bug | No | Bajo | Alto |
| 1.2 | Tareas relacionadas en el detalle de una tarea | No | Bajo | Alto |
| 1.3 | Documentos relevantes en el detalle de una tarea | No | Bajo | Medio |
| 1.4 | Asistente con contexto de la pantalla (tarea) | Sí | Bajo | Alto |
| 2.1 | Resumen de una tarea con mucho hilo | Sí | Medio | Medio |
| 2.2 | Resumen de actividad (proyecto, semana, «lo que me perdí») | Sí | Medio | Alto |
| 2.3 | Redacción asistida de tareas | Sí | Medio | Medio |
| 2.4 | Redacción asistida de bugs | Sí | Medio | Medio |
| 2.5 | Autocompletar causa raíz y solución al cerrar un bug | Sí | Medio | Alto |
| 3.1 | Riesgo de retraso de una tarea | No / Sí | Alto | Medio |
| 3.2 | Revisión de la estimación de una tarea existente | No | Medio | Medio |
| 3.3 | Sugerencia de responsable | No | Medio | Medio (sensible) |
| 3.4 | Clasificación y priorización asistida | Sí | Bajo | Medio |
| 4.1 | Preguntas sobre un documento concreto | Sí | Bajo | Medio |
| 4.2 | Resumen y etiquetas al subir un documento | Sí | Medio | Medio |
| 4.3 | Huecos de documentación | No | Medio | Medio |
| 4.4 | Documentos desfasados o contradictorios | Sí | Alto | Bajo (por ahora) |
| 5.x | Mejoras del propio RAG | Sí / No | Bajo-Medio | Alto |

**Orden sugerido para empezar:**

1. Detector de duplicados + tareas relacionadas (1.1 y 1.2): mayor valor por esfuerzo y sin LLM.
2. Autocompletar causa raíz y solución al cerrar un bug (2.5): alimenta las propuestas de resolución ya existentes.
3. Asistente con contexto de la tarea (1.4) y reescritura de la pregunta (5.2): mejora lo que ya usa todo el mundo.
4. Resumen de actividad por proyecto como bloque de Inicio (2.2).

## 1. Alta prioridad: poco esfuerzo, mucho uso

### 1.1 Detector de duplicados al crear una tarea o un bug

- Al escribir el título y la descripción, el formulario avisa: «Se parece a ATH-41 (cerrada) y a ATH-87 (abierta)».
- Reutiliza `similar_tasks`, sin LLM y sin cola. Es síncrono, como la estimación.
- Siguiente paso: ofrecer «marcar como duplicado de». `BugResolution.duplicate` ya existe en el modelo.

### 1.2 Tareas relacionadas en el detalle de una tarea

- Un panel con tareas, documentos y comentarios parecidos.
- Es la misma consulta que el detector de duplicados, pero con la tarea ya guardada.
- Da contexto sin que el usuario tenga que buscar nada.

### 1.3 Documentos relevantes en el detalle de una tarea

- El asistente ya puede decir «según el manual X», pero la tarea no sugiere documentos por sí sola.
- Ofrecer «vincular» el documento a la tarea.

### 1.4 Asistente con contexto de la pantalla

- Hoy `project_id` limita el alcance. Añadir `task_id` permitiría «resúmeme esta tarea», «¿qué falta para cerrarla?» o «¿se parece a algo ya resuelto?» desde el detalle.
- `task_id` ya existe como filtro de búsqueda; falta pasarlo desde la interfaz y desde `/assistant/query`.

## 2. Resúmenes y generación con el LLM sobre datos existentes

### 2.1 Resumen de una tarea con mucho hilo

- Comentarios y eventos de historial en un párrafo: qué se decidió, qué bloquea, qué queda.
- Útil para quien llega a una tarea larga y la tiene que retomar.

### 2.2 Resumen de actividad

- «Qué ha pasado esta semana en PORT»: cambios de estado, bugs nuevos, comentarios relevantes.
- Se alimenta de `task_events` y `comments`.
- Formatos posibles: correo semanal, bloque en Inicio o pregunta al asistente.

### 2.3 Redacción asistida de tareas

- Desde un título corto, propone descripción y criterios de aceptación usando tareas parecidas bien redactadas del mismo proyecto.
- Parecida a la planificación, pero a nivel de tarea. Hay que pedirle que no invente requisitos.

### 2.4 Redacción asistida de bugs

- A partir de un texto libre («no me deja pagar»), propone `steps_to_reproduce`, entorno y severidad sugerida, con bugs parecidos como referencia.
- Mejora los fragmentos que luego se indexan.

### 2.5 Autocompletar causa raíz y solución al cerrar un bug

- Al terminar un bug, propone `root_cause` y `resolution_summary` a partir del historial y los comentarios.
- Los campos de resolución ya se indexan (fragmento `resolución` aparte), así que cada bug cerrado mejora las propuestas de resolución del siguiente. Es el mayor efecto «bola de nieve» de la lista.
- Sin esos campos rellenos, las propuestas de resolución casi no tienen datos.

## 3. Análisis y riesgo

### 3.1 Riesgo de retraso de una tarea

- Compara tareas similares terminadas (tiempo real frente a estimado), la carga del responsable y la antigüedad.
- Extensión natural de la estimación.
- Cuidado con las falsas alarmas: necesita un umbral de confianza.

### 3.2 Revisión de la estimación de una tarea existente

- Hoy se sugiere al crearla; se podría ofrecer «revisar» cuando cambian el alcance o la descripción.
- También sirve para detectar tareas muy mal estimadas respecto a sus parecidas.

### 3.3 Sugerencia de responsable

- Quién resolvió tareas o bugs parecidos y quién está disponible.
- Es sensible porque afecta a personas: plantearla como sugerencia, no como asignación automática, y decidir si se muestran métricas por persona.

### 3.4 Clasificación y priorización asistida

- Propone tipo, prioridad y severidad según casos similares.
- Sencilla y poco arriesgada como sugerencia editable en el formulario.

## 4. Conocimiento y documentación

### 4.1 Preguntas sobre un documento concreto

- «Pregunta a este documento» desde su ficha o menú. El filtro `document_id` ya existe.
- Reduce el ruido frente al asistente general.

### 4.2 Resumen y etiquetas al subir un documento

- Al indexar, genera un resumen corto y etiquetas, y los guarda junto al documento.
- Mejora el listado y la búsqueda (el resumen puede indexarse como un fragmento más).

### 4.3 Huecos de documentación

- Preguntas del asistente sin respuesta (o con baja similitud) agrupadas: «los usuarios preguntan por X y no hay documentación».
- Requiere guardar la consulta, el resultado y un indicador de calidad. Hoy no se guarda nada; hay que decidir la privacidad.

### 4.4 Documentos desfasados o contradictorios

- Comparar documentos que tratan lo mismo.
- Costosa y propensa a falsos positivos; dejar para más adelante.

## 5. Mejoras del propio RAG

1. **Re-ranking con el LLM** de los 10 mejores fragmentos antes de contestar. Mejora la calidad del asistente sin cambiar la interfaz.
2. **Reescritura de la pregunta** con el historial del chat («¿y esa?» se resuelve con el turno anterior). Hoy se envía solo la pregunta literal a la búsqueda y en una conversación larga falla.
3. **Retroalimentación sobre las respuestas** (útil / no útil), como ya se hace con las propuestas de bug, para medir y ajustar umbrales.
4. **Métricas del índice:** latencia, similitud media, porcentaje de preguntas sin fuentes. Con pocos fragmentos no se nota, pero con el volumen del seed (unas 6.400 tareas) sí.
5. **Citas más precisas:** enlazar cada fuente con su tarea, comentario o página del documento (el metadato `page` ya existe).

## A decidir antes de implementar

- **Coste y cuota de Gemini.** El detector de duplicados se dispararía al teclear: necesita *debounce* y un límite (como el de 20 por hora de las propuestas de bug) o un caché.
- **Privacidad por persona.** Sugerencia de responsable, carga y riesgo ponen a personas en el foco; mostrarlo solo a quien administra el proyecto.
- **Permisos.** Todo debe respetar `visible_project_ids`, igual que la búsqueda actual.
- **Calidad de los datos.** El RAG vale lo que valen los datos: si los bugs cerrados no tienen causa raíz y solución rellenadas, las propuestas de resolución seguirán siendo flojas.
