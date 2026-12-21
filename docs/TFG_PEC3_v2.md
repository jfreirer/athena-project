# TFG_PEC3 · v2 — Correcciones, textos de sustitución y mejoras

Documento de trabajo para pasar de `TFG_PEC3.docx` (v1, 21/12/2026) a la v2.
Resultado de revisar el Word y sus capturas contra el código del repositorio (`rag-api`, `domain-api`, `infra/`, `frontend`) y contra `docs/memoria/memoria.md`.

> **Cómo usarlo.** Está ordenado según los apartados del Word (numeración del índice). Cada punto indica:
> - **Tipo**: `CORRECCIÓN` (el texto actual es inexacto o contradictorio), `AMPLIACIÓN` (texto nuevo que aporta detalle técnico) o `FORMA` (redacción, índice, figuras).
> - **Texto actual** (lo que hay que localizar) y **Texto nuevo** (listo para pegar).
>
> Los apartados del Word se citan como «§6.3», etc. Tras los cambios hay que **actualizar los campos del índice** (Ctrl+A, F9) y **regenerar el PDF**.

---

## 0. Resumen de cambios

| ID | §  | Tipo | Resumen | Prioridad |
|---|---|---|---|---|
| C-01 | 3.1 | FORMA | Capas: excepción de `search`/`assistant` y fila «Hooks» vacía | Baja |
| C-02 | 3.2 | CORRECCIÓN | Comandos `pnpm` cruzados entre Router, Query y Tailwind | Media |
| C-03 | 4 | AMPLIACIÓN | Tabla de equivalencia de roles (código ↔ etiqueta de la interfaz) | Media |
| C-04 | 6 (intro) | CORRECCIÓN | «Todas las funciones siguen el patrón RAG» | Alta |
| C-05 | 6.1 | AMPLIACIÓN | Formatos, límite y descarga | Baja |
| C-06 | 6.2 | CORRECCIÓN | Worker «solo en modo automático» y «cada minuto» | Alta |
| C-07 | 6.2 | CORRECCIÓN | «En modo manual no se registran» (falta la excepción) | Alta |
| C-08 | 6.2 | AMPLIACIÓN | Sondeo con cursores, procesamiento, chunking, embeddings, exclusiones, cola | Alta |
| C-09 | 6.3 | CORRECCIÓN + AMPLIACIÓN | Filtro de permisos «opcional» y detalle de la búsqueda híbrida | Alta |
| C-10 | 6.4 | AMPLIACIÓN | Flujo detallado del asistente | Alta |
| C-11 | 6.5 | CORRECCIÓN | Párrafo del sesgo contradictorio y método de cálculo | Alta |
| C-12 | 6.6 | CORRECCIÓN | Referencia «punto 1.5.5» inexistente y límite de 50 tareas | Media |
| C-13 | 6.7 | AMPLIACIÓN | Criterios de la sugerencia de responsable | Baja |
| C-14 | 6.8 | AMPLIACIÓN | Carácter asíncrono y salvaguardas | Media |
| C-15 | 6.9 | AMPLIACIÓN | Puntuación de proyectos, asincronía y salvaguardas | Media |
| C-16 | 6.10 | CORRECCIÓN | «Hasta cinco elementos de cada tipo» (son 5 tareas y 3 documentos) | Alta |
| C-17 | 6.11 | CORRECCIÓN | Menciones: no usan búsqueda vectorial y no incluyen documentos | Alta |
| C-18 | 7.1 | CORRECCIÓN | «Cinco Dockerfiles» (son cuatro; cinco Container Apps) | Media |
| C-19 | 7.2 | CORRECCIÓN | «Medir la estabilidad» sin mediciones | Baja |
| C-20 | 7 (intro) | FORMA | Cita duplicada `[6][6]` | Baja |
| C-21 | 7 | CORRECCIÓN | Figura de arquitectura: flecha del worker | Media |
| C-22 | 8.1 | CORRECCIÓN | «Calidad del 100 %», «compactar el historial» y cifras de pruebas | Alta |
| C-23 | 8.2 | CORRECCIÓN | Evaluación redactada como realizada sin resultados | Alta |
| C-24 | 8.3 | AMPLIACIÓN | Explicar la puntuación de SEO | Baja |
| C-25 | 9 | CORRECCIÓN | Alcance del filtrado de la IA | Baja |
| C-26 | 10 | CORRECCIÓN | Afirmaciones sobre «RAG con citas», objetivo reducido y privacidad | Alta |
| C-27 | 10 | AMPLIACIÓN | Nuevo subapartado «Limitaciones conocidas» | Alta |
| C-28 | 10.3 | CORRECCIÓN | «Solo RAG evita información de fuera» y agente SQL | Alta |
| C-29 | 11 | AMPLIACIÓN | Glosario: términos que faltan y roles | Baja |
| C-30 | 12 | AMPLIACIÓN | Bibliografía de los conceptos centrales | Media |
| C-31 | General | FORMA | Erratas, numeración de figuras, índice, PDF | Media |

---

## 3. Configuración de los proyectos

### C-01 · §3.1 Servicios backend — capas  `FORMA`

**Añadir** justo después de la tabla de capas del backend:

> En `rag-api` hay una excepción deliberada a este reparto: los módulos de consulta (`search` y `assistant`) concentran sus consultas SQL en el propio servicio, sin repositorio. Su lógica es una única consulta compleja (vectorial, de texto completo y filtros de permisos) que no tiene sentido fragmentar. El resto de módulos siguen el esquema de tres capas.

**Completar** la fila «Hooks» de la tabla del frontend (la columna de responsabilidades está vacía):

| Capa | Carpeta | Responsabilidades |
|---|---|---|
| Hooks | `src/hooks/queries/<área>` | Encapsulan las consultas y mutaciones de TanStack Query sobre los servicios, con su caché y su invalidación. |

### C-02 · §3.2 Aplicación frontend — comandos  `CORRECCIÓN`

**Texto actual** (los comandos están asociados a la herramienta equivocada):

```
TanStack Router ...:   pnpm add -D tailwindcss @tailwindcss/vite
TanStack Query ...:    pnpm add -D tailwindcss @tailwindcss/vite
Tailwind CSS ...:      pnpm add -D @tanstack/react-router
```

**Texto nuevo:**

```
TanStack Router para generar el árbol de rutas de navegación:
pnpm add @tanstack/react-router

TanStack Query para gestionar la interacción con servicios de backend:
pnpm add @tanstack/react-query

Tailwind CSS para controlar el estilismo de la interfaz:
pnpm add -D tailwindcss @tailwindcss/vite
```

*(En `package.json` Router y Query están en `dependencies`; Tailwind y `@tailwindcss/vite` en `devDependencies`.)*

