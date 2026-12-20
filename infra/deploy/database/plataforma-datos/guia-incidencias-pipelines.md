# Guía de incidencias en pipelines

## Reintentos
Un DAG que falla se reintenta tres veces con una espera de 10 minutos entre intentos.

## Severidad según impacto
- blocker: el data warehouse no publica antes de las 08:00.
- critical: un dataset de facturación o de clientes queda incompleto.
- major: un dataset de uso queda con retraso de más de un día.
- minor: una alerta de OBS sin impacto en los consumidores.

## Post-mortem
Los incidentes blocker y critical tienen un análisis escrito en los cinco días siguientes.

## Tipos de proyecto relacionados
- Pipeline de ingesta por lotes: consultar tipo-pipeline-batch.md
- Ingesta en tiempo real: consultar tipo-ingesta-streaming.md
- Modelado del data warehouse: consultar tipo-modelado-dwh.md
- Gobierno y calidad de datos: consultar tipo-gobierno-calidad.md
- Plataforma y servicios de datos: consultar tipo-plataforma-servicios.md
