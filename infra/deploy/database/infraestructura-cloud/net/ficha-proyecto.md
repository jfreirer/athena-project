# Ficha del proyecto: Red privada virtual (NET)

Organización: Infraestructura Cloud
Clave del proyecto: NET
Tipo de proyecto: Continuidad, copias y recuperación

## Objetivo
Mantener la red privada virtual y las conexiones de sedes.

## Descripción del tipo
Copias de seguridad, planes de recuperación ante desastres y simulacros periódicos con su informe. Cuando un servicio pasa a ser crítico, cuando cambia su arquitectura o cuando una auditoría pide evidencias de recuperación.

## Entregables
- Plan de recuperación del servicio.
- Procedimiento de restauración verificado.
- Informe del último simulacro.

## Plan de construcción
1. Clasificar el servicio por criticidad.
2. Definir el RPO y el RTO acordados con el negocio.
3. Configurar las copias y su período de retención.
4. Probar la restauración en un entorno aislado.
5. Documentar el procedimiento de recuperación paso a paso.
6. Programar el simulacro en el plan de recuperación.

## Dependencias
Proveedor de conectividad y VPN corporativa.

## Métricas de éxito
- Disponibilidad de la VPN del 99,95%.
- RPO de una hora.
- RTO de cuatro horas.
- Simulacro completado cada seis meses.

## Riesgos conocidos
- Rutas solapadas entre organizaciones.
- Copias que nadie ha comprobado que se pueden restaurar.
- Plan de recuperación desactualizado.
- Dependencias ocultas entre aplicaciones.

## Checklist antes de aprobar
- RPO y RTO acordados por escrito.
- Restauración probada en entorno aislado.
- Retención configurada.
- Simulacro programado.

## Equipo responsable
El equipo de Operaciones ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-continuidad.md
- politica-copias-recuperacion.pdf
- inventario-activos.md
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