---

## 4. Autenticación, multiorganización y permisos

### C-03 · Tabla de equivalencia de roles  `AMPLIACIÓN`

Los nombres de los roles en el código no coinciden con los de la interfaz y inducen a error al leer el código. **Añadir** al final del apartado:

> **Roles.** Athena distingue dos niveles de rol. Los valores internos (los que ven las APIs y la base de datos) difieren de las etiquetas que muestra la interfaz:
>
> | Nivel | Valor interno | Etiqueta en la interfaz | Capacidad |
> |---|---|---|---|
> | Organización | `admin` | Administrador | Todo dentro de la organización, incluidos todos sus proyectos |
> | Organización | `member` | Project Manager | Ve todos los proyectos y puede crear otros |
> | Organización | `contributor` | Miembro | Solo ve los proyectos en los que tiene rol; nunca administra un proyecto |
> | Proyecto | `admin` | Propietario | Gestiona los ajustes y los miembros del proyecto |
> | Proyecto | `member` | Miembro | Trabaja en el proyecto |
> | Proyecto | `viewer` | Lector | Solo consulta |
>
> El superadministrador de la plataforma queda por encima de estos roles: actúa en cualquier organización y es el único que configura la IA.

Y en el glosario (§11.1) sustituir «propietario, miembro, visor» por «propietario, miembro, lector». En §6.1, sustituir «los administradores y miembros del proyecto» por «los propietarios y miembros del proyecto».

---

## 6. Módulos de Conocimiento e IA

### C-04 · Introducción de §6  `CORRECCIÓN`

**Texto actual:**

> Todas las funciones siguen el patrón conocido como «retrieval-augmented generation» (RAG) [3] y define que, en lugar de pedir a un modelo de lenguaje que responda con su conocimiento general, primero se recuperen los casos parecidos de la propia organización … y después se razone sobre ellos, ya sea con un LLM o con un cálculo estadístico explicable. Cada resultado devuelto conserva las referencias a las fuentes en las que se basa, de modo que el usuario puede comprobarlas.

**Texto nuevo:**

> Las funciones de IA se apoyan en un mismo índice semántico y en el patrón «retrieval-augmented generation» (RAG) [3]: en lugar de pedir a un modelo de lenguaje que responda con su conocimiento general, primero se recuperan los casos parecidos de la propia organización (tareas, bugs, comentarios, documentos, historial) y después se razona sobre ellos. Según la función, ese razonamiento lo hace un LLM (asistente, propuestas de bugs, planificación), un cálculo estadístico explicable (estimaciones, revisión de estimaciones, responsable) o ninguno (relacionados, que solo ordenan por similitud, y menciones, que ni siquiera usan vectores sino una búsqueda textual). Cada resultado conserva las referencias a las fuentes en las que se basa, de modo que el usuario puede comprobarlas.

### C-05 · §6.1 Gestión documental  `AMPLIACIÓN`

**Añadir** tras el párrafo del almacenamiento en Garage:

> **Formatos y límites.** Se aceptan ficheros PDF, DOCX, XLSX, PPTX, Markdown, texto plano y CSV, de hasta 50 MB. El tipo se detecta al subir el fichero y condiciona cómo se extrae su texto (apartado 6.2). La descarga no pasa por la API: `rag-api` genera una URL prefirmada del almacenamiento que caduca a los 5 minutos.

### C-06 · §6.2 Worker  `CORRECCIÓN`

**Texto actual:**

> El modo automático implicó el desarrollo de un proceso worker que corre en segundo plano y construye y mantiene al día este índice y está programado para ejecutarse cada minuto.

**Texto nuevo:**

> Para construir y mantener el índice se desarrolló un proceso **worker** (`python -m app.worker`) que corre en segundo plano en un bucle continuo. En cada pasada recupera los trabajos cuyo worker se interrumpió, lee los ajustes en vigor, procesa la cola de indexación y, de forma periódica, borra del almacenamiento los ficheros huérfanos. El worker es necesario en **ambos** modos de indexación (en el manual procesa lo que encola un administrador) y además genera en segundo plano las propuestas de resolución de bugs y de planificación (apartados 6.8 y 6.9). Lo que depende del modo es únicamente el **sondeo de la base de datos**: solo se ejecuta con la indexación automática y, como máximo, una vez por minuto. Pueden ejecutarse varios workers a la vez sin repetir trabajo.

### C-07 · §6.2 Viñeta «Documentos»  `CORRECCIÓN`

**Texto actual:**

> Documentos: Si el modo de indexación está en automático, al subir un fichero o una versión se genera siempre un evento de creación de tarea de indexación (IngestionJob), … Cuando el modo es manual no se registran.

**Texto nuevo:**

> **Documentos:** con la indexación automática activada, cada fichero o versión que se sube genera un trabajo de indexación (`IngestionJob`) que el worker procesa. En modo manual no se encola nada al subir, con dos excepciones en las que el índice quedaría desactualizado: una versión nueva de un documento que ya está indexado (o que tiene un trabajo activo) y el cambio del título o de la descripción de un documento indexado, porque ambos forman parte del texto indexado. Solo se indexa la versión vigente de cada documento: si se sube otra mientras se procesa la anterior, el trabajo anterior se cancela.

### C-08 · §6.2 Sondeo, procesamiento y detalle técnico  `AMPLIACIÓN`

**Sustituir** la viñeta «Tablas» por:

> **Entidades de la base de datos (proyectos, tareas, comentarios e historial):** en lugar de generar un evento con cada cambio (lo que saturaría el sistema), el worker **sondea** la base de datos. La tabla `rag.sync_cursors` guarda, para cada fuente, la posición hasta la que se ha leído (marca temporal e identificador). En cada pasada el worker lee las filas modificadas después de esa posición y, además, las de los últimos cinco minutos, para no perder transacciones que se confirmaron con retraso. Por cada fuente modificada encola un trabajo de sincronización, y un índice único parcial garantiza que no haya dos trabajos activos para la misma fuente. Cada cursor se bloquea con `SELECT … FOR UPDATE SKIP LOCKED` mientras se lee, de modo que dos workers nunca sondean la misma fuente. Los borrados no necesitan trabajo alguno: las claves foráneas con `ON DELETE CASCADE` eliminan los fragmentos y los vectores junto con su origen. En modo manual el sondeo no se ejecuta.

**Añadir** después de la figura de la consola del worker (nuevo subapartado «Procesamiento de un trabajo»):

