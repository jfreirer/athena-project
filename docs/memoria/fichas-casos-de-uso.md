# Fichas de casos de uso

> Capítulo de la memoria del TFG · Actualizado: 2026-10-24
> Documentos relacionados: [casos de uso](./casos-de-uso.md) · [pantallas](./pantallas/indice.md) · [anexo de incidencias](./anexo-incidencias.md)

## Cómo leer las fichas

- Cada ficha describe un caso de uso complejo. Los casos de uso equivalentes se remiten a la ficha de su grupo.
- **Datos que introduce el usuario:** se indican por pantalla. El número (N) corresponde al marcador de campo de la pantalla indicada (por ejemplo, **PANT-05 (2)** es el campo 2 de la pantalla 05).
- Las pantallas son bocetos de baja fidelidad. Están en el [índice de pantallas](./pantallas/indice.md).
- Cuando el comportamiento actual difiere de lo esperable, la ficha lo describe tal como funciona y remite al [anexo de incidencias](./anexo-incidencias.md) (I-xx).

| Ficha | Caso de uso | Pantallas |
|---|---|---|
| [F-01](#f-01-gestionar-mi-perfil) | Gestionar mi perfil (UC-02) | PANT-02, PANT-03 |
| [F-02](#f-02-gestionar-miembros-y-equipos) | Gestionar miembros de la organización (UC-05), equipos (UC-06) y miembros del proyecto (UC-08) | PANT-04 a PANT-10, PANT-15, PANT-16 |
| [F-03](#f-03-gestionar-proyectos) | Gestionar proyectos (UC-07) | PANT-12, PANT-13 |
| [F-04](#f-04-configurar-el-flujo-de-trabajo) | Configurar el flujo de trabajo (UC-09) | PANT-17 a PANT-20 |
| [F-05](#f-05-crear-proyecto-con-planificacion-asistida-por-ia) | Crear proyecto con planificación asistida por IA (UC-10) | PANT-13, PANT-14 |
| [F-06](#f-06-gestionar-tareas) | Gestionar tareas: épicas, tareas, bugs y subtareas (UC-11), con sugerencia de estimación (UC-15) | PANT-21, PANT-24, PANT-25, PANT-28 |
| [F-07](#f-07-mover-tareas-en-el-tablero) | Mover tareas en el tablero, incluido cerrar un bug (UC-12) | PANT-22, PANT-23 |
| [F-08](#f-08-proponer-resolucion-de-un-bug) | Proponer resolución de un bug (UC-14) | PANT-26, PANT-27 |
| [F-09](#f-09-registrar-horas) | Registrar y gestionar horas (UC-17) | PANT-29 |
| [F-10](#f-10-gestionar-documentos) | Gestionar documentos (UC-19) y carpetas (UC-20) | PANT-31 a PANT-34 |
| [F-11](#f-11-buscar-semánticamente-en-el-contenido-de-la-organización) | Buscar semánticamente en el contenido de la organización (UC-21) | PANT-35 |
| [F-12](#f-12-conversar-con-el-asistente-sobre-el-contenido-de-la-organización) | Conversar con el asistente sobre el contenido de la organización (UC-22) | PANT-36 |

**Referencia adicional (caso breve sin ficha):**
- **UC-04 Gestionar organizaciones** (descrito como caso breve en `casos-de-uso.md`) se apoya en **PANT-11** (listado), **PANT-37** (crear), **PANT-38** (editar) y **PANT-39** (eliminar).

---

## F-01 Gestionar mi perfil

**Caso de uso:** UC-02 · **Actores:** todos los usuarios con sesión iniciada.

**Objetivo:** mantener al día su nombre, su correo de acceso y su contraseña.

**Precondiciones**
- El usuario tiene sesión iniciada.

**Postcondiciones**
- Los datos modificados quedan guardados.
- El nuevo correo y la nueva contraseña se usan en el siguiente inicio de sesión.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-02 | 1 | Nombre completo | No | Hasta 255 caracteres. Si se deja vacío, se muestra el correo como nombre. |
| PANT-03 | 1 | Correo electrónico | Sí | Formato de correo válido. |
| PANT-03 | 2 | Contraseña actual (para el correo) | Sí | Debe ser la contraseña correcta de la cuenta. |
| PANT-03 | 3 | Contraseña actual (para la contraseña) | Sí | Debe ser la contraseña correcta de la cuenta. |
| PANT-03 | 4 | Nueva contraseña | Sí | Entre 8 y 128 caracteres. Debe ser distinta de la actual. |
| PANT-03 | 5 | Repite la nueva contraseña | Sí | Debe coincidir con el campo 4. |

**Flujo principal: datos personales**
1. El usuario abre **Perfil** (PANT-02) y modifica su nombre completo (1).
2. Pulsa **Guardar**. La aplicación confirma «Datos actualizados».

**Flujo principal: correo**
1. En **Acceso y seguridad** (PANT-03), el usuario introduce el nuevo correo (1) y su contraseña actual (2).
2. Pulsa **Cambiar correo**. La aplicación confirma «Correo actualizado» e indica el nuevo correo de acceso.

**Flujo principal: contraseña**
1. En la misma pantalla (PANT-03), el usuario introduce su contraseña actual (3), la nueva (4) y la repite (5).
2. Pulsa **Cambiar contraseña**. La aplicación confirma «Contraseña cambiada» y limpia el formulario.

**Flujos alternativos**
- **A1. Nombre vacío:** se guarda sin nombre y la aplicación muestra el correo en su lugar.
- **A2. Mismo correo:** la aplicación muestra «Es tu correo actual» y no realiza ningún cambio.
- **A3. Contraseña actual incorrecta:** el mensaje «La contraseña no es correcta» aparece junto al campo correspondiente.
- **A4. Correo en uso:** el mensaje «Ese correo ya lo usa otra cuenta» aparece junto al campo de correo.
- **A5. Contraseña nueva igual a la actual:** el mensaje «Debe ser distinta de la actual» aparece junto al campo 4.
- **A6. Repetición no coincide:** el mensaje «Las contraseñas no coinciden» aparece junto al campo 5.
- **A7. Sin cambios:** el botón **Guardar** está desactivado.

---

## F-02 Gestionar miembros y equipos

**Casos de uso:** UC-05 (miembros de la organización), UC-06 (equipos) y UC-08 (miembros del proyecto). Los tres comparten la misma forma de trabajo: buscar, asignar y quitar.

**Actores:** administrador de organización (gestiona); miembro de organización (consulta). Administrador de proyecto (gestiona los miembros del proyecto).

**Objetivo:** dar acceso a la organización o al proyecto a las personas adecuadas, con el rol correcto, y retirarlo cuando ya no proceda.

**Precondiciones**
- El usuario tiene rol de administrador en la organización (UC-05 y UC-06) o en el proyecto (UC-08).

**Postcondiciones**
- La persona aparece en la lista correspondiente con su rol.
- Al quitar a una persona, deja de tener acceso a ese ámbito, pero su cuenta sigue existiendo.

### Variante A: miembros de la organización (UC-05)

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-05 | 1 | Correo electrónico | Sí | Formato de correo válido. |
| PANT-05 | 2 | Rol | Sí | Administrador o Miembro. Por defecto, Miembro. |
| PANT-06 | 1 | Correo electrónico | Sí | Igual que en PANT-05. |
| PANT-06 | 2 | Rol | Sí | Igual que en PANT-05. |
| PANT-06 | 3 | Nombre completo | No | Hasta 255 caracteres. |
| PANT-06 | 4 | Contraseña inicial | Sí | Entre 8 y 128 caracteres. |

**Flujo principal: añadir usuario con cuenta existente**
1. El administrador abre **Usuarios** (PANT-04) y pulsa **Añadir usuario**.
2. Introduce el correo (PANT-05 (1)) y elige el rol (PANT-05 (2)).
3. Pulsa **Añadir**. La aplicación confirma «Usuario añadido».

**Flujo principal: añadir usuario sin cuenta**
1. Como en el flujo anterior, pero el correo no corresponde a ninguna cuenta.
2. La aplicación muestra los campos **Nombre completo** y **Contraseña inicial** (PANT-06 (3) y (4)).
3. El administrador completa los campos y pulsa **Crear cuenta y añadir**.

**Flujo principal: cambiar rol o quitar a un miembro**
1. El administrador abre el detalle de un miembro (PANT-07) y elige **Hacer administrador** o **Quitar permisos de administrador**.
2. Para quitarlo, pulsa **Quitar de la organización** y confirma en PANT-08.

**Flujos alternativos**
- **A1. La persona ya pertenece a la organización:** la aplicación indica «Esa persona ya pertenece a la organización».
- **A2. Último administrador:** la aplicación no lo impide de antemano. La operación falla con el mensaje «La organización debe tener al menos un administrador» (ver I-01).
- **A3. Salir de la organización:** si el usuario se quita a sí mismo, la aplicación pide confirmación con el texto «Perderás el acceso a la organización y a sus equipos».

### Variante B: equipos (UC-06)

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-09 | 1 | Nombre | Sí | De 1 a 100 caracteres. Único en la organización. |
| PANT-09 | 2 | Descripción | No | Hasta 500 caracteres. |
| PANT-10 | 1 | Buscar usuarios | No | Búsqueda de personas de la organización para añadir al equipo. |

**Flujo principal**
1. El administrador abre **Equipos** y pulsa **Nuevo equipo** (PANT-09). Introduce nombre (1) y descripción (2).
2. En el detalle del equipo (PANT-10), busca personas (1) y pulsa **Añadir** junto a cada una.
3. Para eliminar el equipo, confirma con la advertencia de que sus miembros «seguirán en la organización».

**Flujos alternativos**
- **A4. Nombre repetido:** «Ya existe un equipo con ese nombre en la organización».
- **A5. Persona ya en el equipo:** «Esa persona ya pertenece al equipo».
- Los equipos no tienen roles: todos los miembros son iguales dentro del equipo.

### Variante C: miembros del proyecto (UC-08)

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-16 | 1 | Añadir como | Sí | Administrador, Miembro o Lector. Por defecto, Miembro. |
| PANT-16 | 2 | Buscar usuarios | No | Búsqueda de personas de la organización. |

**Flujo principal**
1. El administrador de proyecto abre **Miembros** del proyecto (PANT-15) y pulsa **Añadir miembros**.
2. Elige el rol (PANT-16 (1)), busca a la persona (2) y pulsa **Añadir**.
3. Para cambiar un rol, usa el menú **Rol en el proyecto** de la fila del miembro. La aplicación confirma «Rol actualizado».
4. Para quitar a un miembro, confirma en el diálogo «¿Quitar a {nombre} del proyecto?». Sus tareas quedan sin asignar.

**Flujos alternativos**
- **A6. Miembro de proyecto sin permisos de gestión:** no ve la columna de acciones. No puede salir del proyecto por sí mismo; debe pedírselo a un administrador (ver I-06).

---

## F-03 Gestionar proyectos

**Caso de uso:** UC-07 · **Actores:** administrador de organización (crea y elimina); administrador de proyecto (edita el suyo).

**Objetivo:** crear, actualizar y eliminar proyectos dentro de la organización.

**Precondiciones**
- El usuario es administrador de la organización (para crear o eliminar) o administrador del proyecto (para editar).

**Postcondiciones**
- El proyecto aparece en la lista de proyectos con su clave, nombre y descripción.
- Al eliminarlo, se borran sus tareas, épicas y subtareas. Sus miembros siguen en la organización.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-13 | 1 | Nombre | Sí | De 1 a 100 caracteres. Único en la organización. Se sugiere la clave a partir del nombre. |
| PANT-13 | 2 | Clave | Sí | De 2 a 10 caracteres. Empieza por letra y solo contiene letras y números. Se guarda en mayúsculas. No se puede cambiar después. |
| PANT-13 | 3 | Descripción | No | Hasta 2000 caracteres. |

**Flujo principal: crear proyecto**
1. El administrador abre **Proyectos** (PANT-12) y pulsa **Nuevo proyecto**.
2. Introduce nombre (1), clave (2) y descripción (3).
3. Pulsa **Crear**. La aplicación confirma «Proyecto creado» y muestra el mensaje «Ya puedes añadir miembros a {nombre}».

**Flujo principal: editar proyecto**
1. El administrador del proyecto abre la edición del proyecto y cambia el nombre (1) o la descripción (3).
2. La clave no se puede modificar: aparece deshabilitada con el texto «identifica las tareas del proyecto».
3. Pulsa **Guardar**. La aplicación confirma «Proyecto actualizado».

**Flujo principal: eliminar proyecto**
1. El administrador de la organización pulsa **Eliminar**.
2. La aplicación muestra la confirmación «¿Eliminar {nombre}?». Indica que se eliminarán sus épicas, tareas y subtareas, y que sus miembros seguirán en la organización.
3. Confirma. La aplicación muestra «Proyecto eliminado».

**Flujos alternativos**
- **A1. Clave repetida:** «Ya hay un proyecto con esa clave», junto al campo 2.
- **A2. Nombre repetido:** «Ya hay un proyecto con ese nombre», junto al campo 1.
- **A3. Administrador de proyecto que intenta eliminar:** la operación no está permitida. Solo el administrador de la organización puede eliminar proyectos.

---

## F-04 Configurar el flujo de trabajo

**Caso de uso:** UC-09 · **Actor:** administrador de proyecto.

**Objetivo:** definir qué estados tienen las tareas del proyecto, en qué orden aparecen como columnas, y qué cambios de estado están permitidos.

**Precondiciones**
- El usuario es administrador del proyecto.

**Postcondiciones**
- El tablero muestra los estados en el orden definido.
- Las tareas solo pueden cambiar de estado siguiendo las transiciones permitidas, para todos los usuarios (también para los administradores).
- Siempre hay un estado inicial, que es donde empiezan las tareas nuevas.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-19 | 1 | Nombre | Sí | De 1 a 50 caracteres. Único en el proyecto. |
| PANT-19 | 2 | Categoría | Sí | Pendiente, En curso o Terminado. Por defecto, En curso. |
| PANT-19 | 3 | Estado inicial | No | Marca el estado donde empiezan las tareas nuevas. |
| PANT-19 | 4 | Permitir mover desde y hacia cualquier estado | No | Solo al crear. Marcado por defecto. Si se desmarca, el estado empieza sin transiciones. |
| PANT-18 | 1 | Matriz de transiciones | — | Casillas por cada par de estados (origen → destino). |
| PANT-20 | 1 | Mover sus N tareas a | Sí, si el estado tiene tareas | Estado de destino de las tareas que se eliminan con el estado. |

**Flujo principal: crear un estado**
1. El administrador abre **Flujo de trabajo** (PANT-17) y pulsa **Nuevo estado**.
2. Introduce nombre (1), elige categoría (2) y, si procede, marca el estado inicial (3) y la opción de transiciones (4).
3. Pulsa **Crear**. La aplicación confirma «Estado creado».

**Flujo principal: definir transiciones**
1. En la pestaña de transiciones (PANT-18), marca las casillas de cada cambio permitido (1).
2. Puede usar **Permitir todas** o **Quitar todas**.
3. Pulsa **Guardar transiciones**. La aplicación confirma «Transiciones guardadas».
4. La aplicación avisa si algún estado queda sin salidas («Las tareas no podrán salir de…») o sin entradas («Ninguna tarea podrá llegar a…»).

**Flujo principal: reordenar estados**
1. En la lista de estados (PANT-17), usa las flechas **Subir** y **Bajar** de cada estado. El orden coincide con el de las columnas del tablero.

**Flujo principal: eliminar un estado**
1. El administrador elige **Eliminar** en el menú del estado. El estado inicial no se puede eliminar.
2. Si el estado tiene tareas, la aplicación obliga a elegir un destino (PANT-20 (1)). Las tareas se mueven sin comprobar las transiciones.
3. Confirma. La aplicación confirma la eliminación del estado.

**Flujos alternativos**
- **A1. Nombre repetido:** «Ya hay un estado con ese nombre en el proyecto».
- **A2. Cambiar el estado inicial:** se hace desde el menú del estado con **Marcar como inicial**. No se puede desmarcar el inicial directamente.
- **A3. Tareas que entran mientras se elimina el estado:** la aplicación pide intentarlo de nuevo («Han entrado tareas en este estado mientras tanto»).

---

## F-05 Crear proyecto con planificación asistida por IA

**Caso de uso:** UC-10 · **Actor:** administrador de organización.

**Objetivo:** crear un proyecto partiendo de una planificación propuesta por IA, a partir de proyectos parecidos de la organización, revisada y ajustada por el usuario antes de crear nada.

**Precondiciones**
- El usuario es administrador de la organización.
- La descripción del proyecto tiene al menos 50 caracteres para pedir la planificación.

**Postcondiciones**
- Si el usuario confirma, se crea el proyecto con las épicas y tareas revisadas. Las estimaciones pasan a las tareas.
- Si descarta la propuesta, no se crea nada.
- Si pulsa **Crear solo el proyecto**, se crea el proyecto sin épicas ni tareas.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-13 | 1 | Nombre | Sí | De 1 a 100 caracteres. |
| PANT-13 | 2 | Clave | Sí | De 2 a 10 caracteres, empieza por letra. |
| PANT-13 | 3 | Descripción | Sí para planificar | Al menos 50 caracteres para **Proponer planificación**. |
| PANT-14 | 1-3 | Nombre, clave y descripción del proyecto | Sí | Mismas reglas que PANT-13. |
| PANT-14 | 4 | Título de la épica | Sí | Hasta 255 caracteres. |
| PANT-14 | 5 | Descripción de la épica | No | Hasta 20000 caracteres. |
| PANT-14 | 6 | Título de la tarea | Sí | Hasta 255 caracteres. |
| PANT-14 | 7 | Estimación de la tarea | No | Formato como 8h, 1h 30m o 90m. |
| PANT-14 | 8 | Épica de la tarea | No | Entre las épicas propuestas. |
| PANT-14 | 9 | Descripción de la tarea | No | Hasta 20000 caracteres. |

**Flujo principal**
1. En **Nuevo proyecto** (PANT-13), introduce nombre (1), clave (2) y una descripción de al menos 50 caracteres (3).
2. Pulsa **Proponer planificación**. La aplicación abre la revisión de la propuesta (PANT-14).
3. Mientras se genera, la aplicación muestra el progreso: buscando proyectos parecidos, analizando sus tareas, proponiendo la planificación y calculando estimaciones.
4. El usuario revisa el proyecto (1-3), las épicas (4-5) y las tareas (6-9). Puede añadir o quitar épicas y tareas, y mover una tarea a otra épica.
5. Pulsa **Crear proyecto con esta planificación**. La aplicación confirma «Proyecto creado» con el número de épicas y tareas.

**Flujos alternativos**
- **A1. Descartar:** pulsa **Descartar** y la propuesta se elimina. No se crea nada.
- **A2. Crear sin planificación:** pulsa **Crear solo el proyecto**.
- **A3. La IA no está disponible o falla:** la aplicación muestra «No se pudo proponer una planificación» y permite crear el proyecto sin planificación.
- **A4. Demasiadas propuestas en poco tiempo:** la aplicación indica que se ha alcanzado el límite y que se reintente más tarde.
- **A5. Nombre o clave repetidos:** el mensaje aparece junto al campo correspondiente en PANT-14.

**Nota:** la planificación no incluye miembros ni flujo de trabajo. Esos datos se configuran después (F-02 y F-04).

---

## F-06 Gestionar tareas

**Caso de uso:** UC-11 · **Actor:** miembro de proyecto (y administrador de proyecto).
**Variante:** UC-15 Sugerir estimación.

**Objetivo:** registrar el trabajo del proyecto como épicas, tareas, bugs y subtareas, con sus datos, y mantenerlo actualizado.

**Precondiciones**
- El usuario es miembro del proyecto.
- Para asignar una tarea, la persona responsable debe ser miembro del proyecto.

**Postcondiciones**
- La tarea aparece en el backlog, en el tablero y en la épica a la que pertenece, si tiene una.
- Los cambios quedan registrados en la actividad de la tarea.
- Al eliminar una tarea, se eliminan sus subtareas y, si tiene horas, también se pierden esas horas.

**Datos que introduce el usuario (crear o editar)**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-24 | 1 | Tipo | Sí | Tarea, Bug o Épica. Por defecto, Tarea. |
| PANT-24 | 2 | Título | Sí | De 1 a 255 caracteres. |
| PANT-24 | 3 | Descripción | No | Hasta 20000 caracteres. |
| PANT-24 | 4 | Severidad (solo bug) | Sí | Bloqueante, Crítica, Mayor, Menor o Trivial. Por defecto, Mayor. |
| PANT-24 | 5 | Pasos para reproducir (solo bug) | No | Hasta 20000 caracteres. |
| PANT-24 | 6 | Entorno (solo bug) | No | Hasta 255 caracteres. |
| PANT-24 | 7 | Versión afectada (solo bug) | No | Hasta 50 caracteres. |
| PANT-24 | 8 | Estado | No | Estados del flujo de trabajo. Por defecto, el inicial. |
| PANT-24 | 9 | Prioridad | Sí | Urgente, Alta, Media o Baja. Por defecto, Media. |
| PANT-24 | 10 | Responsable | No | Miembro del proyecto o «Sin asignar». |
| PANT-24 | 11 | Fecha límite | No | Fecha, o sin fecha. |
| PANT-24 | 12 | Estimación | No | Formato como 8h, 1h 30m o 90m. Solo para tareas y bugs. |
| PANT-24 | 13 | Épica | No | Una de las épicas del proyecto. Solo para tareas y bugs. |
| PANT-25 | 1-8 | Mismos campos que PANT-24 (edición en la propia ficha) | — | Se guardan al salir del campo o al pulsar **Guardar**. El tipo no se puede cambiar. |
| PANT-25 | 9 | Nueva subtarea | No | Solo título, hasta 255 caracteres. Se añade con Intro. |
| PANT-28 | — | Sugerencia de estimación | — | Muestra la estimación y las tareas parecidas en que se basa. El usuario pulsa **Usar** para rellenar el campo 12. |

**Flujo principal: crear tarea**
1. En el backlog (PANT-21), el usuario pulsa **Nueva tarea** y se abre el formulario (PANT-24).
2. Elige el tipo (1), escribe el título (2) y, opcionalmente, la descripción (3).
3. Si es un bug, completa severidad (4) y los datos del bug (5-7).
4. Completa estado (8), prioridad (9), responsable (10), fecha límite (11), estimación (12) y épica (13) si procede.
5. Pulsa **Crear**. La aplicación confirma «Tarea creada» (o «Bug creado», o «Épica creada»).

**Flujo principal: sugerir estimación (UC-15)**
1. Mientras crea o edita una tarea, el usuario escribe el título y pulsa **Sugerir** junto a la estimación (PANT-28).
2. La aplicación muestra la estimación, el rango, el nivel de confianza y las tareas parecidas ya terminadas, con su estimación frente al tiempo real.
3. El usuario pulsa **Usar** para rellenar el campo. La estimación se guarda solo cuando el usuario guarda la tarea.

**Flujo principal: editar tarea**
1. El usuario abre la tarea (PANT-25) y modifica el campo que necesite.
2. La aplicación guarda cada cambio y lo registra en la actividad.

**Flujo principal: eliminar tarea**
1. El usuario abre el menú **Más acciones** y elige **Eliminar**.
2. La aplicación muestra «¿Eliminar {identificador}?» con el número de subtareas y de horas que se perderán.
3. Confirma. La aplicación muestra «Tarea eliminada».

**Flujos alternativos**
- **A1. Épica con tareas:** al eliminarla, sus tareas se conservan y quedan fuera de cualquier épica. La confirmación lo indica.
- **A2. Responsable que no es miembro del proyecto:** la aplicación muestra «El responsable debe participar en el proyecto».
- **A3. Estimación con formato incorrecto:** la aplicación pide un formato válido, como 8h o 1h 30m.
- **A4. Tarea eliminada por otro usuario:** la aplicación pide recargar la página.
- **A5. Subtarea rápida:** se crea escribiendo el título y pulsando Intro. No se piden más datos.
- **A6. Pasar a un estado sin transición permitida:** la aplicación muestra «El flujo de trabajo no permite pasar de «X» a «Y»» (ver F-04).

---

## F-07 Mover tareas en el tablero

**Caso de uso:** UC-12 · **Actor:** miembro de proyecto.

**Objetivo:** cambiar el estado de una tarea arrastrándola entre columnas, cuando el flujo de trabajo lo permite.

**Precondiciones**
- El usuario es miembro del proyecto.
- La tarea está en un estado desde el que existen transiciones permitidas.

**Postcondiciones**
- La tarea queda en el nuevo estado y el cambio aparece en su actividad.
- Si la tarea es un bug que pasa a un estado terminado, se han tenido en cuenta los datos de resolución indicados.

**Datos que introduce el usuario (solo al cerrar un bug)**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-23 | 1 | Resolución | No | Corregido, Duplicado, No se puede reproducir, No se corregirá, Funciona según lo previsto o «Sin indicar». Por defecto, Corregido. |
| PANT-23 | 2 | Versión corregida | No | Hasta 50 caracteres. Por ejemplo, 2.3.1. |
| PANT-23 | 3 | Causa raíz | No | Hasta 10000 caracteres. |
| PANT-23 | 4 | Solución aplicada | No | Hasta 10000 caracteres. |

**Flujo principal**
1. En el tablero (PANT-22), el usuario arrastra una tarjeta a otra columna.
2. Mientras la tarjeta se arrastra, las columnas a las que se puede mover quedan resaltadas. Las demás no admiten la tarjeta.
3. Al soltarla, la tarea cambia de estado.

**Flujo principal: cerrar un bug**
1. Si la tarjeta es un bug y la columna de destino es terminada, aparece el diálogo «¿Cómo se resolvió?» (PANT-23).
2. El usuario completa resolución (1), versión corregida (2), causa raíz (3) y solución aplicada (4). Todo es opcional.
3. Pulsa **Guardar y cerrar** para cerrar el bug con los datos, o **Cerrar sin documentar** para cerrarlo sin datos.
4. Pulsa **Cancelar** para no cambiar nada.

**Flujos alternativos**
- **A1. Columna no permitida:** la tarjeta no se puede soltar ahí.
- **A2. Cambio rechazado por el servidor:** la aplicación muestra el mensaje «El flujo de trabajo no permite pasar de «X» a «Y»» y la tarea conserva su estado anterior.
- **A3. Cerrar un bug desde la lista de subtareas:** el cambio de estado no abre el diálogo de resolución. El bug se cierra sin documentar (ver I-04).

---

## F-08 Proponer resolución de un bug

**Caso de uso:** UC-14 · **Actor:** miembro de proyecto.

**Objetivo:** recibir propuestas de cómo resolver un bug, basadas en bugs parecidos que ya se resolvieron, con los bugs de referencia a la vista.

**Precondiciones**
- El bug no está resuelto.
- El usuario puede editar la tarea.
- Para que las propuestas sean útiles, los bugs anteriores deben tener documentada su resolución (F-07, PANT-23).

**Postcondiciones**
- Las propuestas quedan guardadas en la pestaña **Propuestas** del bug, con su historial y quién las pidió.
- El usuario puede valorar cada propuesta como útil o no útil.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-27 | 1 | Valoración | No | Útil o No útil. Opcional por propuesta. |

**Flujo principal**
1. El usuario abre el bug (PANT-26) y entra en la pestaña **Propuestas** (PANT-27).
2. Pulsa **Proponer resolución**.
3. La aplicación muestra el progreso: en cola, buscando bugs parecidos, leyendo cómo se resolvieron y redactando las propuestas.
4. Cada propuesta muestra su título, su nivel de confianza, la causa probable, los pasos y los bugs en que se basa, con su porcentaje de parecido.
5. El usuario valora cada propuesta como **Útil** o **No útil** (1).

**Flujos alternativos**
- **A1. Sin bugs parecidos resueltos:** la aplicación lo indica y explica que las propuestas mejorarán cuando se documenten más resoluciones.
- **A2. Bugs de referencia sin resolución documentada:** se muestran marcados como «Resolución no documentada».
- **A3. Generación fallida:** la aplicación muestra «No se pudieron generar propuestas» y, si existen, los bugs parecidos.
- **A4. Bug ya resuelto:** la aplicación indica «Este bug ya está resuelto» y no ofrece pedir propuestas.
- **A5. Demasiadas peticiones:** la aplicación indica que se ha alcanzado el límite de la última hora y pide intentarlo más tarde.
- **A6. Servicio no disponible:** «Las propuestas no están disponibles en este momento».
- **A7. Regenerar:** con propuestas previas, el botón **Regenerar** pide una nueva ronda. Las anteriores se conservan en el historial.
- **A8. Sin acción de aplicar:** la propuesta no se aplica automáticamente al bug. Si el usuario decide usarla, debe copiarla manualmente a los campos de resolución o a su flujo de trabajo (ver I-07 en el anexo).

---

## F-09 Registrar horas

**Caso de uso:** UC-17 · **Actor:** miembro de proyecto.

**Objetivo:** registrar el tiempo dedicado a una tarea, corregirlo o eliminarlo, para comparar lo estimado con lo real.

**Precondiciones**
- El usuario es miembro del proyecto.
- La tarea no es una épica (las épicas no admiten horas directas).

**Postcondiciones**
- El registro aparece en la pestaña **Tiempo** de la tarea, en el informe de horas del proyecto (UC-18) y en la estimación frente a lo realizado.
- Solo el autor del registro o un administrador del proyecto puede editarlo o eliminarlo.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-29 | 1 | Tiempo | Sí | Formatos como 1h 30m, 1.5h, 90m o 2. Entre 1 minuto y 24 horas. |
| PANT-29 | 2 | Día | Sí | Por defecto, hoy. No puede ser futuro. |
| PANT-29 | 3 | Comentario | No | Hasta 500 caracteres. |

**Flujo principal: registrar horas**
1. En la pestaña **Tiempo** de la tarea (PANT-25), el usuario pulsa **Registrar horas**.
2. Introduce el tiempo (1), el día (2) y, si quiere, un comentario (3).
3. Pulsa **Registrar**. La aplicación confirma «Horas registradas».

**Flujo principal: editar o eliminar un registro**
1. En la fila del registro, el usuario elige **Editar** o **Eliminar**.
2. Al eliminar, la aplicación pide confirmación con la duración y el día del registro.
3. La aplicación confirma «Registro actualizado» o «Registro eliminado».

**Flujos alternativos**
- **A1. Tiempo fuera de rango:** «Máximo 24 horas por registro», o «Escribe una duración como 1h 30m, 1.5h o 90m».
- **A2. Día futuro:** «No se pueden registrar horas en días futuros».
- **A3. Registro de otra persona:** la aplicación indica que solo su autor o un administrador del proyecto puede cambiarlo.
- **A4. Épica:** la opción **Registrar horas** no aparece.

---

## F-10 Gestionar documentos

**Casos de uso:** UC-19 (documentos) y UC-20 (carpetas). **Actores:** miembro de organización (lee los de la organización); administrador de organización (escribe los de la organización); visor de proyecto (lee los del proyecto y de sus tareas); miembro de proyecto (escribe los del proyecto y de sus tareas).

**Objetivo:** guardar la documentación de la organización, de cada proyecto y de cada tarea, organizada en carpetas y con versiones.

**Precondiciones**
- El usuario tiene permiso de lectura en el ámbito, y de escritura para subir, editar o eliminar.

**Postcondiciones**
- El documento aparece en su carpeta, con su estado de procesamiento.
- Cada nueva versión sustituye a la anterior en la vista principal y conserva el historial de versiones.
- Un documento procesado correctamente pasa a estar disponible para la búsqueda (F-11) y el asistente (F-12).

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-32 | 1 | Fichero | Sí | PDF, Word, Excel, PowerPoint, Markdown, texto o CSV. Máximo 50 MB. |
| PANT-32 | 2 | Título | No | Hasta 255 caracteres. Por defecto, el nombre del fichero sin extensión. |
| PANT-32 | 3 | Descripción | No | Hasta 5000 caracteres. |
| PANT-32 | 4 | Carpeta | No | Sin carpeta, o una carpeta del ámbito. Por defecto, la carpeta en la que se navega. No aparece en las tareas. |
| PANT-33 | 1 | Título | Sí | Hasta 255 caracteres. |
| PANT-33 | 2 | Descripción | No | Hasta 5000 caracteres. |
| PANT-33 | 3 | Carpeta | No | Mover el documento a otra carpeta o a la raíz. |
| PANT-33 | 4 | Nueva versión | Sí, si se sube | Fichero con las mismas reglas que PANT-32 (1). |
| PANT-34 | 1 | Nombre | Sí | Hasta 255 caracteres. |
| PANT-34 | 2 | Carpeta padre | No | Raíz o una carpeta destino del mismo ámbito. No puede ser la propia carpeta ni una subcarpeta suya. |

**Flujo principal: subir documento**
1. El usuario abre **Documentos** (PANT-31) del ámbito y pulsa **Subir documento**.
2. Elige el fichero (1). Opcionalmente, define título (2), descripción (3) y carpeta (4).
3. Pulsa **Subir**. La aplicación confirma «Documento subido» e indica que se está procesando.

**Flujo principal: estado de procesamiento**
1. Tras subirlo, el documento aparece como **En cola** y después **Procesando**.
2. Si el fichero no se puede leer (dañado, protegido o escaneado sin texto), aparece **Error al procesar**. Al pasar el ratón por el estado se explica el motivo.
3. Cuando termina, el documento no muestra ningún estado.

**Flujo principal: nueva versión**
1. En el menú del documento, el usuario elige **Subir nueva versión** (no disponible mientras el documento se procesa).
2. Elige el fichero (PANT-33 (4)). La aplicación confirma «Nueva versión subida».
3. Las versiones anteriores se conservan. La versión que usa la búsqueda aparece marcada como **En búsqueda**.

**Flujo principal: editar, mover y eliminar**
1. En **Editar documento** (PANT-33), el usuario cambia título (1), descripción (2) o carpeta (3) y pulsa **Guardar**.
2. Para eliminar un documento, confirma «¿Eliminar {título}?». Se eliminan todas sus versiones.
3. Para crear una carpeta (PANT-34), introduce el nombre (1) y, opcionalmente, la carpeta padre (2), y pulsa **Guardar**.
4. Para renombrar o mover una carpeta, usa el mismo diálogo desde su menú y cambia el nombre (1) o la carpeta padre (2).
5. Solo se pueden eliminar carpetas vacías.

**Flujo principal: buscar en la lista**
1. El usuario escribe en **Buscar documentos** (PANT-31 (1)). La búsqueda compara el texto con el título y la descripción, en todas las carpetas.

**Flujos alternativos**
- **A1. Fichero demasiado grande:** «El fichero supera 50 MB».
- **A2. Tipo no admitido:** «Tipo de fichero no admitido».
- **A3. Mismo contenido que la versión actual:** «El fichero es igual que la versión actual».
- **A4. Nombre de carpeta repetido, destino no válido o carpeta no vacía:** «Ya hay una carpeta con ese nombre aquí», «No puedes mover una carpeta dentro de sí misma» o «La carpeta no está vacía».
- **A5. Sin permiso de escritura:** las acciones de subir, editar y eliminar no aparecen. Solo se puede consultar y descargar.
- **A6. Descargar:** el usuario pulsa el título o **Descargar**. La aplicación abre el fichero en una pestaña nueva.

**Nota:** los documentos de una tarea no tienen carpetas.

---

## F-11 Buscar semánticamente en el contenido de la organización

**Caso de uso:** UC-21 · **Actor:** miembro de organización.
**Estado:** **implementado**.

**Objetivo:** encontrar información relevante en documentación y datos de trabajo de la organización, aunque la consulta no use las mismas palabras.

**Precondiciones**
- El usuario es miembro de la organización.
- Hay contenido procesado disponible.

**Postcondiciones**
- La búsqueda no modifica ningún dato.
- Devuelve una lista de fragmentos ordenados por similitud, con su metadato de origen.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-35 | 1 | Consulta (`query`) | Sí | Texto libre de 1 a 4000 caracteres. |
| PANT-35 | 2 | Tipos de fuente (`source_types`) | No | `document`, `project`, `task`, `comment`, `task_history`. Por defecto, todos. |
| PANT-35 | 3 | Proyecto (`project_id`) | No | Limita la búsqueda a un proyecto visible. |
| PANT-35 | 4 | Límite (`limit`) | No | De 1 a 50. Por defecto, 10. |

**Flujo principal**
1. El usuario abre la pantalla **Búsqueda** (`/search`, PANT-35) e introduce la consulta (1).
2. Opcionalmente ajusta filtros por tipo de fuente (2), proyecto (3) y límite de resultados (4).
3. La aplicación llama a `POST /search`; la API convierte la consulta en embedding y devuelve resultados ordenados por similitud.
4. La interfaz muestra cada resultado con su similitud, origen y enlace de navegación a proyecto, tarea o documentación.

**Flujos alternativos**
- **A1. Sin resultados:** la API devuelve una lista vacía.
- **A2. Proyecto no visible para el usuario:** la API responde 404.
- **A3. Servicio de embeddings no disponible:** la API responde 503.

**Diferencia con la búsqueda de F-10:** la búsqueda de la pantalla de documentos (F-10) busca el texto escrito dentro del título y la descripción de los documentos. La búsqueda de esta ficha compara el significado de la consulta con el contenido, y también cubre tareas, comentarios e historial.

---

## F-12 Conversar con el asistente sobre el contenido de la organización

**Caso de uso:** UC-22 · **Actor:** miembro de organización.
**Estado:** **implementado**.

**Objetivo:** hacer preguntas en lenguaje natural sobre el contenido de la organización y recibir respuestas con fuentes recuperadas.

**Precondiciones**
- El usuario es miembro de la organización.
- Existe contenido indexado (documentos y/o datos de trabajo).

**Postcondiciones**
- La conversación y sus mensajes quedan guardados en el historial del usuario.
- Cada respuesta guarda y muestra las fuentes recuperadas de la consulta.

**Datos que introduce el usuario**

| Pantalla | N | Campo | Obligatorio | Reglas |
|---|---|---|---|---|
| PANT-36 | 1 | Pregunta (`Pregunta al asistente sobre documentos, tareas o comentarios...`) | Sí | Texto libre de 1 a 4000 caracteres. Se envía con `Enviar`. |
| PANT-36 | 2 | `Limitar al proyecto` | No | Si se activa, obliga a seleccionar un proyecto visible antes de enviar. |
| PANT-36 | 3 | Proyecto (`Selecciona un proyecto`) | Condicional | Visible solo si (2) está activo. Si queda vacío, se muestra `Selecciona un proyecto para continuar.` |
| PANT-36 | 4 | `Renombrar conversacion` | No | Abre edición del título (`Nombre de la conversacion`, máximo 160) y permite `Guardar` o `Cancelar`. |
| PANT-36 | 5 | `Regenerar ultima respuesta` | No | Repite la última pregunta de usuario en la misma conversación. |
| PANT-36 | 6 | `Eliminar conversacion` | No | Abre confirmación (`¿Eliminar conversacion?`) y, al confirmar, borra conversación y mensajes. |

**Flujo principal**
1. El usuario abre el asistente (`/assistant`, PANT-36), ve `Conversaciones` y pulsa `Nueva conversacion` o selecciona una existente del listado paginado.
2. Escribe la pregunta (1). Opcionalmente activa (2) y elige proyecto (3).
3. Pulsa `Enviar`. La aplicación guarda el mensaje del usuario y añade la respuesta del asistente en la misma conversación.
4. Cada respuesta muestra sus fuentes como etiquetas enlazables cuando hay proyecto, tarea o documento asociado.
5. El usuario puede seguir la conversación, usar `Renombrar conversacion` (4), `Regenerar ultima respuesta` (5) o `Eliminar conversacion` (6).

**Flujos alternativos**
- **A1. Limitar al proyecto sin proyecto seleccionado:** no se permite enviar la pregunta y se muestra `Selecciona un proyecto para continuar.`.
- **A2. Sin fuentes suficientes:** el asistente intenta indicarlo en el texto; no hay validación estricta de citas en backend.
- **A3. Servicio no disponible:** se muestra un aviso y el resto de la aplicación sigue funcionando.
- **A4. Regenerar:** se crea una nueva respuesta para la última pregunta; el historial anterior se conserva.
- **A5. Eliminar conversación:** se muestra confirmación y, al aceptar, se borran conversación y mensajes asociados.

**Nota:** el asistente consulta un índice unificado (documentos, proyectos, tareas, comentarios e historial), distinto de los comentarios entre personas.
