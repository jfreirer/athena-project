# Tipo de proyecto: Pipeline de ingesta por lotes

Organización: Plataforma de Datos

## Descripción
Flujo nocturno que extrae datos de un sistema de gestión, los transforma por capas y los publica en el data warehouse.

## Cuándo usarlo
Cuando un sistema de origen no emite eventos en tiempo real y sus datos se necesitan cada mañana.

## Cómo construirlo
1. Identificar el sistema de origen, su frecuencia de cambio y su propietario.
2. Definir las capas Bronze, Silver y Gold del nuevo flujo.
3. Registrar el esquema en el registro de esquemas antes de cargar datos.
4. Implementar el DAG con reintentos y alertas en OBS.
5. Probar con un volumen real en preproducción y comparar los totales con el origen.
6. Activar en producción dentro de la ventana de carga, de 02:00 a 05:00.

## Entregables
- DAG documentado con su propietario.
- Esquemas registrados en SCHM.
- Panel de estado de la carga.

## Checklist de aprobación
- Esquema registrado antes de cargar.
- Totales comparados con el origen.
- Alerta de fallo configurada.
- Ventana de carga respetada.

## Riesgos habituales
- Cambios de esquema en el sistema de origen sin aviso.
- Cargas que terminan fuera de la ventana.
- Duplicados causados por reintentos.

## Métricas de referencia
- El 99% de las cargas termina antes de las 06:00.
- Cero diferencias de totales con el origen.
- Reintentos inferiores al 2% de las ejecuciones.

## Operación posterior
- Vigilar que la carga termina antes de las 06:00.
- Revisar cada semana los reintentos y los fallos recurrentes.
- Avisar a los consumidores con una semana de antelación ante cualquier cambio de esquema.
- Ejecutar cargas de recuperación cuando un lote falla y no se puede esperar al siguiente ciclo.

## Documentación relacionada
- tipo-pipeline-batch.md
- arquitectura-pipelines.md
- sla-ingesta-calidad.md
- guia-incidencias-pipelines.md
