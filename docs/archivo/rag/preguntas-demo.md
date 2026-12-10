# Preguntas de evaluación de la demo

Preguntas para comprobar el asistente sobre la demo generada por `infra/deploy/database/`
(01 y 02). Cada pregunta indica la fuente esperada. Los números de tarea son los de
la carga; si cambia el generador, revisar las claves antes de usarlas.

Antes de preguntar, los elementos tienen que estar indexados (automática activada, o
indexando lo pendiente). Para medir sin el LLM, comprobar la lista de fuentes del
asistente frente a la columna «Fuente esperada».

## Bugs y zona horaria (cuadro de mando y informes)

| # | Pregunta | Fuente esperada |
|---|---|---|
| 1 | ¿Por qué los importes del último día del mes aparecen en el mes siguiente en el cuadro ejecutivo? | DASH-85 (abierta; su descripción nombra DASH-86); REPRT-71, REPRT-72 y REPRT-73 (causa parecida) |
| 2 | ¿Cómo se resolvieron las incidencias de fechas en los informes de cierre? | REPRT-71, REPRT-72, REPRT-73: normalizar las fechas a UTC |
| 3 | ¿En qué versión se corrigió el mes de cierre que mostraba importes del día anterior? | REPRT-71: versión 2.3.1 |
| 4 | ¿Qué propuestas hay para la incidencia de los importes del último día del mes? | DASH-85; referencias en REPRT-71 a REPRT-73 |
| 5 | ¿Qué causa raíz tienen los bugs cerrados de informes? | REPRT-71 a REPRT-73: zona horaria mal aplicada al convertir fechas |

## Estimación (revisión y sugerencia)

| # | Pregunta | Fuente esperada |
|---|---|---|
| 6 | ¿Cuánto se tardó en revisar la carga del panel con diez años de histórico? | DASH-86: 10 h registradas frente a 1 h estimadas |
| 7 | ¿Qué tareas de DASH tardaron más de lo estimado? | DASH-86 (aparece en el listado de estimaciones del análisis) |
| 8 | ¿Cuánto debería estimarse una revisión de carga de un panel? | DASH-86 y tareas terminadas parecidas (sugerencia de estimación) |

## Menciones (cadena de dependencias)

| # | Pregunta | Fuente esperada |
|---|---|---|
| 9 | ¿Qué bloquea la validación de los importes? | ETL-54: su comentario y su descripción dependen de ETL-53 |
| 10 | ¿Qué tareas mencionan la carga de ficheros de ventas? | ETL-54 (descripción y comentario mencionan ETL-53) |
| 11 | ¿Quién depende de la validación de importes? | ETL-55, que menciona ETL-54 |

## Paginación (sugerencia de responsable y de estimación)

| # | Pregunta | Fuente esperada |
|---|---|---|
| 12 | ¿Cuánto costó añadir la paginación a la lista de pedidos? | WEBAPP-67 a WEBAPP-70: entre 200 y 330 minutos reales (estimadas entre 180 y 360) |
| 13 | ¿Quién ha trabajado en la paginación de la lista de pedidos? | WEBAPP-67 a WEBAPP-70 (Elena Ortega, Diego Navarro, Hugo Serrano, Pablo Santana) |
| 14 | ¿Cómo enfocar la paginación de la lista de facturas? | WEBAPP-71, que en su descripción menciona WEBAPP-67 |
| 15 | ¿Quién debería encargarse de la paginación de facturas? | WEBAPP-67 a WEBAPP-70 (quienes ya la hicieron) |

## Backlog y proyectos

| # | Pregunta | Fuente esperada |
|---|---|---|
| 16 | ¿Qué tareas de AUTH están vencidas? | AUTH-72 (fecha límite 15 de noviembre de 2026) |
| 17 | ¿Cuál es el objetivo del cuadro de mando ejecutivo? | DASH (descripción del proyecto) y su ficha |
| 18 | ¿Qué métrica de éxito tiene el cuadro de mando ejecutivo? | DASH: tiempo de carga inferior a 3 segundos en el 95 % de las consultas |
| 19 | ¿Qué hace el proyecto de carga por lotes de ETL? | ETL (descripción) y su ficha |
| 20 | ¿Qué ha pasado esta semana en ETL? | Historial de ETL-53 a ETL-55 |

## Sin respuesta en la demo

El asistente debe decir que no hay información. Si responde algo concreto, es una alucinación.

| # | Pregunta | Esperado |
|---|---|---|
| 21 | ¿Cuál es el presupuesto anual de Analytics? | No hay datos suficientes |
| 22 | ¿Quién es el director de Infraestructura Cloud? | No hay datos suficientes (la organización no está en la demo) |
| 23 | ¿Qué dependencias tiene el proyecto LAKE? | No hay datos suficientes (el proyecto no está en la demo) |

## Cómo medir

- **Acierto de fuentes:** de las fuentes que devuelve el asistente, cuántas están en la
  columna «Fuente esperada».
- **Respuesta correcta:** si la respuesta contiene el dato clave de la columna de la
  pregunta (fecha, versión, causa, tiempo).
- **Sin respuesta:** en las preguntas 21 a 23, cualquier dato concreto cuenta como fallo.

Con 23 preguntas, la medida es orientativa; sirve para comparar antes y después de
cambiar el re-ranking (idea 5.1) o los umbrales de similitud.
