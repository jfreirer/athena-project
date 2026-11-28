# Tipo de proyecto: Experimentación y análisis de producto

Organización: Analytics

## Descripción
Experimentos A/B y análisis de comportamiento de los usuarios para decidir qué cambios de producto se mantienen.

## Cuándo usarlo
Cuando se quiere saber si un cambio de producto mejora una métrica antes de extenderlo a todos los usuarios.

## Cómo construirlo
1. Definir la hipótesis, la métrica principal y las métricas de control.
2. Calcular el tamaño de muestra y la duración mínima del experimento.
3. Coordinar la activación con los feature flags de Ingeniería de Software.
4. Recoger los datos sin detener el experimento antes de tiempo.
5. Analizar con el método acordado y registrar el resultado.
6. Decidir y comunicar: adoptar, revertir o repetir.

## Entregables
- Plan de experimento con hipótesis y métricas.
- Informe de resultados con intervalos de confianza.
- Decisión registrada con su justificación.

## Checklist de aprobación
- Hipótesis y métrica principal escritas antes de empezar.
- Tamaño de muestra calculado.
- Métricas de control definidas.
- Flag retirado al cerrar el experimento.

## Riesgos habituales
- Parar el experimento antes de tiempo por impaciencia.
- Cambios simultáneos en el producto que contaminan el resultado.
- Asignación desequilibrada entre variantes.

## Métricas de referencia
- Potencia estadística de al menos el 80% antes de decidir.
- Decisión tomada en la fecha prevista.
- Ningún experimento cerrado con su flag activo.

## Operación posterior
- Revisar cada semana la salud del experimento: asignación y calidad de datos.
- Detectar experimentos que afecten a la misma pantalla al mismo tiempo.
- Cerrar los experimentos terminados y pedir la retirada de sus flags.
- Archivar el análisis en el catálogo de experimentos.

## Documentación relacionada
- tipo-experimentacion.md
- catalogo-kpi-oficial.md
- politica-validacion-metricas.pdf
