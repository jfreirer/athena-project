# Ficha del proyecto: Facturación de suscripciones (BILL)

Organización: Ingeniería de Software
Clave del proyecto: BILL
Tipo de proyecto: Integración con terceros

## Objetivo
Gestionar las suscripciones y la facturación recurrente.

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
PAYM y el servicio de notificaciones.

## Métricas de éxito
- Ningún cobro duplicado en el mes.
- Pagos fallidos inferiores al 1,5%.
- Notificaciones entregadas en 60 segundos el 99% de las veces.
- Cero cobros duplicados.

## Riesgos conocidos
- Prorrateos incorrectos en cambios de plan.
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
