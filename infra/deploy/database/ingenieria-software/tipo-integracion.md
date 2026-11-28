# Tipo de proyecto: Integración con terceros

Organización: Ingeniería de Software

## Descripción
Conexiones con proveedores externos de pagos, notificaciones, facturación y eventos hacia los sistemas de los clientes.

## Cuándo usarlo
Cuando la plataforma necesita un servicio que no se construye internamente o cuando un cliente quiere recibir eventos en sus propios sistemas.

## Cómo construirlo
1. Identificar al proveedor y su acuerdo de nivel de servicio.
2. Diseñar los reintentos, la idempotencia y el tratamiento de errores.
3. Guardar las claves en el gestor de secretos, nunca en el código.
4. Probar con el entorno de pruebas (sandbox) del proveedor.
5. Registrar la integración en el inventario de destinos y claves.
6. Activar con monitorización de fallos y alerta.

## Entregables
- Integración documentada con su flujo de errores.
- Inventario de claves y destinos.
- Panel de fallos por proveedor.

## Checklist de aprobación
- Idempotencia probada.
- Claves en el gestor de secretos.
- Sandbox validado.
- Monitorización y alertas configuradas.

## Riesgos habituales
- Reintentos que duplican cobros.
- Destinos caídos que saturan la cola de envíos.
- Cambios no anunciados del proveedor.

## Métricas de referencia
- Pagos fallidos inferiores al 1,5%.
- Notificaciones entregadas en 60 segundos el 99% de las veces.
- Cero cobros duplicados.

## Operación posterior
- Revisar cada semana las tasas de fallo del proveedor.
- Rotar las claves según la política de seguridad.
- Gestionar los eventos de webhooks cuyo destino está caído.
- Actualizar la integración cuando el proveedor cambie su API.

## Documentación relacionada
- tipo-integracion.md
- requisitos-red-apis.md
- politica-seguridad-aplicaciones.pdf
