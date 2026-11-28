# Ficha del proyecto: Autenticación y SSO (AUTH)

Organización: Ingeniería de Software
Clave del proyecto: AUTH
Tipo de proyecto: Seguridad, identidad y acceso

## Objetivo
Gestionar el inicio de sesión único corporativo.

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
Proveedor de identidad y IAM de Infraestructura Cloud.

## Métricas de éxito
- Ningún acceso interno sin MFA.
- Cero hallazgos críticos abiertos en producción.
- Cero cuentas internas sin MFA.
- Acciones administrativas auditadas al 100%.

## Riesgos conocidos
- Sesiones que no caducan tras una baja.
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
