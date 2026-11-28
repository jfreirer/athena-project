# Tipo de proyecto: Plataforma de desarrollo y calidad

Organización: Ingeniería de Software

## Descripción
Pipelines de integración continua, suites de pruebas, actualizaciones de dependencias y documentación técnica compartida.

## Cuándo usarlo
Cuando las entregas se bloquean por la lentitud o la inestabilidad de la pipeline, o cuando hay que mantener las dependencias de todos los equipos.

## Cómo construirlo
1. Definir los pasos de la pipeline y su tiempo objetivo.
2. Configurar pruebas unitarias, de integración y de extremo a extremo.
3. Poner en cuarentena las pruebas inestables con un responsable.
4. Automatizar la actualización de dependencias.
5. Documentar la plataforma en el portal de documentación técnica.
6. Medir el tiempo de la pipeline cada semana.

## Entregables
- Pipeline documentada.
- Suite de pruebas con sus umbrales.
- Informe mensual de calidad.

## Checklist de aprobación
- Tiempo de pipeline medido.
- Cuarentena revisada.
- Dependencias al día.
- Documentación publicada.

## Riesgos habituales
- Pruebas inestables que bloquean entregas.
- Dependencias con vulnerabilidades abiertas.
- Runners saturados en los picos de entregas.

## Métricas de referencia
- Pipeline completa en menos de 12 minutos.
- Dependencias críticas corregidas en 14 días.
- Cuarentena inferior a cinco días laborables.

## Operación posterior
- Revisar las cuarentenas cada cinco días laborables.
- Actualizar runners y herramientas cada mes.
- Atender las solicitudes de otros equipos sobre la pipeline.
- Medir la cobertura y los fallos por equipo.

## Documentación relacionada
- tipo-plataforma-desarrollo.md
- politica-calidad-tests.pdf
- convenciones-proyectos-tareas.md
