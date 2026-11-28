# SLA de ingesta y calidad de datos

## Objetivo de ingesta
El 99% de las cargas por lotes termina antes de las 06:00 de cada día laborable.

## Reglas de calidad
- Las reglas críticas se ejecutan en cada carga. Si fallan, la tabla Gold no se publica.
- Las reglas de aviso generan una alerta, pero no bloquean la publicación.

## Umbrales
Un valor nulo en una clave de negocio es crítico. Un retraso de más de 30 minutos respecto a la media es un aviso.

## Tipos de proyecto relacionados
- Pipeline de ingesta por lotes: consultar tipo-pipeline-batch.md
- Ingesta en tiempo real: consultar tipo-ingesta-streaming.md
- Modelado del data warehouse: consultar tipo-modelado-dwh.md
- Gobierno y calidad de datos: consultar tipo-gobierno-calidad.md
- Plataforma y servicios de datos: consultar tipo-plataforma-servicios.md