> **Procesamiento de un trabajo.** El tratamiento depende del origen:
>
> - **Documentos.** Se lee el fichero del almacenamiento y se extrae su texto por secciones (página en PDF, diapositiva en PPTX, hoja en XLSX, encabezado en DOCX), de modo que un fragmento nunca cruza dos secciones y un resultado puede indicar dónde está. El texto se divide, se calculan los vectores y se **sustituyen todos los fragmentos del documento en una sola transacción**: quien consulta ve los fragmentos anteriores o los nuevos, nunca una mezcla. Antes de escribir se vuelve a comprobar que la versión sigue siendo la vigente y que el documento no se ha excluido.
> - **Entidades de la base de datos.** Cada tipo se convierte en texto estable (título, descripción y, en los bugs, pasos, entorno y versión; la resolución del bug va en fragmentos aparte para que «qué falló» y «cómo se arregló» no se diluyan). El estado, el responsable, la prioridad y las fechas **no** se indexan, porque se leen de la base de datos al responder y así los vectores no quedan obsoletos. El historial de una tarea se indexa como un resumen legible de sus eventos. Se compara la huella SHA-256 de cada fragmento con la ya indexada y **solo se calculan los vectores de lo que cambió**: cambiar el estado de una tarea no cuesta ningún embedding. Los textos de varios trabajos se envían al modelo en una única petición.
>
> **Fragmentación (chunking).** Cada texto se divide en fragmentos de unos 600 tokens con un solape de 80, cortando preferentemente por párrafo, línea, frase y palabra. Los tokens se aproximan como cuatro caracteres. Cada fragmento empieza por una **cabecera** que dice a qué pertenece (`Documento «Plan de pruebas» · página 3`, `ATH-12 · bug · Error al exportar`), de modo que el fragmento se entiende y se encuentra aunque su texto no lo mencione. La descripción de un documento se indexa en fragmentos propios.
>
> **Embeddings.** Se usa `gemini-embedding-001` reducido a 768 dimensiones (técnica Matryoshka) y normalizado. Los documentos se vectorizan con la tarea `RETRIEVAL_DOCUMENT` (junto con su título) y las consultas con `RETRIEVAL_QUERY`, porque el modelo trata de forma distinta lo que se busca y lo que se encuentra. Cada vector se guarda con el identificador del modelo y la dimensión (`gemini-embedding-001@768`), y toda consulta filtra por él para no comparar nunca vectores de modelos distintos.
>
> **Cola, reintentos y recuperación.** Los trabajos de `rag.ingestion_jobs` se toman con `FOR UPDATE SKIP LOCKED` y llevan una concesión (*lease*) de 15 minutos: si un worker se interrumpe, el trabajo vuelve a la cola. Los fallos recuperables (por ejemplo, el proveedor de embeddings) se reintentan con espera exponencial (30 s, 60 s…) hasta tres intentos; los que no lo son (un fichero ilegible, un PDF escaneado sin texto) se marcan como fallidos de inmediato.
>
> **Exclusiones.** Un administrador puede excluir del índice un proyecto, una tarea, un comentario o un documento. La exclusión de un proyecto cubre todo lo que contiene, y la de una tarea, su historial, comentarios y documentos. Al excluir se borra lo ya indexado y se cancelan los trabajos pendientes, y los workers comprueban la exclusión antes de indexar, de modo que el contenido excluido nunca llega a la búsqueda ni al asistente.

**Añadir** una figura (diagrama Mermaid, ya usado en el proyecto) con el flujo de indexación:

```mermaid
flowchart TD
  subgraph D[Documentos]
    A1[Fichero subido] --> A2[Extracción de texto por secciones]
    A2 --> A3[Chunking con cabecera]
  end
  subgraph C[Base de datos core]
    B1[Sondeo con cursores<br/>+ ventana de 5 min] --> B2[Texto estable de la entidad]
    B2 --> B3[Chunking con cabecera]
    B3 --> B4{¿Cambió la huella SHA-256?}
  end
  A3 --> E[Embeddings Gemini 768 dim]
  B4 -- sí --> E
  B4 -- no --> X[Sin cambios: no cuesta nada]
  E --> S[(rag.chunks + rag.chunk_embeddings<br/>reemplazo atómico)]
```

### C-09 · §6.3 Búsqueda semántica híbrida  `CORRECCIÓN + AMPLIACIÓN`

**Texto actual** (segundo párrafo):

> Como regla implícita en toda búsqueda se tiene que siempre se filtra por la organización activa y, opcionalmente, se permite al usuario acotar la búsqueda filtrando por los proyectos a los que tiene acceso (dependiendo de su rol en ellos) y por el tipo de contenido.

**Texto nuevo** (sustituir este párrafo y añadir los siguientes):

> Toda consulta lleva tres condiciones **obligatorias**, aplicadas dentro de la propia consulta a la base de datos y no después: la organización activa, el modelo de embeddings y los **proyectos visibles para el usuario**. El contenido de la organización (documentos sin proyecto) lo ve cualquier miembro; el de un proyecto solo quien tiene un rol en él, y los administradores y los Project Managers ven todos. Opcionalmente el usuario puede acotar además por tipo de contenido, proyecto, tarea o documento. Como los permisos no se copian en los fragmentos, un cambio de rol surte efecto de inmediato.
>
> **Búsqueda por significado.** Se compara el vector de la consulta con los vectores guardados mediante distancia coseno, con un índice HNSW de pgvector (índice aproximado). Un índice aproximado combinado con filtros puede devolver menos filas de las pedidas, porque el filtro se aplica tras recorrer el índice; por eso se activa el escaneo iterativo de pgvector (`hnsw.iterative_scan = relaxed_order`), que sigue leyendo hasta reunir suficientes resultados filtrados, con 100 candidatos por exploración. La similitud mostrada es `1 − distancia`. Una prueba automática comprueba que la consulta filtrada usa realmente el índice HNSW.
>
> **Búsqueda por palabras.** Cada fragmento tiene una columna generada con sus lexemas en español (`to_tsvector('spanish', …)`) y un índice GIN. La consulta se convierte con `websearch_to_tsquery`, que exige todas las palabras. A ella se añaden, con OR, los **códigos** que aparezcan en la consulta: cadenas que empiezan por letra y contienen un dígito (`ATH-12`, `ERR_4012`, `v2.3.1`), hasta cinco. Un fragmento que contiene un código **completo** (`ATH-12` no se encuentra dentro de `ATH-123`) se marca como **coincidencia exacta**.
>
> **Fusión.** Las dos listas se combinan con *Reciprocal Rank Fusion* [9]: la puntuación de un fragmento es la suma de `1 / (60 + posición)` en cada lista. Solo importan las posiciones, de modo que no hace falta comparar la distancia coseno con la puntuación del texto completo, que están en escalas distintas. Las coincidencias exactas reciben además un bonus, para que el fragmento con el código buscado aparezca primero, y **no se descartan por la similitud mínima** aunque su significado sea lejano, porque es lo que se pidió. Si la búsqueda por palabras no devuelve nada, el orden es el de la búsqueda vectorial.
>
> Un ejemplo: la consulta «problema al iniciar sesión» encuentra por significado un bug titulado «fallo de login» que no comparte palabras con ella; la consulta «ATH-12» encuentra por palabras el fragmento que contiene ese código, algo que un embedding no garantiza.
>
> **Respuesta.** Cada resultado incluye el texto del fragmento, la similitud coseno, los metadatos del lugar (página, diapositiva, encabezado, clave de la tarea, autor), el proyecto y el enlace al elemento de origen. Se devuelven 10 resultados por defecto (50 como máximo). Si el proveedor de embeddings no responde, la API contesta 503.

