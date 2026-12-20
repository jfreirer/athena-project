# Guía de despliegues

## Recorrido
1. La pipeline de CI construye la imagen y ejecuta las pruebas.
2. El despliegue llega a preproducción, en el namespace app-staging.
3. Tras validar la métrica del proyecto, el paso a producción se hace en eu-west-1.

## Ventanas
Los despliegues a producción se hacen de martes a jueves, entre las 10:00 y las 12:00. No se despliega los viernes por la tarde.

## Vuelta atrás
Un rollback debe poder ejecutarse en 10 minutos. Si no puede, el despliegue no se aprueba.

## Tipos de proyecto relacionados
- Aplicación web o móvil: consultar tipo-aplicacion.md
- API y servicio backend: consultar tipo-api-servicio.md
- Integración con terceros: consultar tipo-integracion.md
- Plataforma de desarrollo y calidad: consultar tipo-plataforma-desarrollo.md
- Seguridad, identidad y acceso: consultar tipo-seguridad-acceso.md
