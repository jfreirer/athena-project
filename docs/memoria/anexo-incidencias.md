# Anexo: incidencias y limitaciones detectadas

> Capítulo de la memoria del TFG · Actualizado: 2026-10-19
> Documentos relacionados: [casos de uso](./casos-de-uso.md) · [fichas](./fichas-casos-de-uso.md) · [alcance y objetivos](./alcance-y-objetivos.md)

## 1. Propósito

Durante el análisis para escribir las fichas se revisó el comportamiento de la aplicación y el código que lo implementa. Las fichas describen **lo que hace la aplicación hoy**. Este anexo recoge lo que se ha encontrado en ese recorrido y no encaja en una descripción neutra: comportamientos que confunden al usuario, funciones que existen en el servidor pero no en la interfaz y limitaciones de permisos.

Estos hallazgos no se han corregido en la versión descrita. Se incluyen para que el tribunal vea qué quedó fuera y por qué, y como base para el trabajo futuro.

## 2. Resumen

| ID | Hallazgo | Impacto | Ficha o caso de uso afectado |
|---|---|---|---|
| I-01 | El último administrador de una organización puede intentar salir o quitar permisos, y la operación falla con un mensaje genérico | Bajo | F-02 |
| I-02 | Un usuario con cuenta desactivada ve el mensaje de contraseña incorrecta | Medio | UC-01 |
| I-03 | La configuración de la organización está deshabilitada («Próximamente») y no se puede editar su nombre ni su dominio | Medio | UC-04 |
| I-04 | Cerrar un bug desde la lista de subtareas no pide cómo se resolvió | Medio | F-07 |
| I-05 | Las carpetas de documentos no se pueden mover desde la interfaz | Bajo | F-10 |
| I-06 | Un miembro de proyecto no puede salir del proyecto por sí mismo | Bajo | F-02 |
| I-07 | El panel de propuestas dice «Revísalas antes de aplicarlas», pero no hay forma de aplicarlas ni rechazarlas | Bajo | F-08 |
| I-08 | No existen desactivación ni borrado de cuentas de usuario | Medio | Exclusiones, UC-05 |
| I-09 | Concordancia incorrecta al eliminar un estado con una sola tarea | Cosmético | F-04 |
| I-10 | La búsqueda de documentos solo compara el texto del título y la descripción | Medio | F-10, F-11 |

---

## 3. Detalle

### I-01 Último administrador de la organización

- **Dónde:** lista de miembros de la organización (PANT-04) y detalle de miembro (PANT-07).
- **Comportamiento actual:** las opciones **Quitar permisos de administrador** y **Quitar de la organización** (o **Salir**) aparecen siempre. Si el usuario es el último administrador, la operación falla. El servidor lo rechaza y la aplicación muestra el aviso genérico «No se pudo completar la acción» con el texto «La organización debe tener al menos un administrador».
- **Comportamiento esperable:** no ofrecer la acción cuando el usuario es el último administrador, o explicarlo antes de confirmar.
- **Impacto:** bajo. La regla se cumple, pero la interfaz no la anticipa.

### I-02 Cuenta desactivada

- **Dónde:** inicio de sesión (PANT-01).
- **Comportamiento actual:** si una cuenta está desactivada, el inicio de sesión muestra «Correo electrónico o contraseña incorrectos», igual que con una contraseña errónea. Si la cuenta se desactiva mientras tiene una sesión abierta, la aplicación vuelve a la pantalla de inicio de sesión sin ningún mensaje.
- **Comportamiento esperable:** un mensaje específico, por ejemplo «Tu cuenta está desactivada. Contacta con un administrador».
- **Impacto:** medio. El usuario puede pensar que ha olvidado su contraseña y repetir intentos.
- **Nota:** la aplicación no permite desactivar cuentas (ver I-08), así que este caso solo puede darse si la cuenta se desactiva fuera de la interfaz.

### I-03 Configuración de la organización

- **Dónde:** barra lateral (entrada **Configuración**).
- **Comportamiento actual:** la entrada aparece para los administradores de organización, pero deshabilitada, con la etiqueta «Próximamente». No hay pantalla para editar el nombre ni el dominio de la organización. Solo el superadministrador puede editarlos, desde la pantalla de organizaciones (PANT-11). La interfaz no ofrece ningún otro modo de cambiarlos, aunque el servidor sí lo permite a los administradores de la organización.
- **Comportamiento esperable:** que el administrador de la organización pueda editar sus datos, o que la entrada no aparezca.
- **Impacto:** medio. Un administrador no puede corregir el nombre o el dominio de su propia organización.

### I-04 Cerrar un bug desde la lista de subtareas