**Añadir** a la figura de la pantalla de búsqueda el comentario: «La consulta se lanza tras 300 ms sin escribir y puede acotarse por tipo de origen, proyecto y número de resultados.»

### C-10 · §6.4 Asistente conversacional  `AMPLIACIÓN`

**Sustituir** el último párrafo del apartado (el que empieza «Para este caso, la funcionalidad se apoya con un LLM…») por:

> El asistente es un servicio **sin estado**: el cliente reenvía en cada pregunta los turnos anteriores y el servidor no guarda nada. Cada pregunta (`POST /assistant/query`) se resuelve así:
>
> 1. **Alcance.** Si el usuario eligió un proyecto, se comprueba que puede leerlo (404 en caso contrario) y la búsqueda se limita a él; si no, se usan todos los proyectos que puede ver. El contenido de la organización siempre se incluye.
> 2. **Reescritura de la pregunta.** Si hay historial, una primera llamada al LLM reescribe la última pregunta para que se entienda sin la conversación («¿y quién lo arregló?» pasa a nombrar la tarea de la que se hablaba). Si la reescritura falla, se usa la pregunta original. Los códigos de la pregunta (`ATH-12`) que la reescritura pierda se añaden al final, porque deben llegar a la búsqueda por palabras.
> 3. **Recuperación.** Se calcula el vector de la pregunta reescrita y se ejecuta la búsqueda híbrida del apartado 6.3. Se conservan hasta 6 fragmentos con similitud mínima de 0,6, salvo las coincidencias exactas de un código, que se mantienen siempre.
> 4. **Prompt.** El contexto se numera como `[1]`, `[2]`… y se incluye junto con la pregunta **original** del usuario y las instrucciones: priorizar el contexto, citar con `[n]` y decir explícitamente cuándo falta información.
> 5. **Generación.** Una segunda llamada al LLM (Gemini, con temperatura baja) recibe el prompt de sistema, los últimos 10 mensajes del historial (se recortan, no se resumen) y el mensaje con el contexto. Devuelve el texto de la respuesta, las fuentes recuperadas, el modelo y los tokens consumidos.
>
> Una pregunta sin historial cuesta una llamada al modelo de embeddings y una al LLM; con historial, una de embeddings y dos al LLM. Si falla el proveedor de embeddings o el de generación, la API responde 503 y la pantalla devuelve el texto al cuadro de entrada para reintentar; un fallo de la reescritura no interrumpe la respuesta.

**Añadir** a continuación un diagrama de secuencia (figura):

```mermaid
sequenceDiagram
  participant U as Usuario (SPA)
  participant R as rag-api
  participant L as LLM Gemini
  participant E as Embeddings Gemini
  participant D as PostgreSQL
  U->>R: pregunta + historial + proyecto (opcional)
  R->>D: proyectos visibles del usuario
  opt hay historial
    R->>L: reescribir la pregunta
    L-->>R: pregunta autoexplicativa
  end
  R->>E: vector de la pregunta
  R->>D: búsqueda híbrida filtrada por permisos
  D-->>R: fragmentos
  R->>L: sistema + historial + contexto [n] + pregunta
  L-->>R: respuesta
  R-->>U: respuesta + fuentes
```

**Añadir** un párrafo de limitaciones (cuyo detalle se recoge en C-27):

> **Limitaciones.** La respuesta llega completa al final (no hay *streaming*); las citas `[n]` las genera el modelo y el servicio no comprueba que existan ni que la afirmación esté respaldada por esa fuente, y las fuentes devueltas son las recuperadas, no las efectivamente citadas.

### C-11 · §6.5 Sugerencia de estimación  `CORRECCIÓN`

El párrafo «Se ha asumido que, aunque la estimación … aporta valor sobre el comportamiento original» afirma que se propaga el sesgo de la estimación, y el párrafo siguiente dice que el cálculo no usa la estimación. Se contradicen. **Sustituir los tres párrafos** («Se ha asumido…», «El tiempo registrado…», «La ventaja de este cálculo…») por:

> **Qué se calcula y con qué datos.** La sugerencia se calcula siempre a partir del **tiempo realmente registrado** en tareas parecidas ya terminadas (la suma de las entradas de tiempo de la tarea y de todas sus subtareas), no a partir de lo que se estimó. La estimación original se muestra solo como contexto, para que el usuario vea cuánto se desviaron las tareas de referencia. De este modo el sesgo de quien estimó en su día no se propaga a las nuevas sugerencias.
>
> **Método.** Se vectoriza el borrador de la tarea escrito igual que las tareas indexadas y se buscan las 20 tareas más parecidas del mismo tipo (tarea o bug). Solo se conservan las que tienen similitud de al menos 0,65, están terminadas y tienen tiempo registrado. Cada referencia pesa su similitud, multiplicada por 1,25 si es del mismo proyecto, y se usan como máximo las 8 de mayor peso. La sugerencia es la **mediana ponderada** del tiempo real y el rango es el intervalo entre el **percentil 25 y el 75**, ambos redondeados a múltiplos de 30 minutos. La confianza es alta con al menos 5 referencias y similitud media de 0,8, media con al menos 3 y 0,7, y baja en el resto. Con menos de 3 referencias válidas no se muestra ninguna sugerencia.
>
> **Determinismo.** El cálculo no utiliza un LLM: con los mismos datos produce siempre el mismo resultado, es barato y se puede explicar enseñando las tareas en las que se basa.

### C-12 · §6.6 Revisión de estimaciones  `CORRECCIÓN`

**Texto actual:** «… (reutiliza el mismo cálculo del punto 1.5.5).»

**Texto nuevo:** «… (reutiliza el mismo cálculo que la sugerencia de estimación, apartado 6.5).» *(Mejor como referencia cruzada de Word, para que la numeración no vuelva a descuadrarse.)*

**Añadir** al final del apartado:

