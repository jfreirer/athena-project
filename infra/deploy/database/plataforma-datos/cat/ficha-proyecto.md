# Ficha del proyecto: Catálogo y linaje de datos (CAT)

Organización: Plataforma de Datos
Clave del proyecto: CAT
Tipo de proyecto: Gobierno y calidad de datos

## Objetivo
Documentar el catálogo de datos y el linaje.

## Descripción del tipo
Inventario de datasets con propietarios, clasificación de sensibilidad, reglas de calidad y linaje documentado. Cuando se incorpora una nueva fuente de datos o cuando una regla de calidad falla con frecuencia.

## Entregables
- Inventario con propietarios y niveles de sensibilidad.
- Reglas de calidad documentadas.
- Informe mensual de calidad.

## Plan de construcción
1. Inventariar los datasets y asignar un propietario a cada uno.
2. Asignar el nivel de sensibilidad según la política de clasificación.
3. Definir las reglas de calidad críticas y las de aviso.
4. Implementar las reglas en cada carga.
5. Documentar el linaje en el catálogo CAT.
6. Revisar los resultados con los propietarios cada mes.

## Dependencias
Metadatos de todos los pipelines.

## Métricas de éxito
- El 90% de las tablas del DWH con propietario y descripción.
- El 100% de las tablas con nivel de sensibilidad.
- El 90% de las tablas con descripción y propietario.
- Reglas críticas ejecutadas en cada carga.

## Riesgos conocidos
- Metadatos desactualizados tras cambios.
- Clasificaciones inconsistentes entre equipos.
- Falsos positivos que bloquean cargas válidas.
- Linaje desactualizado tras cambios.

## Checklist antes de aprobar
- Propietario en todos los datasets.
- Nivel de sensibilidad asignado.
- Reglas críticas activas en cada carga.
- Linaje actualizado.

## Equipo responsable
El equipo de Datos ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-gobierno-calidad.md
- politica-clasificacion-datos.pdf
- sla-ingesta-calidad.md
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
