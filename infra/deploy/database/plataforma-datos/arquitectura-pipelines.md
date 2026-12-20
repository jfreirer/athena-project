# Arquitectura de pipelines

## Capas
- Bronze: datos brutos tal como llegan del sistema de origen.
- Silver: datos limpios, deduplicados y con tipos correctos.
- Gold: tablas de negocio que consumen Analytics y los cuadros de mando.

## Ventanas de carga
Las cargas por lotes se ejecutan entre las 02:00 y las 05:00. Los eventos en tiempo real entran por STRM sin ventana.

## Cambios de esquema
Todo cambio de esquema se registra en SCHM antes de desplegarse y se avisa a los consumidores con una semana de antelación.

## Tipos de proyecto relacionados
- Pipeline de ingesta por lotes: consultar tipo-pipeline-batch.md
- Ingesta en tiempo real: consultar tipo-ingesta-streaming.md
- Modelado del data warehouse: consultar tipo-modelado-dwh.md
- Gobierno y calidad de datos: consultar tipo-gobierno-calidad.md
- Plataforma y servicios de datos: consultar tipo-plataforma-servicios.md
