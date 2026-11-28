# Tipo de proyecto: Ingesta en tiempo real

Organización: Plataforma de Datos

## Descripción
Flujo continuo de eventos de negocio desde el bus hasta el lago de datos, con deduplicación y control de retraso.

## Cuándo usarlo
Cuando un proceso de negocio necesita reaccionar en minutos, por ejemplo un pedido, un pago o una incidencia de entrega.

## Cómo construirlo
1. Definir el tipo de evento, su clave de negocio y su esquema.
2. Acordar con los consumidores el retraso máximo tolerado.
3. Configurar el topic y las particiones según el volumen esperado.
4. Implementar la deduplicación por clave de evento.
5. Probar picos de tráfico en preproducción.
6. Activar en producción con monitorización del retraso.

## Entregables
- Esquema del evento registrado.
- Topic configurado y documentado.
- Panel de retraso y de eventos descartados.

## Checklist de aprobación
- Esquema registrado.
- Deduplicación probada con reintentos.
- Retraso medido en preproducción.
- Alerta de retraso configurada.

## Riesgos habituales
- Picos de tráfico que superan las particiones.
- Reintentos que duplican eventos.
- Consumidores lentos que atrasan el bus.

## Métricas de referencia
- Retraso inferior a 60 segundos en el 99% de los eventos.
- Duplicados inferiores al 0,1%.
- Cero pérdidas sin alerta asociada.

## Operación posterior
- Vigilar el retraso cada minuto, con alertas en OBS.
- Revisar cada día los eventos descartados y su causa.
- Escalar las particiones antes de los picos previstos.
- Reprocesar desde el bus cuando se detecta una pérdida.

## Documentación relacionada
- tipo-ingesta-streaming.md
- arquitectura-pipelines.md
- guia-incidencias-pipelines.md
