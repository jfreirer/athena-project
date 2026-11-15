# Alcance y objetivos

> Capítulo de la memoria del TFG · Actualizado: 2026-10-24
> Documentos relacionados: [casos de uso](./casos-de-uso.md), [fichas de casos de uso](./fichas-casos-de-uso.md), [pantallas](./pantallas/indice.md), [anexo de incidencias](./anexo-incidencias.md), [diseño técnico](../design/diseno-tecnico.md)

## 1. Contexto y problema

Las organizaciones que trabajan con proyectos de software suelen repartir su información entre varias herramientas: una para las tareas, otra para el tiempo, otra para los documentos y otra para lo que aprendieron de los errores anteriores. Esa dispersión tiene tres efectos:

- **Las estimaciones se hacen a ojo.** No se aprovecha el tiempo real que costaron trabajos parecidos.
- **Los errores se repiten.** Un bug resuelto hace meses no se encuentra cuando aparece otro muy similar.
- **El conocimiento depende de las personas.** La documentación y las decisiones quedan en carpetas o conversaciones que nadie vuelve a consultar.

Athena es una aplicación web que reúne en un único sitio la gestión de proyectos, el seguimiento del trabajo y la documentación de cada organización, y utiliza ese historial para ayudar al equipo con inteligencia artificial.

## 2. Objetivo general

Desarrollar una aplicación web multiorganización para gestionar proyectos de software, que permita planificar y seguir el trabajo, registrar el esfuerzo real y documentar el conocimiento, y que use ese histórico para asistir a los usuarios mediante inteligencia artificial, sin que los datos de una organización sean accesibles para otra.

## 3. Objetivos específicos

| # | Objetivo | Cómo se mide en la aplicación |
|---|---|---|
| OE1 | Administrar varias organizaciones aisladas entre sí, con sus miembros y equipos | Un usuario solo ve los datos de las organizaciones de las que es miembro |
| OE2 | Gestionar proyectos con roles por proyecto (administrador, miembro, visor) | Cada rol puede hacer solo lo que le corresponde en cada proyecto |
| OE3 | Organizar el trabajo en épicas, tareas, bugs y subtareas con un flujo de estados configurable por proyecto | Un proyecto puede definir sus estados y las transiciones permitidas entre ellos |
| OE4 | Registrar el tiempo dedicado a cada trabajo y comparar lo estimado con lo realmente dedicado | Existe un informe de horas por proyecto, por épica y por persona |
| OE5 | Mantener el historial de cada tarea y las conversaciones asociadas | Cada cambio queda registrado con su autor y su fecha |
| OE6 | Gestionar documentación por organización, proyecto o tarea, con versiones y carpetas | Se pueden subir, versionar, descargar y organizar documentos en los tres ámbitos |
| OE7 | Sugerir estimaciones a partir de tareas parecidas ya terminadas | La sugerencia muestra en qué tareas se basa para que el usuario la pueda valorar |
| OE8 | Proponer cómo resolver un bug a partir de bugs parecidos resueltos antes | La propuesta cita los bugs en los que se basa y el usuario puede valorarla |
| OE9 | Planificar un proyecto nuevo a partir de su descripción, usando proyectos anteriores como referencia | El usuario revisa y edita el plan antes de crear el proyecto |
| OE10 | Permitir la búsqueda por similitud en el contenido de la organización | Implementado: pantalla `/search` conectada al endpoint `POST /search` (UC-21, F-11, PANT-35) |
| OE11 | Ofrecer un asistente conversacional que responda con el contenido de la organización | Implementado en la versión descrita (UC-22, F-12) |

## 4. Alcance

### 4.1 Incluido

- **Acceso:** inicio y cierre de sesión, perfil personal y cambio de contraseña.
- **Organizaciones:** creación y gestión por el superadministrador de la plataforma; cambio de organización activa por cada usuario.
- **Personas y equipos:** alta, cambio de rol y baja de miembros de una organización; gestión de equipos y de sus miembros.
- **Proyectos:** alta, edición y borrado; miembros con rol; configuración del flujo de trabajo; planificación asistida por IA.
- **Trabajo:** épicas, tareas, bugs y subtareas; tablero y backlog; detalle de tarea; datos de bug y su resolución; propuestas de resolución por IA; sugerencia de estimación por IA.
- **Seguimiento:** registro, edición y borrado de horas; informe de horas; comentarios; historial de cada tarea.
- **Documentación:** documentos de organización, proyecto y tarea; carpetas (solo organización y proyecto); versiones; descarga.
- **Asistente:** barra lateral derecha «Athena» con respuestas con fuentes recuperadas y opción de limitar por proyecto. Las conversaciones no se guardan.
- **Búsqueda semántica:** pantalla `/search` y endpoint de búsqueda vectorial sobre documentos y datos de trabajo indexados.
- **Errores y accesos denegados:** pantallas de acceso denegado y de elemento no encontrado.

