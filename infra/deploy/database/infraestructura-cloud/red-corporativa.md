# Red corporativa

## Diseño
La VPC central usa el rango 10.0.0.0/16, con subredes por entorno y un transit gateway que conecta las organizaciones.

## Rangos por organización
- Analytics: 10.20.0.0/16
- Plataforma de Datos: 10.30.0.0/16
- Ingeniería de Software: 10.40.0.0/16
- Infraestructura Cloud: 10.0.0.0/16
- Experiencia Digital: 10.50.0.0/16

## Conectividad
Las sedes se conectan por VPN corporativa. Ninguna ruta se solapa entre organizaciones.

## Tipos de proyecto relacionados
- Plataforma de contenedores: consultar tipo-contenedores.md
- Infraestructura como código: consultar tipo-infraestructura-codigo.md
- Observabilidad y operación: consultar tipo-observabilidad.md
- Continuidad, copias y recuperación: consultar tipo-continuidad.md
- Seguridad perimetral y accesos: consultar tipo-seguridad-accesos.md
