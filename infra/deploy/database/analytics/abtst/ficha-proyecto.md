# Ficha del proyecto: Experimentación A/B (ABTST)

Organización: Analytics
Clave del proyecto: ABTST
Tipo de proyecto: Experimentación y análisis de producto

## Objetivo
Diseñar y analizar experimentos A/B de producto.

## Descripción del tipo
Experimentos A/B y análisis de comportamiento de los usuarios para decidir qué cambios de producto se mantienen. Cuando se quiere saber si un cambio de producto mejora una métrica antes de extenderlo a todos los usuarios.

## Entregables
- Plan de experimento con hipótesis y métricas.
- Informe de resultados con intervalos de confianza.
- Decisión registrada con su justificación.

## Plan de construcción
1. Definir la hipótesis, la métrica principal y las métricas de control.
2. Calcular el tamaño de muestra y la duración mínima del experimento.
3. Coordinar la activación con los feature flags de Ingeniería de Software.
4. Recoger los datos sin detener el experimento antes de tiempo.
5. Analizar con el método acordado y registrar el resultado.
6. Decidir y comunicar: adoptar, revertir o repetir.

## Dependencias
Feature flags gestionados por Ingeniería de Software.

## Métricas de éxito
- Potencia estadística de al menos el 80% antes de decidir.
- Potencia estadística de al menos el 80% antes de decidir.
- Decisión tomada en la fecha prevista.
- Ningún experimento cerrado con su flag activo.

## Riesgos conocidos
- Detener experimentos antes de tiempo.
- Parar el experimento antes de tiempo por impaciencia.
- Cambios simultáneos en el producto que contaminan el resultado.
- Asignación desequilibrada entre variantes.

## Checklist antes de aprobar
- Hipótesis y métrica principal escritas antes de empezar.
- Tamaño de muestra calculado.
- Métricas de control definidas.
- Flag retirado al cerrar el experimento.

## Equipo responsable
El equipo de Datos ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-experimentacion.md
- catalogo-kpi-oficial.md
- politica-validacion-metricas.pdf
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
