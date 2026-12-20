# Tipo de proyecto: Aplicación web o móvil

Organización: Ingeniería de Software

## Descripción
Aplicaciones que usan los clientes directamente: la web de clientes, las aplicaciones móviles y el panel de administración.

## Cuándo usarlo
Cuando se necesita una nueva funcionalidad visible para el usuario final o una versión nueva de una aplicación.

## Cómo construirlo
1. Escribir la historia de usuario con criterios de aceptación medibles.
2. Diseñar la arquitectura del cliente y los contratos con la API.
3. Implementar los flujos con pruebas unitarias y de componentes.
4. Ejecutar pruebas de extremo a extremo en preproducción.
5. Revisar seguridad y accesibilidad antes de la entrega.
6. Desplegar en producción según la guía de despliegues.

## Entregables
- Aplicación desplegada en el entorno de producción.
- Pruebas automatizadas con sus resultados.
- Notas de versión para el equipo de soporte.

## Checklist de aprobación
- Criterios de aceptación cumplidos.
- Pruebas de extremo a extremo en preproducción.
- Revisión de seguridad realizada.
- Plan de vuelta atrás documentado.

## Riesgos habituales
- Regresiones en los flujos de facturación.
- Fragmentación de dispositivos Android.
- Cambios de políticas de las tiendas de aplicaciones.

## Métricas de referencia
- Carga inicial inferior a 2,5 segundos en móvil.
- Fallos fatales inferiores al 0,5% de las sesiones.
- Cobertura de pruebas del 80% en la lógica crítica.

## Operación posterior
- Vigilar fallos fatales y tiempos de carga cada día.
- Publicar las versiones móviles en las tiendas con un plan de retirada de versiones antiguas.
- Atender los bugs según el proceso de resolución de bugs.
- Revisar cada mes las dependencias del cliente.

## Documentación relacionada
- tipo-aplicacion.md
- guia-despliegues.md
- politica-calidad-tests.pdf
- proceso-resolucion-bugs.md
