# Requisitos de red de las APIs

## Tráfico
Todo el tráfico externo entra por el puerto 443 con TLS 1.2 o superior.

## Entre servicios
La comunicación entre servicios de Ingeniería usa mTLS con certificados emitidos por la CA interna.

## Límites
Por defecto, 600 peticiones por minuto por cliente. Un cliente que necesite más lo solicita con una tarea en el proyecto APIG.

## Tipos de proyecto relacionados
- Aplicación web o móvil: consultar tipo-aplicacion.md
- API y servicio backend: consultar tipo-api-servicio.md
- Integración con terceros: consultar tipo-integracion.md
- Plataforma de desarrollo y calidad: consultar tipo-plataforma-desarrollo.md
- Seguridad, identidad y acceso: consultar tipo-seguridad-acceso.md