### 4.2 Excluido

- **Dashboard de inicio con datos:** la pantalla de inicio es hoy un marcador de posición. No se describe como caso de uso.
- **Facturación, calendarios y notificaciones por correo:** no existen en la aplicación.
- **Aplicaciones móviles:** no se incluye una aplicación nativa; la interfaz es web.
- **Integraciones con otras herramientas** (repositorios de código, sistemas de integración continua, correo).
- **Mantenimiento técnico del sistema** (copias de seguridad, despliegue, monitorización). Son decisiones de infraestructura y no casos de uso.
- **Procesos internos de indexación y sincronización** de la documentación. El usuario los percibe solo como un estado («en cola», «procesando»), que sí se describe.

### 4.3 Funcionalidades de búsqueda y asistente

En la versión descrita, ambas funcionalidades forman parte del alcance y están implementadas:

| Funcionalidad | Estado | Tratamiento en la memoria |
|---|---|---|
| Búsqueda por similitud en el contenido de la organización | **Implementada** | Caso de uso UC-21, ficha F-11 y pantalla PANT-35 (`/search`) conectada a `POST /search` |
| Asistente conversacional sobre el contenido de la organización | **Implementada** | Caso de uso UC-22, ficha F-12 y pantalla PANT-36 (barra lateral derecha «Athena»; el boceto aún muestra la pantalla `/assistant` anterior) |

Las pantallas incluidas reflejan el estado real: búsqueda semántica y asistente implementados en interfaz y backend.

## 5. Actores

| Actor | Descripción |
|---|---|
| Superadministrador | Administra la plataforma: crea y elimina organizaciones. Puede hacer todo en cualquier organización. |
| Administrador de organización | Gestiona los miembros, los equipos y los proyectos de su organización. Tiene rol de propietario en todos los proyectos de la organización. |
| Miembro | Rol `contributor` de la organización, el más bajo. Ve su espacio de trabajo (Inicio y sus proyectos) y crea tareas en ellos. Lee la documentación de la organización y usa la búsqueda y el asistente sobre ella y sobre sus proyectos. No crea proyectos, no gestiona personas ni flujos de trabajo y no ve usuarios ni equipos. |
| Project Manager | Rol `member` de la organización. Crea proyectos, y es propietario de los que crea. Consulta la organización, sus usuarios y equipos, y su documentación. Ve todos los proyectos de la organización (en modo lectura donde no tiene rol, igual que un visor) y la búsqueda y el asistente trabajan sobre todos ellos; solo edita y gestiona aquellos en los que tiene rol. |
| Propietario del proyecto | Gestiona los miembros y el flujo de trabajo del proyecto, y puede hacer lo que hace un miembro. |
| Miembro de proyecto | Crea y mueve tareas, comenta, registra horas y gestiona documentos del proyecto. |
| Visor de proyecto | Consulta el proyecto sin modificarlo. |

Las relaciones de herencia entre actores (un administrador puede todo lo que puede un miembro) se representan en el diagrama de casos de uso.

## 6. Supuestos y restricciones

- **Entorno de uso:** navegador web moderno.
- **Idioma:** la interfaz está en español.
- **Dependencia externa:** las funciones de inteligencia artificial requieren un proveedor de modelos en la nube. Si no está disponible, el resto de la aplicación sigue funcionando y las funciones de IA muestran un mensaje.
- **Ámbito académico:** el alcance se ha acotado para que la aplicación esté completa y probada en el tiempo disponible. Las mejoras detectadas se documentan como trabajo futuro en el anexo de incidencias y en las conclusiones.

## 7. Metodología de la documentación de requisitos

- Los requisitos funcionales se expresan como **casos de uso** con actores, objetivo del usuario y descripción de la interacción. No describen el funcionamiento interno del sistema.
- Los casos de uso complejos tienen **ficha** con precondiciones, postcondiciones, flujo principal, flujos alternativos y los datos que introduce el usuario en cada pantalla.
- Los casos de uso de mantenimiento de una entidad (alta, baja, modificación, listado) se agrupan en un único caso de uso llamado «Gestionar…».
- Las pantallas se representan como **bocetos de baja fidelidad** (wireframes) que sirven de referencia para las fichas. No son la interfaz final.
- Las **incidencias** detectadas durante el análisis se recogen aparte, en el [anexo de incidencias](./anexo-incidencias.md), para no mezclar lo que la aplicación hace con lo que debería hacer.
