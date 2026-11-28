# Tipo de proyecto: Seguridad perimetral y accesos

Organización: Infraestructura Cloud

## Descripción
Cuentas privilegiadas, MFA, reglas de red y CDN, parches de la línea base y respuesta a incidentes de seguridad.

## Cuándo usarlo
Cuando se abre un acceso nuevo a la infraestructura, cuando se publica un servicio en internet o cuando hay un parche crítico.

## Cómo construirlo
1. Definir los accesos necesarios por rol y por entorno.
2. Configurar MFA y privilegios mínimos.
3. Configurar las reglas de red y de CDN con cifrado en tránsito.
4. Aplicar los parches de la línea base.
5. Revisar la configuración con un escaneo de seguridad.
6. Documentar cada excepción en el registro de excepciones.

## Entregables
- Matriz de accesos por rol.
- Configuración de red documentada.
- Registro de excepciones con fecha de revisión.

## Checklist de aprobación
- MFA activo en las cuentas privilegiadas.
- Privilegios mínimos aplicados.
- Parches críticos aplicados.
- Certificados vigentes.

## Riesgos habituales
- Roles con permisos excesivos.
- Certificados caducados que cortan el servicio.
- Parches críticos sin aplicar durante semanas.

## Métricas de referencia
- MFA en el 100% de las cuentas privilegiadas.
- Parches críticos aplicados en 72 horas.
- Respuesta inicial a incidentes críticos en 30 minutos.

## Operación posterior
- Revisar los accesos privilegiados cada trimestre.
- Aplicar los parches críticos en un máximo de 72 horas.
- Responder a las alertas de SECOP según su severidad.
- Renovar los certificados antes de su caducidad.

## Documentación relacionada
- tipo-seguridad-accesos.md
- politica-acceso-iam.pdf
- politica-parches.pdf
