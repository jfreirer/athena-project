# Casos de uso y actores

> Capítulo de la memoria del TFG · Actualizado: 2026-10-24
> Documentos relacionados: [alcance y objetivos](./alcance-y-objetivos.md) · [fichas](./fichas-casos-de-uso.md) · [pantallas](./pantallas/indice.md) · [diagrama](./casos-de-uso.drawio) · [anexo de incidencias](./anexo-incidencias.md)

## 1. Criterios

- Un caso de uso es **una meta del usuario que le aporta valor** («mover una tarea a Hecho», «proponer cómo resolver un bug»). No es una operación técnica («insertar fila», «validar token») ni un paso de una pantalla.
- Describe **lo que el usuario hace y ve**, no cómo lo resuelve el sistema. Las decisiones internas están en el [diseño técnico](../design/diseno-tecnico.md).
- **Mantenimiento de entidades:** alta, baja, modificación y listado se agrupan en un solo caso de uso llamado «Gestionar…».
- **Fichas:** solo tienen ficha los casos de uso complejos. Los equivalentes se remiten a la ficha de su grupo.
- **Estado:** los casos de uso de este capítulo están implementados salvo los marcados como **parciales**.

## 2. Actores

| Actor | Hereda de | Descripción |
|---|---|---|
| Superadministrador | Administrador de organización | Administra la plataforma y las organizaciones. |
| Administrador de organización | Project Manager | Gestiona la organización: miembros, equipos y proyectos. Tiene rol de propietario en todos sus proyectos. |
| Project Manager | Miembro | Rol `member` de la organización. Crea proyectos (y es propietario de los que crea) y consulta la organización: sus usuarios, equipos y documentación. Ve todos los proyectos de la organización, en modo lectura donde no tiene rol, y la búsqueda y el asistente trabajan sobre todos ellos. |
| Miembro | — | Rol `contributor` de la organización, el más bajo. Ve su espacio de trabajo (Inicio y los proyectos en los que participa) y crea y edita tareas en ellos. Lee la documentación de la organización y usa la búsqueda y el asistente sobre ella y sobre el contenido de sus proyectos. No crea proyectos, no gestiona personas ni flujos de trabajo de un proyecto y no ve usuarios ni equipos. |
| Propietario del proyecto | Miembro de proyecto | Gestiona el proyecto: datos, miembros y flujo de trabajo. |
| Miembro de proyecto | Visor de proyecto | Trabaja en el proyecto: tareas, horas, documentos y propuestas de IA. |
| Visor de proyecto | — | Consulta el proyecto sin modificarlo. |

En el diagrama, cada actor hereda los casos de uso de su padre. Los casos de uso de cuenta (sesión, perfil) se aplican a todos los usuarios con sesión iniciada, aunque en el diagrama se dibujen solo en el nivel en que aparecen por primera vez.

## 3. Casos de uso

| ID | Caso de uso | Actores | Estado | Tratamiento |
|---|---|---|---|---|
| UC-01 | Iniciar y cerrar sesión | Todos | Implementado | Breve (4.1) |
| UC-02 | Gestionar mi perfil | Todos | Implementado | Ficha F-01 |
| UC-03 | Cambiar de organización | Todos con más de una organización | Implementado | Breve (4.1) |
| UC-04 | Gestionar organizaciones | Superadministrador | Implementado | Breve (4.3) |
| UC-05 | Gestionar miembros de la organización | Administrador de organización (el miembro solo consulta) | Implementado | Ficha F-02 |
| UC-06 | Gestionar equipos | Administrador de organización (el miembro solo consulta) | Implementado | Variante en F-02 |
| UC-07 | Gestionar proyectos | Administrador de organización (crea y elimina); Project Manager (crea; el creador queda como propietario del proyecto); propietario del proyecto (edita el suyo) | Implementado | Ficha F-03 |
| UC-08 | Gestionar miembros del proyecto | Propietario del proyecto | Implementado | Variante en F-02 |
| UC-09 | Configurar el flujo de trabajo | Propietario del proyecto | Implementado | Ficha F-04 |
| UC-10 | Crear proyecto con planificación asistida por IA | Administrador de organización | Implementado | Ficha F-05 |
| UC-11 | Gestionar tareas (épicas, tareas, bugs y subtareas) | Miembro de proyecto | Implementado | Ficha F-06 |
| UC-12 | Mover tareas en el tablero | Miembro de proyecto | Implementado | Ficha F-07 (incluye cerrar un bug) |
| UC-13 | Consultar backlog, tablero y detalle de tarea | Visor de proyecto | Implementado | Breve (4.2) |
| UC-14 | Proponer resolución de un bug | Miembro de proyecto | Implementado | Ficha F-08 |
| UC-15 | Sugerir estimación de una tarea | Miembro de proyecto | Implementado | Variante en F-06 |
| UC-16 | Gestionar comentarios | Visor (lee); miembro de proyecto (escribe) | Implementado | Breve (4.2) |
| UC-17 | Registrar y gestionar horas | Miembro de proyecto | Implementado | Ficha F-09 |
| UC-18 | Consultar el informe de horas | Visor de proyecto | Implementado | Breve (4.2) |
| UC-19 | Gestionar documentos | Miembro y Project Manager (leen los de la organización); administrador de organización (escribe los de la organización); visor (lee los del proyecto); miembro de proyecto (escribe los del proyecto) | Implementado | Ficha F-10 |
| UC-20 | Gestionar carpetas de documentos | Igual que UC-19 | Implementado | Variante en F-10 |
| UC-21 | Buscar semánticamente en el contenido de la organización | Administrador, Project Manager (todos los proyectos), Miembro (solo los suyos) | Implementado | Ficha F-11 |
| UC-22 | Conversar con el asistente sobre el contenido de la organización | Administrador, Project Manager (todos los proyectos), Miembro (solo los suyos) | Implementado | Ficha F-12 |

