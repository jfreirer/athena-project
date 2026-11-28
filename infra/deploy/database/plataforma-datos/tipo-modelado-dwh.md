# Tipo de proyecto: Modelado del data warehouse

Organización: Plataforma de Datos

## Descripción
Diseño de las tablas de hechos y dimensiones, y de la capa semántica de métricas que consumen los cuadros de mando.

## Cuándo usarlo
Cuando una nueva área de negocio necesita métricas propias o cuando una métrica existente se calcula de varias formas.

## Cómo construirlo
1. Definir el proceso de negocio y el grano de la tabla de hechos.
2. Diseñar las dimensiones con claves de negocio y su historia.
3. Documentar las métricas en la capa semántica.
4. Implementar la tabla y comparar los totales con la fuente.
5. Probar las consultas de Analytics con datos reales.
6. Publicar en Gold y avisar a los consumidores.

## Entregables
- Modelo dimensional documentado.
- Capa semántica con las métricas definidas.
- Pruebas de totales publicadas.

## Checklist de aprobación
- Grano documentado.
- Claves de negocio validadas.
- Totales conciliados con la fuente.
- Documentación en CAT.

## Riesgos habituales
- Tablas sin particionar que ralentizan las consultas.
- Cambios retroactivos en dimensiones.
- Métricas duplicadas fuera de la capa semántica.

## Métricas de referencia
- Refresco completo antes de las 07:00.
- Cero diferencias de totales con la fuente.
- Consultas de DASH inferiores a 3 segundos.

## Operación posterior
- Revisar cada mes las consultas lentas y particionar las tablas grandes.
- Mantener la historia de las dimensiones sin reescribirla.
- Actualizar la documentación de cada tabla en el catálogo CAT.
- Avisar con antelación antes de cambiar el grano o las claves.

## Documentación relacionada
- tipo-modelado-dwh.md
- arquitectura-pipelines.md
- catalogo-datasets.md
