# Ficha del proyecto: Pipelines de ingesta batch (ETL)

Organización: Plataforma de Datos
Clave del proyecto: ETL
Tipo de proyecto: Pipeline de ingesta por lotes

## Objetivo
Cargar por lotes los datos de los sistemas de gestión cada noche.

## Descripción del tipo
Flujo nocturno que extrae datos de un sistema de gestión, los transforma por capas y los publica en el data warehouse. Cuando un sistema de origen no emite eventos en tiempo real y sus datos se necesitan cada mañana.

## Entregables
- DAG documentado con su propietario.
- Esquemas registrados en SCHM.
- Panel de estado de la carga.

## Plan de construcción
1. Identificar el sistema de origen, su frecuencia de cambio y su propietario.
2. Definir las capas Bronze, Silver y Gold del nuevo flujo.
3. Registrar el esquema en el registro de esquemas antes de cargar datos.
4. Implementar el DAG con reintentos y alertas en OBS.
5. Probar con un volumen real en preproducción y comparar los totales con el origen.
6. Activar en producción dentro de la ventana de carga, de 02:00 a 05:00.

## Dependencias
Lago de datos LAKE.

## Métricas de éxito
- El 99% de las cargas terminadas antes de las 06:00.
- El 99% de las cargas termina antes de las 06:00.
- Cero diferencias de totales con el origen.
- Reintentos inferiores al 2% de las ejecuciones.

## Riesgos conocidos
- Cambios de esquema en los sistemas de origen.
- Cambios de esquema en el sistema de origen sin aviso.
- Cargas que terminan fuera de la ventana.
- Duplicados causados por reintentos.

## Checklist antes de aprobar
- Esquema registrado antes de cargar.
- Totales comparados con el origen.
- Alerta de fallo configurada.
- Ventana de carga respetada.

## Equipo responsable
El equipo de Datos ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-pipeline-batch.md
- arquitectura-pipelines.md
- sla-ingesta-calidad.md
- guia-incidencias-pipelines.md
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