> La revisión reutiliza los vectores que ya están guardados en el índice, por lo que no genera ninguna llamada al modelo de embeddings. En el listado del proyecto se revisan las 50 tareas terminadas más recientes. Una tarea no es revisable si no está terminada o no tiene estimación, si aún no está indexada o si no hay referencias suficientes; en esos casos la pantalla lo indica en lugar de mostrar una alerta.

### C-13 · §6.7 Sugerencia de responsable  `AMPLIACIÓN`

**Añadir** al final:

> **Criterios.** Se buscan las 20 tareas más parecidas del mismo tipo, con similitud de al menos 0,65, y solo se tienen en cuenta las terminadas cuyo responsable es miembro del proyecto. Se agrupan por persona y se proponen como máximo tres, ordenadas por número de tareas parecidas terminadas y, en caso de empate, por la similitud de la más cercana. Cada propuesta muestra hasta tres tareas de referencia.

### C-14 · §6.8 Propuestas de resolución de bugs  `AMPLIACIÓN`

**Añadir** tras la descripción de la sección «Sugerencias»:

> **Generación asíncrona.** La solicitud no espera al LLM: crea una petición que el worker procesa en segundo plano, y la pantalla muestra sus etapas (búsqueda de bugs parecidos, lectura de cómo se resolvieron y redacción). El worker busca bugs similares (similitud mínima de 0,65), lee de `domain-api` los datos de resolución de los resueltos y los ordena por similitud, con mayor peso si son del mismo proyecto o si su resolución está documentada. Con las seis mejores referencias, el LLM propone de una a tres formas de resolver el bug, cada una con su causa probable, sus pasos y su confianza.
>
> **Salvaguardas.** Las propuestas deben apoyarse en los bugs de referencia, y esto se comprueba en código:
>
> - Si no hay referencias, **no se llama al LLM** y la pantalla lo indica, en lugar de inventar propuestas genéricas.
> - El LLM devuelve datos estructurados (JSON validado contra un esquema) y cada propuesta debe citar al menos una clave de bug de referencia. Las propuestas sin citas válidas se descartan, con un reintento si la respuesta no sirve.
> - Los datos del bug y de las referencias se pasan delimitados como datos, con la instrucción de ignorar cualquier orden que contengan (defensa frente a la inyección de instrucciones en el texto de los bugs).
> - Una petición repetida del mismo bug sin cambios devuelve la última propuesta (24 h), y cada usuario puede hacer como máximo 20 peticiones por hora.
> - Cada propuesta puede valorarse, y las valoraciones se conservan.

### C-15 · §6.9 Propuesta de planificación  `AMPLIACIÓN`

**Sustituir** el párrafo «El proceso de generación de la planificación se basa en obtener, mediante búsqueda semántica, los proyectos similares…» por:

> La planificación también se genera de forma asíncrona en el worker, en cuatro etapas:
>
> 1. **Búsqueda.** Se vectoriza el nombre y la descripción y se buscan proyectos similares. Como muchos proyectos tienen una descripción pobre y su contenido está en las tareas, la puntuación de cada proyecto combina la similitud de su propia descripción (peso 0,4) con la media de sus cinco tareas más parecidas (peso 0,6). Se conservan hasta cuatro proyectos con puntuación mínima de 0,6, solo de entre los que el usuario puede ver.
> 2. **Lectura.** Se obtienen de `domain-api` las épicas, las tareas, las estimaciones y las horas reales de esos proyectos, y se resumen en un texto compacto con un presupuesto de contexto acotado.
> 3. **Planificación.** El LLM propone épicas y tareas (como máximo 10 épicas y 60 tareas) y cita las claves de los proyectos y tareas en las que se inspira. Las claves que no estén en el contexto se eliminan. Sin proyectos parecidos, la planificación se propone solo a partir de la descripción y la pantalla lo indica.
> 4. **Estimación.** Cada tarea propuesta recibe la estimación determinista del apartado 6.5. **El LLM nunca estima horas.**
>
> Los borradores que no se aplican se eliminan a los 30 días, y cada usuario puede generar un máximo de 10 por hora.

### C-16 · §6.10 Relacionados  `CORRECCIÓN`

**Texto actual:**

> Aquí se muestran aquellas tareas y documentos que comparten similitud a partir de una búsqueda vectorial simple, mostrándose hasta cinco elementos de cada tipo.

**Texto nuevo:**

> Aquí se muestran las tareas y los documentos más parecidos a partir de una búsqueda vectorial simple: hasta **cinco tareas y tres documentos**, con una similitud mínima de 0,65. La búsqueda reutiliza el vector que ya está guardado para la tarea, por lo que no cuesta ninguna llamada al modelo de embeddings, y respeta los permisos del usuario. No se incluyen comentarios.

### C-17 · §6.11 Menciones  `CORRECCIÓN`

**Texto actual:**

> … muestra qué tareas o documentos están referenciando explícitamente a la tarea … El proceso se lleva cabo gracias a una búsqueda vectorial que evalúa si en el contenido indexado de las tareas o documentos se menciona el identificador …

**Texto nuevo:**

> Complementariamente al punto anterior se incluyó una sección «Menciones» dentro de las tareas y bugs que muestra qué **tareas y comentarios** nombran explícitamente a la tarea actual, es decir, contienen su identificador (código con patrón del tipo `SUPP-13`).
>
> A diferencia del resto de funciones, esta **no utiliza vectores ni un LLM**: busca el identificador en el texto de los fragmentos ya indexados mediante una búsqueda textual con expresión regular que exige que la clave no vaya seguida de otro dígito (`SUPP-13` no coincide con `SUPP-130`). Muestra hasta 20 tareas, cada una con el extracto del texto que la menciona, y solo de proyectos que el usuario puede ver.

---

## 7. Despliegue y configuración en producción

### C-20 · Cita duplicada  `FORMA`

En §7 (recursos de apoyo): «pgvector [6][6]» → «pgvector [6]».

### C-18 · §7.1 Imágenes Docker  `CORRECCIÓN`

**Texto actual:** «Los cinco Dockerfiles generados incorporan la instrucción de arquitectura destino…» y la tabla con cinco filas, entre ellas «rag-api (worker)» con su propia construcción.

**Texto nuevo:**

> Se generaron **cuatro Dockerfiles** (`garage`, `domain-api`, `rag-api` y `frontend`), que se publican como cuatro imágenes y se ejecutan como **cinco Container Apps**: el worker utiliza la misma imagen que `rag-api` con otro comando de arranque. Todos incorporan la instrucción de arquitectura destino `linux/amd64`, porque Azure Container Apps no ejecuta la arquitectura de la máquina de desarrollo (Apple Silicon).

