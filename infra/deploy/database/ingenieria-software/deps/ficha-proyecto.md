# Ficha del proyecto: Actualización de dependencias (DEPS)

Organización: Ingeniería de Software
Clave del proyecto: DEPS
Tipo de proyecto: Plataforma de desarrollo y calidad

## Objetivo
Mantener actualizadas las dependencias de los servicios.

## Descripción del tipo
Pipelines de integración continua, suites de pruebas, actualizaciones de dependencias y documentación técnica compartida. Cuando las entregas se bloquean por la lentitud o la inestabilidad de la pipeline, o cuando hay que mantener las dependencias de todos los equipos.

## Entregables
- Pipeline documentada.
- Suite de pruebas con sus umbrales.
- Informe mensual de calidad.

## Plan de construcción
1. Definir los pasos de la pipeline y su tiempo objetivo.
2. Configurar pruebas unitarias, de integración y de extremo a extremo.
3. Poner en cuarentena las pruebas inestables con un responsable.
4. Automatizar la actualización de dependencias.
5. Documentar la plataforma en el portal de documentación técnica.
6. Medir el tiempo de la pipeline cada semana.

## Dependencias
CI y SEC.

## Métricas de éxito
- Ninguna dependencia crítica con vulnerabilidades abiertas más de 14 días.
- Pipeline completa en menos de 12 minutos.
- Dependencias críticas corregidas en 14 días.
- Cuarentena inferior a cinco días laborables.

## Riesgos conocidos
- Actualizaciones que rompen la compatibilidad.
- Pruebas inestables que bloquean entregas.
- Dependencias con vulnerabilidades abiertas.
- Runners saturados en los picos de entregas.

## Checklist antes de aprobar
- Tiempo de pipeline medido.
- Cuarentena revisada.
- Dependencias al día.
- Documentación publicada.

## Equipo responsable
El equipo de Backend ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-plataforma-desarrollo.md
- politica-calidad-tests.pdf
- convenciones-proyectos-tareas.md
- politica-corporativa-transversal.pdf
