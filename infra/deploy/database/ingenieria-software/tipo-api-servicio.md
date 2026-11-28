# Tipo de proyecto: API y servicio backend

Organización: Ingeniería de Software

## Descripción
Servicios que exponen datos y operaciones a otras aplicaciones y a los integradores externos.

## Cuándo usarlo
Cuando una aplicación o un tercero necesita una operación de negocio accesible por red de forma estable.

## Cómo construirlo
1. Definir el contrato de la API antes de implementarla.
2. Diseñar el versionado y los límites de uso por cliente.
3. Implementar con pruebas de contrato.
4. Medir la latencia en preproducción con carga simulada.
5. Publicar la documentación y los ejemplos en el portal de documentación.
6. Desplegar con despliegue gradual y una vuelta atrás probada.

## Entregables
- Contrato publicado con su versión.
- Pruebas de contrato en el pipeline.
- Documentación de la API con ejemplos.

## Checklist de aprobación
- Contrato revisado por los consumidores.
- Límites de uso configurados.
- Latencia medida en preproducción.
- Documentación publicada.

## Riesgos habituales
- Cambios incompatibles para los integradores.
- Consultas costosas sin límite.
- Datos obsoletos servidos desde la caché.

## Métricas de referencia
- Latencia p95 inferior a 200 ms.
- Ninguna ruta sin documentación.
- Errores 5xx inferiores al 0,1% de las peticiones.

## Operación posterior
- Vigilar la latencia p95 y la tasa de errores.
- Gestionar las deprecaciones con seis meses de aviso.
- Revisar los límites de uso de los integradores cada mes.
- Actualizar el contrato cuando cambie el modelo de datos.

## Documentación relacionada
- tipo-api-servicio.md
- requisitos-red-apis.md
- politica-versionado-api.pdf
