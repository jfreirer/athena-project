# Ficha del proyecto: Servicio de notificaciones (NOTIF)

Organización: Ingeniería de Software
Clave del proyecto: NOTIF
Tipo de proyecto: Integración con terceros

## Objetivo
Enviar notificaciones por correo y push.

## Descripción del tipo
Conexiones con proveedores externos de pagos, notificaciones, facturación y eventos hacia los sistemas de los clientes. Cuando la plataforma necesita un servicio que no se construye internamente o cuando un cliente quiere recibir eventos en sus propios sistemas.

## Entregables
- Integración documentada con su flujo de errores.
- Inventario de claves y destinos.
- Panel de fallos por proveedor.

## Plan de construcción
1. Identificar al proveedor y su acuerdo de nivel de servicio.
2. Diseñar los reintentos, la idempotencia y el tratamiento de errores.
3. Guardar las claves en el gestor de secretos, nunca en el código.
4. Probar con el entorno de pruebas (sandbox) del proveedor.
5. Registrar la integración en el inventario de destinos y claves.
6. Activar con monitorización de fallos y alerta.

## Dependencias
Proveedores de correo y de push.

## Métricas de éxito
- El 99% de las notificaciones entregadas en 60 segundos.
- Pagos fallidos inferiores al 1,5%.
- Notificaciones entregadas en 60 segundos el 99% de las veces.
- Cero cobros duplicados.

## Riesgos conocidos
- Límites de envío de los proveedores.
- Reintentos que duplican cobros.
- Destinos caídos que saturan la cola de envíos.
- Cambios no anunciados del proveedor.

## Checklist antes de aprobar
- Idempotencia probada.
- Claves en el gestor de secretos.
- Sandbox validado.
- Monitorización y alertas configuradas.

## Equipo responsable
El equipo de Backend ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-integracion.md
- requisitos-red-apis.md
- politica-seguridad-aplicaciones.pdf
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
