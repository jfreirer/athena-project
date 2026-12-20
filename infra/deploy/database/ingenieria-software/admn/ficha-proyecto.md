# Ficha del proyecto: Panel de administración (ADMN)

Organización: Ingeniería de Software
Clave del proyecto: ADMN
Tipo de proyecto: Aplicación web o móvil

## Objetivo
Ofrecer el panel de administración de la plataforma.

## Descripción del tipo
Aplicaciones que usan los clientes directamente: la web de clientes, las aplicaciones móviles y el panel de administración. Cuando se necesita una nueva funcionalidad visible para el usuario final o una versión nueva de una aplicación.

## Entregables
- Aplicación desplegada en el entorno de producción.
- Pruebas automatizadas con sus resultados.
- Notas de versión para el equipo de soporte.

## Plan de construcción
1. Escribir la historia de usuario con criterios de aceptación medibles.
2. Diseñar la arquitectura del cliente y los contratos con la API.
3. Implementar los flujos con pruebas unitarias y de componentes.
4. Ejecutar pruebas de extremo a extremo en preproducción.
5. Revisar seguridad y accesibilidad antes de la entrega.
6. Desplegar en producción según la guía de despliegues.

## Dependencias
AUTH y APIG.

## Métricas de éxito
- Acciones administrativas registradas en auditoría al 100%.
- Carga inicial inferior a 2,5 segundos en móvil.
- Fallos fatales inferiores al 0,5% de las sesiones.
- Cobertura de pruebas del 80% en la lógica crítica.

## Riesgos conocidos
- Permisos excesivos para los roles de soporte.
- Regresiones en los flujos de facturación.
- Fragmentación de dispositivos Android.
- Cambios de políticas de las tiendas de aplicaciones.

## Checklist antes de aprobar
- Criterios de aceptación cumplidos.
- Pruebas de extremo a extremo en preproducción.
- Revisión de seguridad realizada.
- Plan de vuelta atrás documentado.

## Equipo responsable
El equipo de Backend ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-aplicacion.md
- guia-despliegues.md
- politica-calidad-tests.pdf
- proceso-resolucion-bugs.md
- politica-corporativa-transversal.pdf
