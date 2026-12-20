# Ficha del proyecto: Optimización de rendimiento (PERF)

Organización: Ingeniería de Software
Clave del proyecto: PERF
Tipo de proyecto: API y servicio backend

## Objetivo
Mejorar el rendimiento de los endpoints críticos.

## Descripción del tipo
Servicios que exponen datos y operaciones a otras aplicaciones y a los integradores externos. Cuando una aplicación o un tercero necesita una operación de negocio accesible por red de forma estable.

## Entregables
- Contrato publicado con su versión.
- Pruebas de contrato en el pipeline.
- Documentación de la API con ejemplos.

## Plan de construcción
1. Definir el contrato de la API antes de implementarla.
2. Diseñar el versionado y los límites de uso por cliente.
3. Implementar con pruebas de contrato.
4. Medir la latencia en preproducción con carga simulada.
5. Publicar la documentación y los ejemplos en el portal de documentación.
6. Desplegar con despliegue gradual y una vuelta atrás probada.

## Dependencias
Métricas de OBSV de Infraestructura Cloud.

## Métricas de éxito
- Latencia p95 inferior a 200 ms en los endpoints de facturación.
- Latencia p95 inferior a 200 ms.
- Ninguna ruta sin documentación.
- Errores 5xx inferiores al 0,1% de las peticiones.

## Riesgos conocidos
- Optimizaciones que empeoran la legibilidad.
- Cambios incompatibles para los integradores.
- Consultas costosas sin límite.
- Datos obsoletos servidos desde la caché.

## Checklist antes de aprobar
- Contrato revisado por los consumidores.
- Límites de uso configurados.
- Latencia medida en preproducción.
- Documentación publicada.

## Equipo responsable
El equipo de Backend ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-api-servicio.md
- requisitos-red-apis.md
- politica-versionado-api.pdf
- politica-corporativa-transversal.pdf
