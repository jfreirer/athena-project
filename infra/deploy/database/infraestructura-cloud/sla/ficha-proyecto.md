# Ficha del proyecto: Panel de disponibilidad y SLA (SLA)

Organización: Infraestructura Cloud
Clave del proyecto: SLA
Tipo de proyecto: Observabilidad y operación

## Objetivo
Publicar el estado de disponibilidad de los servicios.

## Descripción del tipo
Métricas, trazas, logs, alertas con escalado y página de estado público de los servicios. Cuando un servicio nuevo entra en producción o cuando las alertas se disparan sin dar información útil.

## Entregables
- Paneles por servicio con su documentación.
- Alertas con escalado asignado.
- Página de estado publicada.

## Plan de construcción
1. Definir los servicios a vigilar y sus objetivos de nivel de servicio.
2. Configurar métricas, trazas y logs con el mismo identificador de petición.
3. Crear alertas con responsable y escalado definidos.
4. Probar las alertas con fallos simulados.
5. Documentar el panel de cada servicio.
6. Activar y revisar el ruido de las alertas la primera semana.

## Dependencias
OBSV y el catálogo de servicios.

## Métricas de éxito
- Página de estado actualizada en menos de 5 minutos.
- Alerta crítica en menos de 3 minutos.
- Página de estado actualizada en 5 minutos.
- Falsos positivos inferiores al 10%.

## Riesgos conocidos
- Métricas de disponibilidad mal calculadas.
- Alertas ruidosas que acaban silenciadas.
- Coste de logs descontrolado.
- Métricas de disponibilidad mal calculadas.

## Checklist antes de aprobar
- Objetivos definidos.
- Alertas probadas con fallos simulados.
- Escalado asignado.
- Panel documentado.

## Equipo responsable
El equipo de Operaciones ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-observabilidad.md
- guardia-escalado.md
- politica-corporativa-transversal.pdf
