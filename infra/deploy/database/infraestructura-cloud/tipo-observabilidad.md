# Tipo de proyecto: Observabilidad y operación

Organización: Infraestructura Cloud

## Descripción
Métricas, trazas, logs, alertas con escalado y página de estado público de los servicios.

## Cuándo usarlo
Cuando un servicio nuevo entra en producción o cuando las alertas se disparan sin dar información útil.

## Cómo construirlo
1. Definir los servicios a vigilar y sus objetivos de nivel de servicio.
2. Configurar métricas, trazas y logs con el mismo identificador de petición.
3. Crear alertas con responsable y escalado definidos.
4. Probar las alertas con fallos simulados.
5. Documentar el panel de cada servicio.
6. Activar y revisar el ruido de las alertas la primera semana.

## Entregables
- Paneles por servicio con su documentación.
- Alertas con escalado asignado.
- Página de estado publicada.

## Checklist de aprobación
- Objetivos definidos.
- Alertas probadas con fallos simulados.
- Escalado asignado.
- Panel documentado.

## Riesgos habituales
- Alertas ruidosas que acaban silenciadas.
- Coste de logs descontrolado.
- Métricas de disponibilidad mal calculadas.

## Métricas de referencia
- Alerta crítica en menos de 3 minutos.
- Página de estado actualizada en 5 minutos.
- Falsos positivos inferiores al 10%.

## Operación posterior
- Revisar las alertas falsas cada semana y ajustar sus umbrales.
- Ajustar los umbrales tras cambios importantes de carga.
- Publicar el estado de los servicios en la página de estado.
- Revisar el coste de los logs cada mes.

## Documentación relacionada
- tipo-observabilidad.md
- guardia-escalado.md
