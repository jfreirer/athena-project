# Ficha del proyecto: Pipelines de despliegue (CICD)

Organización: Infraestructura Cloud
Clave del proyecto: CICD
Tipo de proyecto: Plataforma de contenedores

## Objetivo
Desplegar los servicios en preproducción y producción.

## Descripción del tipo
Clústeres Kubernetes gestionados con sus namespaces, cuotas, redes y procesos de actualización. Cuando una aplicación nueva necesita un entorno de ejecución propio o cuando hay que ampliar la capacidad de un clúster.

## Entregables
- Clúster configurado y documentado.
- Plantillas de namespace versionadas.
- Guía de operación del clúster.

## Plan de construcción
1. Definir los namespaces y las cuotas por entorno y por organización.
2. Configurar las redes y las políticas de tráfico entre namespaces.
3. Desplegar con plantillas revisadas y versionadas en el repositorio de infraestructura.
4. Probar el escalado y la recuperación en preproducción.
5. Documentar el procedimiento en la guía de Kubernetes.
6. Activar en producción en la ventana acordada.

## Dependencias
Pipelines de CI e IAC.

## Métricas de éxito
- Despliegue completo en menos de 15 minutos.
- Disponibilidad del clúster del 99,9% mensual.
- Despliegue completo en menos de 15 minutos.
- Ninguna versión del clúster sin soporte.

## Riesgos conocidos
- Despliegues sin plan de vuelta atrás.
- Cuotas agotadas en los picos de carga.
- Versiones del clúster sin soporte.
- Nodos sin plan de reemplazo.

## Checklist antes de aprobar
- Cuotas definidas por namespace.
- Escalado probado.
- Versión del clúster dentro de soporte.
- Documentación actualizada.

## Equipo responsable
El equipo de Operaciones ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-contenedores.md
- guia-kubernetes-despliegues.md
- inventario-activos.md
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
