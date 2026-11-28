# Guía de despliegues en Kubernetes

## Namespaces
Cada organización tiene un namespace por entorno: app-dev, app-staging y app-prod.

## Cuotas
Cada namespace tiene una cuota de CPU y memoria. Ampliarla requiere una tarea en el proyecto K8S.

## Regiones
Producción está en eu-west-1. La región de respaldo es eu-central-1.

## Tipos de proyecto relacionados
- Plataforma de contenedores: consultar tipo-contenedores.md
- Infraestructura como código: consultar tipo-infraestructura-codigo.md
- Observabilidad y operación: consultar tipo-observabilidad.md
- Continuidad, copias y recuperación: consultar tipo-continuidad.md
- Seguridad perimetral y accesos: consultar tipo-seguridad-accesos.md
