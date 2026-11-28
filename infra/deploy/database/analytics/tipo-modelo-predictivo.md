# Tipo de proyecto: Modelo predictivo

Organización: Analytics

## Descripción
Modelos de clasificación, previsión o segmentación que estiman un resultado futuro a partir de datos históricos.

## Cuándo usarlo
Cuando una decisión de negocio necesita una estimación por cliente, por región o por producto, y no solo una cifra del pasado.

## Cómo construirlo
1. Formular la pregunta de negocio y la métrica objetivo en la ficha del proyecto.
2. Preparar el conjunto de entrenamiento desde las capas Silver o Gold.
3. Separar un conjunto de validación fijo que no cambie entre versiones.
4. Entrenar primero una línea base sencilla y después el modelo candidato.
5. Comparar con la métrica mínima acordada y documentar el resultado.
6. Revisar con Plataforma de Datos antes de publicar las predicciones.

## Entregables
- Modelo versionado con su ficha técnica.
- Informe de validación con las métricas y los subgrupos revisados.
- Tabla de predicciones publicada y documentada.

## Checklist de aprobación
- La métrica mínima se alcanza en validación.
- El conjunto de validación está fijo y documentado.
- Plataforma de Datos ha revisado el modelo.
- Existe un plan de reentrenamiento con responsable.

## Riesgos habituales
- Deriva de datos tras cambios en el producto.
- Fuga de información del futuro en las variables de entrada.
- Sesgo en subgrupos de clientes poco representados.

## Métricas de referencia
- Métrica de validación igual o superior a la acordada.
- Deriva inferior al 5%.
- Predicciones entregadas dentro de la fecha prevista.

## Operación posterior
- Reentrenar cada mes, o antes si la deriva de los datos supera el 5%.
- Vigilar cada semana la distribución de las variables de entrada.
- Mantener la versión anterior durante dos meses por si hay que volver atrás.
- Publicar las predicciones con la fecha de generación y la versión del modelo.

## Documentación relacionada
- tipo-modelo-predictivo.md
- estandares-modelos-predictivos.md
- politica-validacion-metricas.pdf