Total: 22 casos de uso. Fichas completas: 12 (F-01 a F-12).

## 4. Casos de uso breves

Se describen aquí porque su flujo es evidente y una ficha no aportaría información.

### 4.1 Acceso

- **UC-01 Iniciar y cerrar sesión.** El usuario introduce su correo y su contraseña, y accede a la aplicación. Puede cerrar sesión. Si los datos no son correctos, la aplicación lo indica y no permite el acceso (ver I-02 en el [anexo](./anexo-incidencias.md) sobre cuentas desactivadas). Pantalla: **PANT-01**.
- **UC-03 Cambiar de organización.** Un usuario que pertenece a varias organizaciones elige en el selector de la barra lateral la organización con la que quiere trabajar. Los proyectos, miembros, equipos y documentos mostrados pasan a ser los de esa organización. No tiene pantalla propia: es un control de la barra lateral.

### 4.2 Consulta y seguimiento

- **UC-13 Consultar backlog, tablero y detalle de tarea.** El usuario ve las épicas, tareas y bugs de un proyecto en forma de lista (backlog) o de columnas por estado (tablero), aplica filtros y abre cualquier tarea para ver su información, sus pestañas (bug, propuestas, subtareas, tiempo, actividad y documentos). Pantallas: **PANT-21** (backlog), **PANT-22** (tablero), **PANT-25** (detalle de tarea).
- **UC-16 Gestionar comentarios.** El usuario escribe comentarios en el proyecto o en una tarea y puede editar o borrar los suyos. Los comentarios de una tarea aparecen en su pestaña de actividad. No tiene pantalla propia: es la pestaña **Comentarios** del proyecto y la pestaña de actividad de la tarea.
- **UC-18 Consultar el informe de horas.** El usuario elige un periodo y ve las horas registradas en el proyecto. Pantalla: **PANT-30**.

### 4.3 Plataforma

- **UC-04 Gestionar organizaciones.** El superadministrador lista, crea, edita y elimina organizaciones de la plataforma. Al crear o editar define nombre y, opcionalmente, un dominio único. La eliminación solo está disponible para organizaciones vacías. Pantallas: **PANT-11** (listado), **PANT-37** (crear), **PANT-38** (editar), **PANT-39** (eliminar).

## 5. Exclusiones

| Elemento | Motivo |
|---|---|
| Dashboard de inicio | Hoy es un marcador de posición sin contenido. Se mencionará como trabajo futuro. |
| Configuración de la organización como pantalla propia | No existe aún una pantalla funcional propia para la configuración general de la organización. Se recoge en el [anexo](./anexo-incidencias.md) (I-03). |
| Promoción de una cuenta existente a superadministrador | Se hace por línea de comandos en el servidor. Desde la interfaz, un superadministrador solo puede crear cuentas nuevas con ese rol (en «Añadir usuario»); un administrador de organización no puede crear, editar ni quitar a un superadministrador. |
| Desactivación y borrado de cuentas de usuario | No existen en la aplicación. Se recoge en el [anexo](./anexo-incidencias.md) (I-08). |
| Indexación y sincronización de la documentación | Son procesos internos. El usuario solo ve los estados «En cola» y «Procesando». |
| Registro de cambios en el historial | Es un efecto de otros casos de uso, no un caso de uso del usuario. |

## 6. Relaciones entre casos de uso

- **UC-08 Gestionar miembros del proyecto** y **UC-05 Gestionar miembros de la organización** comparten la misma interacción (buscar usuario, asignar rol, quitar), por eso la ficha F-02 cubre ambos.

## 7. Diagrama

![Diagrama de casos de uso](./casos-de-uso.png)

*Diagrama de casos de uso. Fuente editable: [casos-de-uso.drawio](./casos-de-uso.drawio).* 
