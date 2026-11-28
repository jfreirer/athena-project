# Ficha del proyecto: Buscador global (SRCH)

Organización: Ingeniería de Software
Clave del proyecto: SRCH
Tipo de proyecto: Seguridad, identidad y acceso

## Objetivo
Ofrecer un buscador global sobre el contenido de la aplicación.

## Descripción del tipo
Inicio de sesión único, roles y permisos, revisión de seguridad de las aplicaciones y gestión de hallazgos. Cuando una aplicación nueva maneja datos sensibles o cuando hay que revisar permisos y sesiones de la plataforma.

## Entregables
- Modelo de amenazas.
- Matriz de roles y permisos.
- Informe de revisión de seguridad.

## Plan de construcción
1. Modelar las amenazas de la aplicación o del servicio.
2. Definir roles y permisos mínimos para cada uno.
3. Integrar la autenticación con el inicio de sesión único corporativo.
4. Revisar la aplicación con el nivel 2 de OWASP ASVS.
5. Registrar cada hallazgo con fecha y responsable.
6. Aprobar la entrega con la revisión de seguridad firmada.

## Dependencias
Índice de búsqueda y caché distribuida.

## Métricas de éxito
- Resultados en menos de 300 ms en el 95% de las consultas.
- Cero hallazgos críticos abiertos en producción.
- Cero cuentas internas sin MFA.
- Acciones administrativas auditadas al 100%.

## Riesgos conocidos
- Índices desactualizados tras cambios masivos.
- Sesiones que no caducan tras una baja.
- Permisos excesivos para los roles de soporte.
- Hallazgos aceptados sin fecha de revisión.

## Checklist antes de aprobar
- Modelo de amenazas revisado.
- MFA activo para cuentas internas.
- Hallazgos críticos cerrados.
- Roles con permisos mínimos.

## Equipo responsable
El equipo de Backend ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-seguridad-acceso.md
- politica-seguridad-aplicaciones.pdf
- guia-despliegues.md
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
