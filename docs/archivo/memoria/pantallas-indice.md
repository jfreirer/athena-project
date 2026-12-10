# Índice de pantallas

> Bocetos de baja fidelidad (draw.io + PNG).
> Los números rojos de cada pantalla corresponden a los campos de las fichas.

| ID | Pantalla | Ruta | Casos de uso | Ficha(s) | Estado | Archivos |
|---|---|---|---|---|---|---|
| PANT-01 | Inicio de sesión | `/login` | UC-01 | Breve | Implementado | [`PANT-01.drawio`](./PANT-01.drawio) · [`PANT-01.png`](./PANT-01.png) |
| PANT-02 | Perfil · Datos personales | `/profile` | UC-02 | F-01 | Implementado | [`PANT-02.drawio`](./PANT-02.drawio) · [`PANT-02.png`](./PANT-02.png) |
| PANT-03 | Perfil · Acceso y seguridad | `/profile` | UC-02 | F-01 | Implementado | [`PANT-03.drawio`](./PANT-03.drawio) · [`PANT-03.png`](./PANT-03.png) |
| PANT-04 | Usuarios de la organización | `/members` | UC-05 | F-02 | Implementado | [`PANT-04.drawio`](./PANT-04.drawio) · [`PANT-04.png`](./PANT-04.png) |
| PANT-05 | Añadir usuario (cuenta existente) | `/members` | UC-05 | F-02 | Implementado | [`PANT-05.drawio`](./PANT-05.drawio) · [`PANT-05.png`](./PANT-05.png) |
| PANT-06 | Añadir usuario (cuenta nueva) | `/members` | UC-05 | F-02 | Implementado | [`PANT-06.drawio`](./PANT-06.drawio) · [`PANT-06.png`](./PANT-06.png) |
| PANT-07 | Detalle de usuario | `/members/$userId` | UC-05 | F-02 | Implementado | [`PANT-07.drawio`](./PANT-07.drawio) · [`PANT-07.png`](./PANT-07.png) |
| PANT-08 | Confirmar quitar usuario | `/members/$userId` | UC-05 | F-02 | Implementado | [`PANT-08.drawio`](./PANT-08.drawio) · [`PANT-08.png`](./PANT-08.png) |
| PANT-09 | Nuevo equipo | `/teams` | UC-06 | F-02 | Implementado | [`PANT-09.drawio`](./PANT-09.drawio) · [`PANT-09.png`](./PANT-09.png) |
| PANT-10 | Detalle de equipo | `/teams/$teamId` | UC-06 | F-02 | Implementado | [`PANT-10.drawio`](./PANT-10.drawio) · [`PANT-10.png`](./PANT-10.png) |
| PANT-11 | Organizaciones (plataforma) | `/admin/organizations` | UC-04 | Breve | Implementado | [`PANT-11.drawio`](./PANT-11.drawio) · [`PANT-11.png`](./PANT-11.png) |
| PANT-12 | Proyectos | `/projects` | UC-07 | F-03 | Implementado | [`PANT-12.drawio`](./PANT-12.drawio) · [`PANT-12.png`](./PANT-12.png) |
| PANT-13 | Nuevo proyecto | `/projects` | UC-07 | F-03, F-05 | Implementado | [`PANT-13.drawio`](./PANT-13.drawio) · [`PANT-13.png`](./PANT-13.png) |
| PANT-14 | Revisión de planificación | `/projects/plan.$draftId` | UC-10 | F-05 | Implementado | [`PANT-14.drawio`](./PANT-14.drawio) · [`PANT-14.png`](./PANT-14.png) |
| PANT-15 | Miembros del proyecto | `/projects/$projectId/members` | UC-08 | F-02 | Implementado | [`PANT-15.drawio`](./PANT-15.drawio) · [`PANT-15.png`](./PANT-15.png) |
| PANT-16 | Añadir miembros al proyecto | `/projects/$projectId/members` | UC-08 | F-02 | Implementado | [`PANT-16.drawio`](./PANT-16.drawio) · [`PANT-16.png`](./PANT-16.png) |
| PANT-17 | Flujo de trabajo · Estados | `/projects/$projectId/workflow` | UC-09 | F-04 | Implementado | [`PANT-17.drawio`](./PANT-17.drawio) · [`PANT-17.png`](./PANT-17.png) |
| PANT-18 | Flujo de trabajo · Transiciones | `/projects/$projectId/workflow` | UC-09 | F-04 | Implementado | [`PANT-18.drawio`](./PANT-18.drawio) · [`PANT-18.png`](./PANT-18.png) |
| PANT-19 | Nuevo estado | `/projects/$projectId/workflow` | UC-09 | F-04 | Implementado | [`PANT-19.drawio`](./PANT-19.drawio) · [`PANT-19.png`](./PANT-19.png) |
| PANT-20 | Eliminar estado | `/projects/$projectId/workflow` | UC-09 | F-04 | Implementado | [`PANT-20.drawio`](./PANT-20.drawio) · [`PANT-20.png`](./PANT-20.png) |
| PANT-21 | Backlog | `/projects/$projectId` | UC-11, UC-13 | F-06 | Implementado | [`PANT-21.drawio`](./PANT-21.drawio) · [`PANT-21.png`](./PANT-21.png) |
| PANT-22 | Tablero | `/projects/$projectId/board` | UC-12, UC-13 | F-07 | Implementado | [`PANT-22.drawio`](./PANT-22.drawio) · [`PANT-22.png`](./PANT-22.png) |
| PANT-23 | Cerrar bug · resolución | `/projects/$projectId/board` | UC-12 | F-07 | Implementado | [`PANT-23.drawio`](./PANT-23.drawio) · [`PANT-23.png`](./PANT-23.png) |
| PANT-24 | Nueva tarea/bug/épica | `/projects/$projectId` | UC-11 | F-06 | Implementado | [`PANT-24.drawio`](./PANT-24.drawio) · [`PANT-24.png`](./PANT-24.png) |
| PANT-25 | Detalle de tarea | `/projects/$projectId/tasks/$taskNumber` | UC-11, UC-13 | F-06, F-09 | Implementado | [`PANT-25.drawio`](./PANT-25.drawio) · [`PANT-25.png`](./PANT-25.png) |
| PANT-26 | Detalle de bug | `/projects/$projectId/tasks/$taskNumber` | UC-14 | F-08 | Implementado | [`PANT-26.drawio`](./PANT-26.drawio) · [`PANT-26.png`](./PANT-26.png) |
| PANT-27 | Propuestas de resolución | `/projects/$projectId/tasks/$taskNumber` | UC-14 | F-08 | Implementado | [`PANT-27.drawio`](./PANT-27.drawio) · [`PANT-27.png`](./PANT-27.png) |
| PANT-28 | Sugerencia de estimación | `/projects/$projectId` | UC-15 | F-06 | Implementado | [`PANT-28.drawio`](./PANT-28.drawio) · [`PANT-28.png`](./PANT-28.png) |
| PANT-29 | Registrar horas | `/projects/$projectId/tasks/$taskNumber` | UC-17 | F-09 | Implementado | [`PANT-29.drawio`](./PANT-29.drawio) · [`PANT-29.png`](./PANT-29.png) |
| PANT-30 | Informe de horas | `/projects/$projectId/time` | UC-18 | Breve | Implementado | [`PANT-30.drawio`](./PANT-30.drawio) · [`PANT-30.png`](./PANT-30.png) |
| PANT-31 | Documentación | `/documents` | UC-19, UC-20 | F-10 | Implementado | [`PANT-31.drawio`](./PANT-31.drawio) · [`PANT-31.png`](./PANT-31.png) |
| PANT-32 | Subir documento | `/documents` | UC-19 | F-10 | Implementado | [`PANT-32.drawio`](./PANT-32.drawio) · [`PANT-32.png`](./PANT-32.png) |
| PANT-33 | Editar documento y versiónes | `/documents` | UC-19 | F-10 | Implementado | [`PANT-33.drawio`](./PANT-33.drawio) · [`PANT-33.png`](./PANT-33.png) |
| PANT-34 | Nueva carpeta | `/documents` | UC-20 | F-10 | Implementado | [`PANT-34.drawio`](./PANT-34.drawio) · [`PANT-34.png`](./PANT-34.png) |
| PANT-35 | Buscar semánticamente en contenido | `/search` | UC-21 | F-11 | Implementado | [`PANT-35.drawio`](./PANT-35.drawio) · [`PANT-35.png`](./PANT-35.png) |
| PANT-36 | Asistente conversacional (barra lateral derecha «Athena», que se muestra y oculta con el logo de la cabecera; el boceto muestra la pantalla `/assistant` anterior, ya eliminada) | — | UC-22 | F-12 | Implementado | [`PANT-36.drawio`](./PANT-36.drawio) · [`PANT-36.png`](./PANT-36.png) |
| PANT-37 | Nueva organización (plataforma) | `/admin/organizations` | UC-04 | Breve | Implementado | [`PANT-37.drawio`](./PANT-37.drawio) · [`PANT-37.png`](./PANT-37.png) |
| PANT-38 | Editar organización (plataforma) | `/admin/organizations` | UC-04 | Breve | Implementado | [`PANT-38.drawio`](./PANT-38.drawio) · [`PANT-38.png`](./PANT-38.png) |
| PANT-39 | Eliminar organización (plataforma) | `/admin/organizations` | UC-04 | Breve | Implementado | [`PANT-39.drawio`](./PANT-39.drawio) · [`PANT-39.png`](./PANT-39.png) |

## Nota de alcance

- El conjunto final incluye **39 pantallas** (PANT-01 a PANT-39).
- `PANT-36` describe una funcionalidad implementada en la versión documentada.
- `PANT-35` corresponde a la pantalla funcional de búsqueda semántica en `/search`.
