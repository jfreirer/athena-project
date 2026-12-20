# Plan: administración del índice («Indexación»)

> Estado: **implementado** · Depende de: [entities-plan.md](./entities-plan.md) (chunks, jobs y worker) · Afecta a: `rag-api`, `main-app`

## Objetivo
Que un administrador de la organización vea qué contenido está indexado (y por tanto disponible para la búsqueda y el asistente) y cuál no, y pueda actuar: reindexar lo que falte o excluir lo que no quiera que se consulte.

## Alcance
- Pantalla `/indexing` en la sección «Conocimiento e IA» del menú. Solo administradores de la organización (permiso `indexing:manage`; un superadmin actúa sobre la organización que tenga seleccionada).
- Cobertura por tipo de contenido: proyectos, tareas, historial de tareas, comentarios y documentos.
- Listado paginado de los elementos (de todos los tipos juntos o de uno), con su tipo, estado, fragmentos, última indexación y, si falló, el error.
- Acciones: reindexar un elemento, indexar todo lo pendiente, excluir y volver a incluir.
- Fuera de alcance: reindexación forzada con nuevos embeddings (reindexar solo vuelve a incrustar lo que cambió, por hash), filtros por proyecto y exclusiones por patrón.

## Documentos subidos
Con la indexación automática desactivada (valor por defecto, ver [Configuración general](#configuración-general)), subir un documento (o una versión nueva) **no lo indexa**: la versión queda `not_indexed` y el documento aparece como «Sin indexar» hasta que un administrador lo indexa desde esta pantalla (por fila, «Seleccionados» o «Pendientes»). Es lo pensado para no consumir cuota de embeddings sin querer. Una versión nueva de un documento que ya está indexado o en cola sí se encola sola, para que el índice no siga sirviendo el texto antiguo. Migración `b2d94e7a1c35` (nuevo estado y valor por defecto).

## Estados de un elemento
| Estado | Significado |
|---|---|
| `indexed` | Tiene fragmentos con vector del modelo de embeddings actual |
| `pending` | Hay un trabajo en cola o en curso |
| `failed` | El último trabajo falló (se muestra su error) |
| `not_indexed` | Sin fragmentos y sin trabajo: el worker aún no ha llegado a él |
| `excluded` | Excluido por un administrador, o por lo que lo contiene |

## Exclusiones (`rag.index_exclusions`)
- Una fila por `(scope, source_id)`; `scope` ∈ `project | task | comment | document`. `source_id` no tiene FK (apunta a tablas distintas); si la fuente se borra la fila queda sin efecto.
- Un proyecto excluido cubre todo lo que contiene (su texto, tareas, historial, comentarios y documentos). Una tarea cubre ella, su historial, sus comentarios y sus documentos. Un comentario o un documento se cubren solos. El historial se excluye excluyendo su tarea.
- Al excluir: se borran los fragmentos (los embeddings caen por CASCADE) y se cancelan los trabajos en cola.
- El worker comprueba la exclusión antes de indexar (`exclusions.is_excluded`) y otra vez antes de escribir, así que algo excluido mientras se procesaba tampoco entra. Los documentos cancelan su trabajo de ingesta.
- Al volver a incluir: se borra la fila y se encola todo lo que cubría. Lo que siga cubierto por otra exclusión se salta al procesarse.

## Endpoints (`rag-api`, `AdminTenant`)
| Método | Ruta | Respuesta |
|---|---|---|
| GET | `/indexing/overview` | Totales por tipo y estado, trabajos en cola y con error, y cuándo terminó el último trabajo |
| GET | `/indexing/items?source_type=&status=&search=&sort=&order=&page=&page_size=` | Página de elementos de un tipo, o de todos juntos si se omite `source_type`. `sort`: `type`, `title`, `scope`, `status` (los problemas primero), `chunks`, `indexed_at`; sin `sort`, lo cambiado más recientemente primero |
| POST | `/indexing/reindex` `{source_type, item_id}` | `{queued}`. 404 si no existe, 409 si está excluido |
| POST | `/indexing/reindex-batch` `{items: [{source_type, item_id}]}` (1–500) | `{queued, skipped}`: se omiten excluidos, ya en cola e inexistentes |
| POST | `/indexing/reindex-pending` `{source_type?}` | `{queued}`: lo `not_indexed` y `failed` |
| POST | `/indexing/exclusions` `{scope, source_id}` | 204 |
| DELETE | `/indexing/exclusions/{scope}/{source_id}` | `{queued}`. 404 si no estaba excluido |

El estado se calcula en SQL en cada petición (fragmentos, vectores y último trabajo por elemento), sin tabla de estado propia.

## Frontend
- Ruta `routes/_authenticated/indexing/index.tsx` (guard `indexing:manage`; filtros en la URL: `type`, `status`, `q`, `page`).
- `pages/indexing/`: gráficos de cobertura y de elementos sin indexar, filtros de tipo y de estado, búsqueda, tabla con casilla de selección por fila (y una en la cabecera para toda la página; la selección se mantiene entre páginas y se reinicia al cambiar de filtros u organización), columna «Tipo» y menú de acciones, y junto a los filtros un botón morado «Reindexar» que abre un menú con dos opciones: «Pendientes» (lo sin indexar o con error) y «Seleccionados», cada una con una confirmación previa, y confirmación al excluir.
- La pantalla de Documentación muestra el badge «Excluido del índice»: `DocumentRead` lleva `excluded` (el documento, su tarea o su proyecto están excluidos), visible para cualquier miembro que vea el documento.
- Mientras haya trabajos en cola, las cifras y el listado se refrescan cada 5 s. Si hay cola y ningún trabajo terminó en los últimos 5 minutos, se avisa de que el worker (`python -m app.worker`) puede estar parado.

## Verificación
- `tests/test_indexing_admin.py`: permisos (un miembro recibe 403), aislamiento entre organizaciones, cobertura y estados, filtros y búsqueda, trabajos pendientes y fallidos, reindexación de elementos y documentos, exclusión de una tarea y de un proyecto (también sus documentos), que lo excluido no se vuelva a indexar, y volver a incluir.
- Migración `9e3a6c1f2b74` (crea `index_exclusions`).

## Configuración general
Pantalla `/admin/settings` («Configuración», sección Plataforma del menú). Solo el superadmin de la plataforma; afecta a todas las organizaciones.

| Ajuste | Efecto |
|---|---|
| API key de Google | Clave para generar embeddings y consultar los modelos. Se guarda **cifrada** (Fernet, clave derivada de `JWT_SECRET_KEY`) en `rag.app_settings`, nunca se devuelve (solo si hay y sus 4 últimos caracteres) y se puede quitar. Sin clave guardada se usa `GOOGLE_API_KEY` del entorno. Si cambia `JWT_SECRET_KEY` la clave guardada deja de poder descifrarse y hay que volver a introducirla |
| Indexación automática | Desactivada por defecto. Activada: el worker lee los cambios de `core` (proyectos, tareas, comentarios, historial) y los documentos subidos se encolan solos. Desactivada: no se encola nada nuevo; lo que un administrador pide desde Indexación se sigue procesando, y las versiones nuevas de documentos ya indexados o en cola se siguen encolando para no servir texto antiguo. Los cursores de lectura esperan: al activarla se ponen al día |

- Al guardar con la indexación automática pasando de desactivada a activada, la pantalla pide confirmación (avisa del consumo de cuota y de que se pondrá al día lo acumulado). Desactivarla no la pide.
- `GET /settings` y `PUT /settings` (`SuperadminUser`, sin cabecera de organización). `PUT` solo cambia los campos enviados; `google_api_key: null` quita la guardada.
- Los valores se cachean en memoria 5 s (`app/core/runtime_settings.py`): el API y el worker, que son procesos separados, los recogen sin reiniciar. Los clientes de Gemini se reconstruyen al cambiar la clave.
- Sin clave, embeddings y LLM fallan con un error reintentable en lugar de impedir el arranque del worker.
- Migración `c7f1a8d3e925` (`rag.app_settings`, una sola fila). Dependencia nueva: `cryptography`.
- Tests: `tests/test_settings.py` (permisos, secreto de la clave, actualizaciones parciales, respaldo al entorno, clave ilegible, clientes que siguen la clave, subida de documentos y polling del worker según el flag).