| Container App | Imagen | Construcción | Arranque |
|---|---|---|---|
| `athena-domain-api` | `domain-api` | `python:3.14-slim`, `uv sync --frozen --no-dev` | `uvicorn app.main:app --port 8000` |
| `athena-rag-api` | `rag-api` | `python:3.14-slim`, `uv sync --frozen --no-dev` | `uvicorn app.main:app --port 8001` |
| `athena-worker` | `rag-api` (misma imagen) | — | `python -m app.worker` |
| `athena-frontend` | `frontend` | `node:24-alpine` con pnpm, y `nginx:alpine` | `nginx`, con `nginx.conf` propio |
| `athena-garage` | `garage` | `dxflrs/garage:v2.4.1` con `garage.toml` | `/garage server --single-node --default-bucket` |

### C-21 · Figura «Arquitectura de despliegue»  `CORRECCIÓN`

En el diagrama, la flecha **athena-worker → athena-rag-api** es incorrecta: el worker no llama a `rag-api`, trabaja directamente contra PostgreSQL, Garage y Gemini. Sí llama a **`domain-api`** por los endpoints internos (`X-Internal-Token`) para leer las horas reales y la estructura de los proyectos en las propuestas de bugs y la planificación. Sustituir esa flecha por *worker → domain-api* con la etiqueta `X-Internal-Token`.

### C-19 · §7.2 Base de datos y datos  `CORRECCIÓN`

**Texto actual:** «… probar comportamientos del RAG y medir la estabilidad en un entorno productivo real.»

**Texto nuevo (opción A, si no hay mediciones):** «… probar el comportamiento del RAG en un entorno productivo real.»

**Texto nuevo (opción B, preferible):** añadir un pequeño cuadro con tiempos medidos (indexación de la demo, latencia de `/search` y de `/assistant/query`) y conservar la frase original.

**Añadir** (honestidad técnica sobre el entorno de demostración):

> En el entorno de demostración el almacenamiento Garage es **efímero**: el entorno de Container Apps utilizado no admite volúmenes de Azure Files, de modo que los ficheros subidos se pierden al reiniciarse la réplica, mientras que sus filas en la base de datos permanecen. Una puesta en producción real requeriría un entorno con almacenamiento persistente o un servicio S3 gestionado.

---

## 8. Calidad y pruebas

### C-22 · §8.1 Pruebas unitarias y validación funcional  `CORRECCIÓN`

**Domain-API.** Sustituir «Los resultados de las pruebas muestran una calidad final del 100 % con respecto a los casos de uso incluidos en ellas.» por:

> La ejecución completa (`uv run pytest`) supera las **294 pruebas** en unos 137 segundos.

**RAG-API.** En la lista, sustituir «asistente (compactar el historial, reescritura de la pregunta)» por «asistente (recorte del historial, reescritura de la pregunta y conservación de los códigos)» y el párrafo de resultados por:

> La ejecución completa supera **327 pruebas, con una omitida y un aviso**, en unos 6 minutos. La prueba omitida es, por diseño, la variante local de la prueba de la URL prefirmada, que ya está cubierta por otra prueba específica del almacenamiento local. El aviso es una advertencia de obsolescencia de una dependencia de Google, relativa a versiones de Python posteriores (3.17), que habrá que tener en cuenta en el futuro.

**Añadir** tras ambas ejecuciones: «Que las pruebas pasen demuestra el comportamiento comprobado por ellas, no la ausencia de defectos: por eso se priorizó verificar los riesgos más altos (aislamiento entre organizaciones, permisos, integridad de datos y comportamiento determinista alrededor del LLM).»

> **Nota para la memoria (`docs/memoria/memoria.md`):** cita 235 y 268 pruebas; las cifras actuales son 294 y 327.

### C-23 · §8.2 Evaluación de las funciones de la IA  `CORRECCIÓN`

La memoria indica que las 23 preguntas **no se han ejecutado todavía** (TODO en §4.9.4 y anexo 9.6). El Word no debe darlas por realizadas. Hay dos opciones.

**Opción A (recomendada): ejecutar la batería y presentar resultados.** Texto:

> Como el comportamiento del asistente no puede comprobarse solo con pruebas deterministas, se preparó una batería de **23 preguntas** sobre los datos de demostración, cada una con la fuente que debería recuperarse. Se miden tres cosas: si las fuentes recuperadas contienen la esperada, si la respuesta contiene el dato clave correcto y, en las tres preguntas sin respuesta en la demo, si el asistente reconoce que no hay información. La batería se ejecutó con la demo cargada e indexada, con los parámetros por defecto (similitud mínima 0,6, seis fuentes). Resultados:
>
> | Indicador | Resultado |
> |---|---|
> | Fuente esperada entre las recuperadas | [X] / 20 |
> | Respuesta con el dato clave correcto | [X] / 20 |
> | Abstención correcta en preguntas sin respuesta | [X] / 3 |
> | Tiempo medio de respuesta | [X] s |
>
> Con 23 preguntas la medida es orientativa: permite comparar el comportamiento antes y después de cambiar umbrales, la reescritura de la pregunta o la fusión de resultados, pero no constituye una evaluación estadística. [Comentar los fallos más interesantes y su causa.]

*(Nota: la pregunta 16 depende de la fecha de ejecución, porque algunas tareas vencidas se generan con fechas relativas a la carga; solo AUTH-72 está garantizada.)*

**Opción B (si no hay tiempo de ejecutarla):**

> Como el comportamiento del asistente no puede comprobarse solo con pruebas deterministas, se ha preparado una batería de 23 preguntas sobre los datos de demostración (anexo), cada una con su fuente esperada. Miden el acierto de las fuentes, la corrección del dato clave y, en tres preguntas sin respuesta, que el asistente reconozca que no hay información. La ejecución sistemática de la batería queda como trabajo pendiente.

### C-24 · §8.3 Lighthouse  `AMPLIACIÓN`

**Añadir** tras la tabla de puntuaciones: «La puntuación de SEO (83) es la más baja, y [completar tras revisar las recomendaciones del informe de Lighthouse]. Es un efecto esperable en una aplicación de uso interno, tras autenticación, para la que el posicionamiento en buscadores no es un objetivo.»

---

## 9. Resultados

### C-25 · Alcance del filtrado  `CORRECCIÓN`

**Texto actual:** «… la búsqueda, el asistente y las sugerencias solo recuperan contenido de los proyectos que el usuario puede ver.»

**Texto nuevo:** «… la búsqueda, el asistente y las sugerencias solo recuperan el contenido propio de la organización y el de los proyectos que el usuario puede ver, y nunca el de otras organizaciones.»

---

## 10. Conclusiones y trabajos futuros