- **Dónde:** lista de subtareas y de hijos de una épica (pestaña de subtareas del detalle de tarea, PANT-25).
- **Comportamiento actual:** cambiar el estado de un bug a un estado terminado desde esa lista lo guarda directamente. No se abre el diálogo «¿Cómo se resolvió?».
- **Comportamiento esperable:** el mismo diálogo que en el tablero (PANT-23) y en el detalle de tarea.
- **Impacto:** medio. Los bugs cerrados desde ahí quedan sin resolución documentada, y las propuestas de resolución (F-08) dependen de esa información.

### I-05 Carpetas de documentos que no se pueden mover

- **Dónde:** diálogo de carpeta (PANT-34) y diálogo de edición de documento (PANT-33).
- **Comportamiento actual:** los documentos se pueden mover a otra carpeta desde **Editar documento**. Las carpetas solo se pueden crear, renombrar y eliminar (cuando están vacías). No hay ninguna acción para moverlas. El servidor sí permite cambiar la carpeta padre de una carpeta, pero la interfaz no lo ofrece.
- **Comportamiento esperable:** poder mover las carpetas, o que la aplicación lo considere fuera de alcance.
- **Impacto:** bajo. Para reorganizar hay que recrear la estructura.

### I-06 Un miembro de proyecto no puede salir del proyecto

- **Dónde:** miembros del proyecto (PANT-15).
- **Comportamiento actual:** la columna de acciones solo aparece a los administradores del proyecto. Quitar a un miembro, incluido uno mismo, requiere ser administrador del proyecto. Un miembro que quiera dejar el proyecto debe pedírselo a un administrador.
- **Comportamiento esperable:** es una decisión de diseño. Podría permitirse que un miembro salga por sí mismo, o mantener la restricción y documentarla así.
- **Impacto:** bajo. Es una limitación de permisos, no un fallo.

### I-07 Propuestas de resolución sin acción de aplicar

- **Dónde:** pestaña **Propuestas** del bug (PANT-27).
- **Comportamiento actual:** la descripción del panel dice «Revísalas antes de aplicarlas», pero no hay ninguna acción para aplicar una propuesta ni para rechazarla. Solo se puede valorar cada propuesta como **Útil** o **No útil**. El servidor admite un comentario opcional con la valoración, pero la interfaz no lo envía.
- **Comportamiento esperable:** que el texto coincida con las acciones disponibles, o que existan acciones para aplicar o descartar la propuesta.
- **Impacto:** bajo. Puede llevar a pensar que la propuesta se aplica sola.

### I-08 Desactivación y borrado de cuentas

- **Dónde:** no existe en la interfaz ni en la API.
- **Comportamiento actual:** un administrador puede añadir personas a la organización (F-02) y quitarlas de la organización, de un equipo o de un proyecto. La cuenta de usuario sigue existiendo. No hay forma de desactivarla ni de eliminarla desde la aplicación. Esto afecta a la gestión de personas que dejan la organización: su cuenta sigue pudiendo iniciar sesión, aunque no tenga acceso a ninguna organización.
- **Comportamiento esperable:** poder desactivar la cuenta de forma que no pueda iniciar sesión, y eliminarla en los casos que proceda.
- **Impacto:** medio. Es una limitación importante para el uso real de la aplicación.

### I-09 Concordancia al eliminar un estado

- **Dónde:** diálogo de eliminación de estado (PANT-20).
- **Comportamiento actual:** cuando el estado tiene una sola tarea, la etiqueta dice «Mover sus tarea a» (singular en el adjetivo y plural en el sustantivo).
- **Comportamiento esperable:** «Mover su tarea a».
- **Impacto:** cosmético.

### I-10 Búsqueda de documentos limitada al título y la descripción

- **Dónde:** buscador de la lista de documentos (PANT-31).
- **Comportamiento actual:** el buscador compara el texto escrito con el título y la descripción de los documentos, en todas las carpetas. No busca dentro del contenido del fichero, ni en tareas o comentarios.
- **Comportamiento esperable:** que el buscador cubra el contenido de los documentos. Este comportamiento es el que pretende resolver la búsqueda propuesta (F-11).
- **Impacto:** medio. Un documento cuyo contenido es relevante pero cuyo título no lo menciona no aparece en los resultados.

---

## 4. Cómo se tratan en la memoria

- Las fichas describen el comportamiento actual y citan la incidencia correspondiente (I-xx) donde afecta al flujo.
- Las incidencias no se corrigen en esta versión. Las que tienen impacto medio se proponen como trabajo futuro en las conclusiones.
- Cuando una funcionalidad existe solo en el servidor (I-03, I-05), la memoria lo indica para no presentarla como disponible para el usuario.
