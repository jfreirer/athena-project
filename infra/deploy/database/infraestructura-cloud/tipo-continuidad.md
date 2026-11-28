# Tipo de proyecto: Continuidad, copias y recuperación

Organización: Infraestructura Cloud

## Descripción
Copias de seguridad, planes de recuperación ante desastres y simulacros periódicos con su informe.

## Cuándo usarlo
Cuando un servicio pasa a ser crítico, cuando cambia su arquitectura o cuando una auditoría pide evidencias de recuperación.

## Cómo construirlo
1. Clasificar el servicio por criticidad.
2. Definir el RPO y el RTO acordados con el negocio.
3. Configurar las copias y su período de retención.
4. Probar la restauración en un entorno aislado.
5. Documentar el procedimiento de recuperación paso a paso.
6. Programar el simulacro en el plan de recuperación.

## Entregables
- Plan de recuperación del servicio.
- Procedimiento de restauración verificado.
- Informe del último simulacro.

## Checklist de aprobación
- RPO y RTO acordados por escrito.
- Restauración probada en entorno aislado.
- Retención configurada.
- Simulacro programado.

## Riesgos habituales
- Copias que nadie ha comprobado que se pueden restaurar.
- Plan de recuperación desactualizado.
- Dependencias ocultas entre aplicaciones.

## Métricas de referencia
- RPO de una hora.
- RTO de cuatro horas.
- Simulacro completado cada seis meses.

## Operación posterior
- Verificar cada día que las copias se han completado.
- Restaurar una copia de prueba cada mes.
- Hacer el simulacro completo cada seis meses.
- Actualizar el plan tras cada cambio de arquitectura.

## Documentación relacionada
- tipo-continuidad.md
- politica-copias-recuperacion.pdf
- inventario-activos.md
