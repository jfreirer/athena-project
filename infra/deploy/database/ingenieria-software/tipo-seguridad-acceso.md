# Tipo de proyecto: Seguridad, identidad y acceso

Organización: Ingeniería de Software

## Descripción
Inicio de sesión único, roles y permisos, revisión de seguridad de las aplicaciones y gestión de hallazgos.

## Cuándo usarlo
Cuando una aplicación nueva maneja datos sensibles o cuando hay que revisar permisos y sesiones de la plataforma.

## Cómo construirlo
1. Modelar las amenazas de la aplicación o del servicio.
2. Definir roles y permisos mínimos para cada uno.
3. Integrar la autenticación con el inicio de sesión único corporativo.
4. Revisar la aplicación con el nivel 2 de OWASP ASVS.
5. Registrar cada hallazgo con fecha y responsable.
6. Aprobar la entrega con la revisión de seguridad firmada.

## Entregables
- Modelo de amenazas.
- Matriz de roles y permisos.
- Informe de revisión de seguridad.

## Checklist de aprobación
- Modelo de amenazas revisado.
- MFA activo para cuentas internas.
- Hallazgos críticos cerrados.
- Roles con permisos mínimos.

## Riesgos habituales
- Sesiones que no caducan tras una baja.
- Permisos excesivos para los roles de soporte.
- Hallazgos aceptados sin fecha de revisión.

## Métricas de referencia
- Cero hallazgos críticos abiertos en producción.
- Cero cuentas internas sin MFA.
- Acciones administrativas auditadas al 100%.

## Operación posterior
- Revisar los accesos cada trimestre.
- Corregir las vulnerabilidades críticas en 14 días.
- Revisar los registros de auditoría de acciones administrativas.
- Revisar cada mes los hallazgos aceptados como riesgo.

## Documentación relacionada
- tipo-seguridad-acceso.md
- politica-seguridad-aplicaciones.pdf
- guia-despliegues.md
