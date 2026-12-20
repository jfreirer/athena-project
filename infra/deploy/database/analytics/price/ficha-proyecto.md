# Ficha del proyecto: Elasticidad de precios (PRICE)

Organización: Analytics
Clave del proyecto: PRICE
Tipo de proyecto: Modelo predictivo

## Objetivo
Estimar la elasticidad de precio por producto.

## Descripción del tipo
Modelos de clasificación, previsión o segmentación que estiman un resultado futuro a partir de datos históricos. Cuando una decisión de negocio necesita una estimación por cliente, por región o por producto, y no solo una cifra del pasado.

## Entregables
- Modelo versionado con su ficha técnica.
- Informe de validación con las métricas y los subgrupos revisados.
- Tabla de predicciones publicada y documentada.

## Plan de construcción
1. Formular la pregunta de negocio y la métrica objetivo en la ficha del proyecto.
2. Preparar el conjunto de entrenamiento desde las capas Silver o Gold.
3. Separar un conjunto de validación fijo que no cambie entre versiones.
4. Entrenar primero una línea base sencilla y después el modelo candidato.
5. Comparar con la métrica mínima acordada y documentar el resultado.
6. Revisar con Plataforma de Datos antes de publicar las predicciones.

## Dependencias
Histórico de precios y de ventas.

## Métricas de éxito
- Intervalos de confianza publicados con cada estimación.
- Métrica de validación igual o superior a la acordada.
- Deriva inferior al 5%.
- Predicciones entregadas dentro de la fecha prevista.

## Riesgos conocidos
- Confundir estacionalidad con efecto del precio.
- Deriva de datos tras cambios en el producto.
- Fuga de información del futuro en las variables de entrada.
- Sesgo en subgrupos de clientes poco representados.

## Checklist antes de aprobar
- La métrica mínima se alcanza en validación.
- El conjunto de validación está fijo y documentado.
- Plataforma de Datos ha revisado el modelo.
- Existe un plan de reentrenamiento con responsable.

## Equipo responsable
El equipo de Datos ejecuta el proyecto. Los cambios de alcance se aprueban con el administrador del proyecto. Las tareas usan los estados Por hacer, En curso, En revisión y Hecho.

## Documentación de referencia
- tipo-modelo-predictivo.md
- estandares-modelos-predictivos.md
- politica-validacion-metricas.pdf
- runbook-operacion.pdf
- politica-corporativa-transversal.pdf
