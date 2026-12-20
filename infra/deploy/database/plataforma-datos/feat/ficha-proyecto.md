# Ficha del proyecto: Almacén de features para ML (FEAT)

Organización: Plataforma de Datos
Clave del proyecto: FEAT
Tipo de proyecto: Modelado del data warehouse

## Objetivo
Ofrecer un almacén de variables para modelos de aprendizaje automático.

## Descripción del tipo
Diseño de las tablas de hechos y dimensiones, y de la capa semántica de métricas que consumen los cuadros de mando. Cuando una nueva área de negocio necesita métricas propias o cuando una métrica existente se calcula de varias formas.

## Entregables
- Modelo dimensional documentado.
- Capa semántica con las métricas definidas.
- Pruebas de totales publicadas.

## Plan de construcción
1. Definir el proceso de negocio y el grano de la tabla de hechos.
2. Diseñar las dimensiones con claves de negocio y su historia.
3. Documentar las métricas en la capa semántica.
4. Implementar la tabla y comparar los totales con la fuente.
5. Probar las consultas de Analytics con datos reales.
6. Publicar en Gold y avisar a los consumidores.

## Dependencias
DWH y datos de uso.

## Métricas de éxito
- Latencia de lectura inferior a 50 ms.
- Refresco completo antes de las 07:00.
- Cero diferencias de totales con la fuente.
- Consultas de DASH inferiores a 3 segundos.

## Riesgos conocidos
- Variables con fuga de información del futuro.
- Tablas sin particionar que ralentizan las consultas.
- Cambios retroactivos en dimensiones.
- Métricas duplicadas fuera de la capa semántica.

## Checklist antes de aprobar
- Grano documentado.
- Claves de negocio validadas.
- Totales conciliados con la fuente.
- Documentación en CAT.

## Equipo responsable
El equipo de Datos ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-modelado-dwh.md
- arquitectura-pipelines.md
- catalogo-datasets.md
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
