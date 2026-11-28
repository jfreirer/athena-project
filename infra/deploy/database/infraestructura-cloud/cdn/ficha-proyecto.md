# Ficha del proyecto: Distribución de contenidos (CDN)

Organización: Infraestructura Cloud
Clave del proyecto: CDN
Tipo de proyecto: Seguridad perimetral y accesos

## Objetivo
Servir el contenido estático con baja latencia.

## Descripción del tipo
Cuentas privilegiadas, MFA, reglas de red y CDN, parches de la línea base y respuesta a incidentes de seguridad. Cuando se abre un acceso nuevo a la infraestructura, cuando se publica un servicio en internet o cuando hay un parche crítico.

## Entregables
- Matriz de accesos por rol.
- Configuración de red documentada.
- Registro de excepciones con fecha de revisión.

## Plan de construcción
1. Definir los accesos necesarios por rol y por entorno.
2. Configurar MFA y privilegios mínimos.
3. Configurar las reglas de red y de CDN con cifrado en tránsito.
4. Aplicar los parches de la línea base.
5. Revisar la configuración con un escaneo de seguridad.
6. Documentar cada excepción en el registro de excepciones.

## Dependencias
Almacenamiento de objetos y WEBAPP.

## Métricas de éxito
- Caché del 90% de las peticiones estáticas.
- MFA en el 100% de las cuentas privilegiadas.
- Parches críticos aplicados en 72 horas.
- Respuesta inicial a incidentes críticos en 30 minutos.

## Riesgos conocidos
- Certificados caducados.
- Roles con permisos excesivos.
- Certificados caducados que cortan el servicio.
- Parches críticos sin aplicar durante semanas.

## Checklist antes de aprobar
- MFA activo en las cuentas privilegiadas.
- Privilegios mínimos aplicados.
- Parches críticos aplicados.
- Certificados vigentes.

## Equipo responsable
El equipo de Operaciones ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-seguridad-accesos.md
- politica-acceso-iam.pdf
- politica-parches.pdf
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
