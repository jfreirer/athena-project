# Ficha del proyecto: Ingesta en streaming (STRM)

Organización: Plataforma de Datos
Clave del proyecto: STRM
Tipo de proyecto: Ingesta en tiempo real

## Objetivo
Ingerir eventos de negocio en tiempo real con Kafka.

## Descripción del tipo
Flujo continuo de eventos de negocio desde el bus hasta el lago de datos, con deduplicación y control de retraso. Cuando un proceso de negocio necesita reaccionar en minutos, por ejemplo un pedido, un pago o una incidencia de entrega.

## Entregables
- Esquema del evento registrado.
- Topic configurado y documentado.
- Panel de retraso y de eventos descartados.

## Plan de construcción
1. Definir el tipo de evento, su clave de negocio y su esquema.
2. Acordar con los consumidores el retraso máximo tolerado.
3. Configurar el topic y las particiones según el volumen esperado.
4. Implementar la deduplicación por clave de evento.
5. Probar picos de tráfico en preproducción.
6. Activar en producción con monitorización del retraso.

## Dependencias
Bus de eventos y servicios de Ingeniería.

## Métricas de éxito
- Retraso máximo de 60 segundos en el 99% de los eventos.
- Retraso inferior a 60 segundos en el 99% de los eventos.
- Duplicados inferiores al 0,1%.
- Cero pérdidas sin alerta asociada.

## Riesgos conocidos
- Picos de tráfico y reintentos duplicados.
- Picos de tráfico que superan las particiones.
- Reintentos que duplican eventos.
- Consumidores lentos que atrasan el bus.

## Checklist antes de aprobar
- Esquema registrado.
- Deduplicación probada con reintentos.
- Retraso medido en preproducción.
- Alerta de retraso configurada.

## Equipo responsable
El equipo de Datos ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-ingesta-streaming.md
- arquitectura-pipelines.md
- guia-incidencias-pipelines.md
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