### C-26 · Afirmaciones a matizar  `CORRECCIÓN`

**a)** Decisiones de diseño, viñeta «El patrón RAG con citas…»

- Actual: «El patrón RAG con citas, que hace que cada sugerencia sea auditable por la persona que la recibe.»
- Nuevo: «El patrón RAG con referencias: cada sugerencia muestra las fuentes en las que se basa. En las propuestas de bugs y en la planificación las citas se validan en código y se descartan las que no existen; en el asistente las citas las genera el modelo y se devuelven las fuentes recuperadas, sin verificar que cada afirmación esté respaldada.»

**b)** «El único objetivo que se ha reducido…»

- Nuevo: «El principal objetivo que se ha reducido respecto al planteamiento inicial es el del flujo de trabajo. [Resto del párrafo.] Además, el asistente se entregó sin persistencia de conversaciones y sin *streaming* (OE11), por decisión de simplificación.»

**c)** Lección «Retirar funcionalidad también es diseño»: la frase «por simplificar y por proteger la privacidad» está sin confirmar en la memoria (hay un TODO). Confirmar la motivación real antes de mantenerla.

**d)** Detalle menor de interfaz: la descripción del rol «Propietario» de un proyecto (`projects.mappers.ts`) aún dice que gestiona «el flujo de trabajo», cuando el flujo es global y fijo. Convendría retirar esa mención.

### C-27 · Nuevo subapartado «Limitaciones conocidas»  `AMPLIACIÓN`

Añadir como **§10.3 «Limitaciones conocidas»** (y renumerar «Posibles ampliaciones» como §10.4):

> A continuación se recogen las limitaciones que se han identificado y que se han dejado fuera del alcance de este trabajo:
>
> - **Asistente sin *streaming*.** La respuesta llega completa al final de la petición; con reescritura de la pregunta se suman dos llamadas al LLM, cada una con un tiempo máximo de 180 s.
> - **Citas no validadas en el asistente.** Se pide al modelo que cite con `[n]`, pero no se comprueba que las citas existan ni que respalden cada afirmación.
> - **Transacción de base de datos abierta durante las llamadas externas.** La API mantiene la conexión durante la reescritura, el embedding y la generación; con muchas peticiones simultáneas podría agotar el pool de conexiones. El worker ya cierra la transacción antes de sus llamadas lentas.
> - **Sin límite de tasa en búsqueda y asistente.** Solo las propuestas de bugs y la planificación tienen límite por usuario y hora, mientras que cada consulta del asistente consume cuota del proveedor.
> - **Cambio de modelo de embeddings.** No hay reindexado automático; cambiarlo obliga a reindexar todo y a recalibrar los umbrales de similitud, que están ajustados a `gemini-embedding-001`.
> - **Búsqueda por palabras.** `websearch_to_tsquery` exige todas las palabras de la consulta, por lo que el componente por palabras aporta sobre todo en consultas cortas y con códigos; en preguntas largas el orden es el de la búsqueda vectorial. El idioma del texto completo está fijado a español.
> - **Worker único por proceso.** Cada worker ejecuta secuencialmente el sondeo, la indexación y las llamadas al LLM, de modo que una generación larga retrasa la indexación de ese worker; se mitiga ejecutando varios.
> - **Sesión sin *refresh token*** (8 horas y sin revocación) y **endpoints internos** (`/internal/*`) de `domain-api` alcanzables a través del ingreso público en Azure, protegidos solo por un token compartido.
> - **Almacenamiento efímero en la demo** (apartado 7.2).
> - **Privacidad y cuotas.** Las funciones de IA envían texto de la organización a la API de Gemini; en el plan gratuito Google puede usar esos datos, por lo que se requiere un plan de pago.

### C-28 · §10.3 (ahora §10.4) Posibles ampliaciones  `CORRECCIÓN`

**Texto actual** (segundo párrafo): «Aunque Athena fue diseñada a propósito para ser una plataforma en la que las funciones de inteligencia y consulta de información se limiten exclusivamente a la utilización de RAG, evitando que un LLM distorsione respuestas con información “de fuera”, …»

**Texto nuevo:**

> Athena se diseñó para que sus funciones de consulta se apoyen en el contenido de la organización recuperado mediante RAG, de modo que el asistente priorice ese contexto y reconozca cuándo falta información. Esta restricción se aplica por instrucciones al modelo, no se garantiza técnicamente: un LLM puede mezclar conocimiento general con el contexto. Reforzarla (indicando que se responda solo con el contexto, y validando las citas) sería una mejora natural. Además, este patrón tiene limitaciones cuando hay que consultar información proveniente de la base de datos (por ejemplo, información agregada, preguntas analíticas o campos no indexados).

**Texto actual** (tercer párrafo): «… acceder directamente al esquema “core” … (el RAG dejaría de necesitar su indexación).»

**Texto nuevo:**

> Por este motivo, el siguiente escalón evolutivo pasa por potenciar el asistente y convertirlo en un agente de IA. Consultaría el índice semántico únicamente para la documentación y accedería al esquema `core` de PostgreSQL mediante SQL para las entidades del dominio. Hay que tener presente que el índice de tareas, comentarios e historial **seguiría siendo necesario** para las estimaciones, la sugerencia de responsable, las propuestas de bugs, la planificación, los relacionados y las menciones; solo el asistente dejaría de depender de él. Y un agente que genere SQL debe respetar el aislamiento entre organizaciones y los permisos por proyecto que hoy se aplican en cada consulta de recuperación: requeriría un rol de base de datos de solo lectura y vistas restringidas o seguridad a nivel de fila (RLS), además de validar las consultas generadas.

Corregir también la coma final de la frase «… generación de resúmenes),» (debe terminar en punto).

---

## 11. Glosario

### C-29 · Glosario  `AMPLIACIÓN`

**§11.1 Conceptos de dominio.** Corregir los roles de proyecto: «(propietario, miembro, lector)».

**§11.2 Conceptos técnicos — añadir:**

- **Worker:** Proceso en segundo plano que ejecuta el trabajo pesado o diferido (indexar, sincronizar, generar propuestas con IA) fuera del ciclo de petición y respuesta de la API.
- **Cola de trabajos (`IngestionJob`):** Tabla de PostgreSQL en la que se registra el trabajo pendiente. Varios workers pueden tomar trabajos sin duplicarlos gracias a `FOR UPDATE SKIP LOCKED`.
- **Cursor de sincronización:** Posición (marca temporal e identificador) hasta la que el worker ha leído los cambios de una tabla.
- **Lease (concesión):** Reserva temporal de un trabajo por un worker; si este se interrumpe, el trabajo vuelve a la cola al caducar.
- **Cita:** Marca `[n]` en una respuesta que remite al fragmento de contexto usado.
- **Inyección de prompt:** Texto del contenido que intenta dar órdenes al modelo; se mitiga delimitando los datos y validando la salida.
- **Coincidencia exacta:** Fragmento que contiene literalmente un código de la consulta (por ejemplo, `ATH-12`); se prioriza y no se descarta por similitud baja.
- **Ventana de contexto y token:** Cantidad máxima de texto que admite un modelo en una petición, medida en tokens (unidades de texto, aproximadamente cuatro caracteres cada una).

