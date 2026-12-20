# Tipo de proyecto: Gobierno y calidad de datos

Organización: Plataforma de Datos

## Descripción
Inventario de datasets con propietarios, clasificación de sensibilidad, reglas de calidad y linaje documentado.

## Cuándo usarlo
Cuando se incorpora una nueva fuente de datos o cuando una regla de calidad falla con frecuencia.

## Cómo construirlo
1. Inventariar los datasets y asignar un propietario a cada uno.
2. Asignar el nivel de sensibilidad según la política de clasificación.
3. Definir las reglas de calidad críticas y las de aviso.
4. Implementar las reglas en cada carga.
5. Documentar el linaje en el catálogo CAT.
6. Revisar los resultados con los propietarios cada mes.

## Entregables
- Inventario con propietarios y niveles de sensibilidad.
- Reglas de calidad documentadas.
- Informe mensual de calidad.

## Checklist de aprobación
- Propietario en todos los datasets.
- Nivel de sensibilidad asignado.
- Reglas críticas activas en cada carga.
- Linaje actualizado.

## Riesgos habituales
- Clasificaciones inconsistentes entre equipos.
- Falsos positivos que bloquean cargas válidas.
- Linaje desactualizado tras cambios.

## Métricas de referencia
- El 100% de las tablas con nivel de sensibilidad.
- El 90% de las tablas con descripción y propietario.
- Reglas críticas ejecutadas en cada carga.

## Operación posterior
- Revisar cada semana las reglas en fallo.
- Corregir los falsos positivos junto con el propietario del dato.
- Auditar la clasificación de los datasets nuevos.
- Actualizar el linaje tras cada cambio de pipeline.

## Documentación relacionada
- tipo-gobierno-calidad.md
- politica-clasificacion-datos.pdf
- sla-ingesta-calidad.md
