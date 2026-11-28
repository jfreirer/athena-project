# Tipo de proyecto: Plataforma de contenedores

Organización: Infraestructura Cloud

## Descripción
Clústeres Kubernetes gestionados con sus namespaces, cuotas, redes y procesos de actualización.

## Cuándo usarlo
Cuando una aplicación nueva necesita un entorno de ejecución propio o cuando hay que ampliar la capacidad de un clúster.

## Cómo construirlo
1. Definir los namespaces y las cuotas por entorno y por organización.
2. Configurar las redes y las políticas de tráfico entre namespaces.
3. Desplegar con plantillas revisadas y versionadas en el repositorio de infraestructura.
4. Probar el escalado y la recuperación en preproducción.
5. Documentar el procedimiento en la guía de Kubernetes.
6. Activar en producción en la ventana acordada.

## Entregables
- Clúster configurado y documentado.
- Plantillas de namespace versionadas.
- Guía de operación del clúster.

## Checklist de aprobación
- Cuotas definidas por namespace.
- Escalado probado.
- Versión del clúster dentro de soporte.
- Documentación actualizada.

## Riesgos habituales
- Cuotas agotadas en los picos de carga.
- Versiones del clúster sin soporte.
- Nodos sin plan de reemplazo.

## Métricas de referencia
- Disponibilidad del clúster del 99,9% mensual.
- Despliegue completo en menos de 15 minutos.
- Ninguna versión del clúster sin soporte.

## Operación posterior
- Revisar cuotas y consumo cada semana.
- Actualizar la versión del clúster cada tres meses, antes de que termine su soporte.
- Vigilar reinicios de pods y de nodos.
- Atender las solicitudes de ampliación de cuota con una tarea en el proyecto K8S.

## Documentación relacionada
- tipo-contenedores.md
- guia-kubernetes-despliegues.md
- inventario-activos.md