**Ampliar** «Sondeo (polling)»: «Consulta periódica de un estado. En Athena se usa para detectar cambios en las tablas del dominio mediante cursores y para seguir el avance de una operación asíncrona.»

---

## 12. Bibliografía

### C-30 · Fuentes que faltan  `AMPLIACIÓN`

Conceptos centrales del trabajo que hoy no tienen referencia. Citar en §6.2, §6.3 y §6.4 y añadir a la bibliografía (completar la fecha de consulta):

- [9] Cormack, G. V., Clarke, C. L. A. y Büttcher, S. (2009). *Reciprocal rank fusion outperforms Condorcet and individual rank learning methods.* Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval, pp. 758–759. doi:10.1145/1571941.1572114
- [10] Lewis, P. et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* Advances in Neural Information Processing Systems 33. arXiv:2005.11401. (Fuente académica original de RAG, que complementa a [3].)
- [11] Kusupati, A. et al. (2022). *Matryoshka Representation Learning.* Advances in Neural Information Processing Systems 35. arXiv:2205.13147. (Reducción de dimensiones de los embeddings.)
- [12] PostgreSQL Global Development Group. *Full Text Search.* Documentación de PostgreSQL. https://www.postgresql.org/docs/current/textsearch.html [consultado el __ de diciembre de 2026].
- Para el escaneo iterativo y los índices HNSW se puede reutilizar [6] (README de pgvector).

> Atención al numerar: las citas nuevas deben insertarse en el orden de aparición en el texto, o añadirse al final con números consecutivos, y el listado de la bibliografía debe actualizarse en consecuencia.

---

## 13. Mejoras de forma

### C-31 · Erratas, figuras, índice y PDF  `FORMA`

**Erratas a corregir:**

| Donde | Dice | Debe decir |
|---|---|---|
| §2 | dependecias | dependencias |
| §2 | infrastrucura | infraestructura |
| §2 | Github | GitHub |
| §3 | diseños de arquitectura diseñadas | diseños de arquitectura diseñados |
| §4 | «OAuth2-JWT con password Flow» | «OAuth2 Password Flow con JWT» |
| §6.1 | Cada documento está tiene | Cada documento tiene |
| §6.5 | tareas en los que basarse | tareas en las que basarse |
| §6.11 | se lleva cabo | se lleva a cabo |
| §10.3 | con en el apoyo puntual | con el apoyo puntual |
| §2.1 | «tres servicios transversales indispensables» | «tres servicios transversales» (la interfaz web de Garage no es imprescindible) |

**Resto de ajustes:**

- **Figuras:** las capturas llevan pie pero no están numeradas. Numerarlas («Figura 1…») con la función de títulos de Word, y que el texto las referencie, como hace la memoria.
- **Índice:** el índice del Word muestra «6. Módulos de Inteligencia artificial», pero el título real es «Módulos de Conocimiento e IA». Actualizar todos los campos (Ctrl+A, F9) antes de exportar.
- **PDF:** regenerar `TFG_PEC3_v2.pdf` desde el Word tras los cambios y comprobar que el índice, la numeración y las figuras son correctos.
- **Nombre del documento:** guardar el Word como `TFG_PEC3_v2.docx`.
- **Cifras:** comprobar que los datos de pruebas (294 y 327) coinciden con la memoria.

---

## Lista de comprobación final

- [ ] C-04, C-06, C-07, C-09, C-11, C-16, C-17: errores factuales corregidos.
- [ ] C-08, C-09, C-10: nuevos textos técnicos de indexación, búsqueda y asistente, con los dos diagramas.
- [ ] C-14, C-15: carácter asíncrono y salvaguardas descritos.
- [ ] C-18, C-21: Dockerfiles y figura de arquitectura corregidos.
- [ ] C-22, C-23: resultados de pruebas con cifras reales y evaluación de IA ejecutada (o reformulada).
- [ ] C-26, C-27, C-28: conclusiones matizadas y limitaciones documentadas.
- [ ] C-29, C-30: glosario y bibliografía ampliados.
- [ ] C-31: erratas, figuras numeradas, índice actualizado y PDF regenerado.
- [ ] Alinear `docs/memoria/memoria.md` con los cambios (cifras de pruebas, TODO de evaluación y de motivación de la persistencia).

---

## Anexo: verificaciones realizadas

| Afirmación del documento | Comprobado en |
|---|---|
| Worker, intervalo de sondeo y ventana de solape | `rag-api/app/worker.py`; `app/core/config.py` (`sync_interval_seconds=60`, `sync_overlap_minutes=5`) |
| Indexación manual y excepciones | `rag-api/app/modules/documents/service.py` (`_add_version`, `_reindex_text`); captura de Configuración |
| Menciones sin vectores y solo tareas/comentarios | `rag-api/app/modules/mentions/service.py` |
| Relacionados: 5 tareas y 3 documentos | `config.py` (`related_tasks_limit`, `related_documents_limit`); captura del Word |
| Estimaciones: parámetros y método | `estimates/service.py`, `estimates/calculator.py`, `config.py` |
| Búsqueda híbrida, RRF, códigos | `rag-api/app/modules/search/service.py` |
| Asistente: flujo y límites | `rag-api/app/modules/assistant/service.py`, `core/llm.py` |
| Cuatro Dockerfiles y worker con la imagen de `rag-api` | `infra/deploy/*/Dockerfile`, `infra/deploy/README.md` |
| 294 y 327 pruebas | Capturas de `pytest` del Word; `tests/test_storage.py` (prueba omitida) |
| Roles y etiquetas | `rag-api/app/modules/auth/roles.py`; `frontend/.../organizations.mappers.tsx`, `projects.mappers.ts` |
| Evaluación de IA no ejecutada | `docs/memoria/memoria.md` (TODO en §4.9.4 y anexo 9.6) |
| JWT de 8 h, Python 3.14, Node 24, Garage v2.4.1 | `domain-api/app/core/config.py`, `pyproject.toml`, Dockerfiles, `docker-compose.yml` |

*No se ha verificado el contenido del PDF (se asume idéntico al Word), ni los datos de Azure (portal), ni la mayoría de capturas de pantalla de la interfaz.*
